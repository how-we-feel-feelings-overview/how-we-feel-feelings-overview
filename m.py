import csv
import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from PIL import Image

BOUNDS_RE = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")
SCROLL_CONTAINER_BOUNDS = (0, 477, 1080, 2358)
MIN_IMAGE_HEIGHT = 40


def adb_run(args: list[str], binary: bool = False) -> bytes | str:
    cmd = ["adb", *args]
    res = subprocess.run(cmd, check=True, capture_output=True)
    return res.stdout if binary else res.stdout.decode("utf-8", errors="replace")


def parse_bounds(bounds_str: str) -> tuple[int, int, int, int] | None:
    match = BOUNDS_RE.fullmatch(bounds_str.strip())
    if not match:
        return None
    return tuple(int(g) for g in match.groups())  # (left, top, right, bottom)


def get_xml_dump() -> str:
    # Nutzt /dev/tty für direkten Stream ohne Zwischen-Datei auf dem Gerät
    out = adb_run(["exec-out", "uiautomator", "dump", "/dev/tty"])
    start = out.find("<?xml")
    if start == -1:
        raise RuntimeError(f"Kein gültiger XML-Dump erhalten:\n{out[:500]}")
    end = out.rfind("</hierarchy>")
    if end != -1:
        out = out[: end + len("</hierarchy>")]
    return out[start:]


def take_screenshot() -> Image.Image:
    raw = adb_run(["exec-out", "screencap", "-p"], binary=True)
    return Image.open(BytesIO(raw)).convert("RGB")


def swipe_down(duration_ms: int = 400) -> None:
    left, top, right, bottom = SCROLL_CONTAINER_BOUNDS
    x = (left + right) // 2
    y_start = int(top + (bottom - top) * 0.80)
    y_end = int(top + (bottom - top) * 0.25)
    adb_run(["shell", "input", "swipe", str(x), str(y_start), str(x), str(y_end), str(duration_ms)])


def extract_rows_from_xml(xml_str: str) -> list[dict]:
    root = ET.fromstring(xml_str)
    rows = []

    for node in root.iter("node"):
        res_id = node.attrib.get("resource-id", "")
        if not res_id.startswith("mood_search_result_"):
            continue

        children = list(node)
        if len(children) < 3:
            continue

        img_node, title_node, desc_node = children[0], children[1], children[2]
        img_bounds = parse_bounds(img_node.attrib.get("bounds", ""))
        title = title_node.attrib.get("text", "").strip()
        description = desc_node.attrib.get("text", "").strip()

        if not title and not description:
            continue

        rows.append({
            "id": res_id.removeprefix("mood_search_result_"),
            "title": title,
            "description": description,
            "img_bounds": img_bounds,
        })

    return rows


def crop_and_save_image(
    screen: Image.Image,
    bounds: tuple[int, int, int, int] | None,
    out_path: Path,
) -> str | None:
    if not bounds:
        return None

    w, h = screen.size
    left = max(0, min(bounds[0], w))
    top = max(0, min(bounds[1], h))
    right = max(0, min(bounds[2], w))
    bottom = max(0, min(bounds[3], h))

    # Teilweise abgeschnittene Zeilen am unteren Rand überspringen, falls zu schmal
    if right - left < 20 or bottom - top < MIN_IMAGE_HEIGHT:
        return None

    cropped = screen.crop((left, top, right, bottom))
    cropped.save(out_path)
    return str(out_path)


def scrape_table(
    output_json: str = "moods.json",
    images_dir: str = "images",
    max_scrolls: int = 200,
    pause_after_swipe: float = 0.8,
) -> list[dict]:
    img_dir = Path(images_dir)
    img_dir.mkdir(parents=True, exist_ok=True)

    collected: dict[str, dict] = {}
    prev_signature: tuple[str, ...] | None = None
    unchanged_rounds = 0

    for step in range(max_scrolls):
        xml_str = get_xml_dump()
        rows = extract_rows_from_xml(xml_str)
        current_signature = tuple(r["id"] for r in rows)

        new_in_pass = [r for r in rows if r["id"] not in collected]
        screen = take_screenshot() if new_in_pass else None

        for r in new_in_pass:
            row_id = r["id"]
            img_file = img_dir / f"{row_id}.png"
            saved_img = None

            if screen is not None:
                saved_img = crop_and_save_image(screen, r["img_bounds"], img_file)

            collected[row_id] = {
                "id": row_id,
                "title": r["title"],
                "description": r["description"],
                "image": saved_img,
            }

        print(f"Schritt {step + 1}: {len(rows)} sichtbar, {len(new_in_pass)} neu, gesamt {len(collected)}")

        if current_signature == prev_signature:
            unchanged_rounds += 1
            if unchanged_rounds >= 2:
                break
        else:
            unchanged_rounds = 0

        prev_signature = current_signature
        swipe_down()
        time.sleep(pause_after_swipe)

    result = list(collected.values())
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


if __name__ == "__main__":
    data = scrape_table()
    print(f"Fertig: {len(data)} Einträge gespeichert.")