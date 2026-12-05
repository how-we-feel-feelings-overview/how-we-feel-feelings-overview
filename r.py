import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageFilter

BOUNDS_RE = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")

# Bereich des Scroll-Containers aus deinem XML
SCROLL_CONTAINER_BOUNDS = (0, 477, 1080, 2358)

# Untere Sicherheitsgrenze oberhalb der Gesten-/Navigationsleiste (bei Bedarf anpassen)
SAFE_BOTTOM_LIMIT = 2220

# Schwellenwert für "schwarze" Pixel (0..255) bei der Hintergrundentfernung
BLACK_THRESHOLD = 22


def adb_run(args: list[str], binary: bool = False) -> bytes | str:
    res = subprocess.run(["adb", *args], check=True, capture_output=True)
    return res.stdout if binary else res.stdout.decode("utf-8", errors="replace")


def parse_bounds(bounds_str: str) -> tuple[int, int, int, int] | None:
    match = BOUNDS_RE.fullmatch(bounds_str.strip())
    if not match:
        return None
    return tuple(int(g) for g in match.groups())


def get_xml_dump() -> str:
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
    return Image.open(BytesIO(raw)).convert("RGBA")


def swipe_down(duration_ms: int = 400) -> None:
    left, top, right, bottom = SCROLL_CONTAINER_BOUNDS
    x = (left + right) // 2
    y_start = int(top + (bottom - top) * 0.75)
    y_end = int(top + (bottom - top) * 0.25)
    adb_run([
        "shell", "input", "swipe",
        str(x), str(y_start), str(x), str(y_end), str(duration_ms),
    ])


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

        if not img_bounds:
            continue

        rows.append({
            "id": res_id.removeprefix("mood_search_result_"),
            "title": title,
            "description": description,
            "img_bounds": img_bounds,
        })

    return rows


def is_clean_visible_bounds(
    bounds: tuple[int, int, int, int],
    screen_size: tuple[int, int],
    expected_h: int | None,
    is_last_entry_fallback: bool = False,
) -> bool:
    w, h = screen_size
    left, top, right, bottom = bounds
    bw = right - left
    bh = bottom - top

    if bw < 20 or bh < 20:
        return False
    if left < 0 or top < SCROLL_CONTAINER_BOUNDS[1]:
        return False

    if is_last_entry_fallback:
        # Ausnahme für den letzten Eintrag am Listenende: innerhalb des Containers zulassen
        max_bottom = min(h, SCROLL_CONTAINER_BOUNDS[3])
        if right > w or bottom > max_bottom:
            return False
        if expected_h and bh < int(expected_h * 0.70):
            return False
        return True

    if right > w or bottom > min(h, SAFE_BOTTOM_LIMIT):
        return False
    if expected_h and bh < int(expected_h * 0.95):
        return False

    return True


def remove_black_background(img: Image.Image, threshold: int = BLACK_THRESHOLD) -> Image.Image:
    """Entfernt dunklen/schwarzen Hintergrund und macht ihn transparent."""
    rgba = img.convert("RGBA")
    pixels = rgba.load()
    w, h = rgba.size

    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            max_ch = max(r, g, b)
            if max_ch <= threshold:
                pixels[x, y] = (0, 0, 0, 0)
            elif max_ch < threshold * 2:
                alpha = int(((max_ch - threshold) / threshold) * 255)
                pixels[x, y] = (r, g, b, min(a, alpha))

    r, g, b, alpha = rgba.split()
    alpha = alpha.filter(ImageFilter.GaussianBlur(radius=0.4))
    cleaned = Image.merge("RGBA", (r, g, b, alpha))

    bbox = cleaned.getbbox()
    if bbox:
        cleaned = cleaned.crop(bbox)

    return cleaned


def rebuild_images(
    json_path: str = "moods.json",
    images_dir: str = "images",
    max_scrolls: int = 250,
    pause_after_swipe: float = 0.8,
) -> None:
    p_json = Path(json_path)
    if not p_json.exists():
        raise FileNotFoundError(f"{json_path} wurde nicht gefunden.")

    with open(p_json, "r", encoding="utf-8") as f:
        entries = json.load(f)

    by_id = {item["id"]: item for item in entries}
    img_dir = Path(images_dir)
    img_dir.mkdir(parents=True, exist_ok=True)

    heights: list[int] = []
    done_ids: set[str] = set()
    prev_signature: tuple[str, ...] | None = None
    unchanged_rounds = 0

    for step in range(max_scrolls):
        if len(done_ids) >= len(by_id):
            break

        xml_str = get_xml_dump()
        rows = extract_rows_from_xml(xml_str)
        current_signature = tuple(r["id"] for r in rows)

        if current_signature == prev_signature:
            unchanged_rounds += 1
        else:
            unchanged_rounds = 0

        for r in rows:
            b = r["img_bounds"]
            heights.append(b[3] - b[1])

        expected_h = sorted(heights)[len(heights) // 2] if len(heights) >= 3 else None
        at_scroll_end = unchanged_rounds >= 1

        candidates = [
            r for r in rows
            if r["id"] in by_id
            and r["id"] not in done_ids
            and is_clean_visible_bounds(
                r["img_bounds"],
                (1080, 2400),
                expected_h,
                is_last_entry_fallback=at_scroll_end,
            )
        ]

        if candidates:
            screen = take_screenshot()
            for r in candidates:
                row_id = r["id"]
                left, top, right, bottom = r["img_bounds"]
                raw_crop = screen.crop((left, top, right, bottom))
                clean_img = remove_black_background(raw_crop)

                out_file = img_dir / f"{row_id}.png"
                clean_img.save(out_file, format="PNG")

                by_id[row_id]["image"] = str(out_file)
                done_ids.add(row_id)

        print(
            f"Schritt {step + 1}: {len(done_ids)}/{len(by_id)} Bilder sauber neu erstellt"
            + (" (Listenende-Fallback aktiv)" if at_scroll_end else "")
        )

        if unchanged_rounds >= 2:
            break

        prev_signature = current_signature
        swipe_down()
        time.sleep(pause_after_swipe)

    with open(p_json, "w", encoding="utf-8") as f:
        json.dump(list(by_id.values()), f, ensure_ascii=False, indent=2)

    print(f"Fertig: {len(done_ids)} von {len(by_id)} Einträgen aktualisiert.")


if __name__ == "__main__":
    rebuild_images()