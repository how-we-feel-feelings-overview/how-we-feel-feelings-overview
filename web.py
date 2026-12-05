import html
import json
import math
import re
import shutil
import time
import webbrowser
from pathlib import Path

DEFAULT_COORDS: dict[str, tuple[float, float]] = {
    "excited": (75.0, 85.0),
    "energized": (65.0, 85.0),
    "happy": (80.0, 55.0),
    "joy": (85.0, 65.0),
    "surprised": (15.0, 75.0),
    "curious": (45.0, 55.0),
    "interested": (50.0, 40.0),
    "focused": (35.0, 45.0),
    "hopeful": (65.0, 35.0),
    "confident": (65.0, 45.0),
    "proud": (70.0, 40.0),
    "love": (90.0, 30.0),
    "grateful": (80.0, 10.0),
    "trust": (60.0, 10.0),
    "respected": (65.0, 15.0),
    "accepted": (70.0, 0.0),
    "valued": (75.0, 5.0),
    "cared": (75.0, -5.0),
    "safe": (60.0, -25.0),
    "secure": (55.0, -20.0),
    "calm": (55.0, -65.0),
    "peaceful": (65.0, -75.0),
    "anger": (-60.0, 80.0),
    "frustrated": (-55.0, 65.0),
    "annoyed": (-45.0, 50.0),
    "irritated": (-45.0, 55.0),
    "anxious": (-65.0, 70.0),
    "worried": (-55.0, 45.0),
    "tense": (-50.0, 60.0),
    "restless": (-35.0, 65.0),
    "overwhelmed": (-65.0, 55.0),
    "jealous": (-55.0, 40.0),
    "envious": (-45.0, 25.0),
    "disgusted": (-70.0, 25.0),
    "contempt": (-60.0, 15.0),
    "confused": (-25.0, 15.0),
    "guilty": (-55.0, -20.0),
    "ashamed": (-65.0, -35.0),
    "hurt": (-70.0, -25.0),
    "pain": (-80.0, -30.0),
    "rejected": (-70.0, -40.0),
    "unwanted": (-65.0, -50.0),
    "helpless": (-55.0, -55.0),
    "powerless": (-55.0, -60.0),
    "alone": (-35.0, -45.0),
    "lonely": (-60.0, -65.0),
    "isolated": (-50.0, -55.0),
    "sadness": (-70.0, -65.0),
    "grief": (-80.0, -60.0),
    "loss": (-70.0, -50.0),
    "tired": (-20.0, -80.0),
    "exhausted": (-35.0, -95.0),
}

SYNONYMS: dict[str, str] = {
    "worry": "worried",
    "worries": "worried",
    "unease": "uneasy",
    "uneasiness": "uneasy",
    "threat": "afraid",
    "fearful": "frightened",
    "fears": "frightened",
    "troubled": "troubled",
    "concern": "concerned",
    "concerns": "concerned",
    "focused": "focused",
    "focus": "focused",
    "interested": "interested",
    "interest": "interested",
    "disinterested": "disengaged",
    "love": "in_love",
    "respect": "respected",
    "fondness": "affectionate",
    "vitality": "alive",
    "wonder": "amazed",
    "funny": "amused",
    "entertaining": "amused",
    "injustice": "angry",
    "suffering": "anguished",
    "pain": "hurting",
    "displeasing": "annoyed",
    "uncomfortable": "uncomfortable",
    "uncertain": "uncertain",
    "uncertainty": "uncertain",
    "enthusiasm": "enthusiastic",
    "recognized": "appreciated",
    "worthy": "appreciated",
    "surprised": "surprised",
    "impressed": "astonished",
    "content": "content",
    "loss": "grief",
    "trust": "connected",
    "indifference": "indifferent",
    "discomfort": "discomfort",
    "thankful": "thankful",
    "fortunate": "blessed",
    "joy": "joyful",
    "sad": "sad",
    "gloom": "blue",
    "gloomy": "morose",
    "dispirited": "dispirited",
    "depressing": "depressed",
    "cheerful": "cheerful",
    "lively": "buoyant",
    "stress": "stressed",
    "agitation": "agitated",
    "lighthearted": "carefree",
    "relaxed": "relaxed",
    "easygoing": "mellow",
    "reassured": "comfortable",
    "care": "compassionate",
    "capable": "competent",
    "confused": "confused",
    "confusion": "confused",
    "disgust": "disgusted",
    "disappointed": "disappointed",
    "disappointment": "disappointed",
    "depressed": "depressed",
    "wishing": "desire",
    "wish": "wishful",
    "longing": "longing",
    "miserable": "miserable",
    "hopelessness": "despair",
    "hopeful": "hopeful",
    "dissatisfied": "dissatisfied",
    "confidence": "confident",
    "confident": "confident",
    "admired": "disenchanted",
    "annoyed": "annoyed",
    "dislike": "disgusted",
    "determination": "determined",
    "unhappy": "unhappy",
    "disapproving": "displeased",
    "diverted": "distracted",
    "unwell": "poopy",
    "anxiety": "anxious",
    "shock": "shocked",
    "impatient": "irked",
    "happiness": "happy",
    "joyful": "joyful",
    "proud": "proud",
    "delight": "delighted",
    "connection": "connected",
    "energized": "energized",
    "pleasure": "enjoyment",
    "furious": "furious",
    "anger": "angry",
    "captivated": "enthralled",
    "desire": "desire",
    "wellbeing": "whole",
    "centered": "even_tempered",
    "balanced": "balanced",
    "irritation": "irritated",
    "excited": "excited",
    "unwanted": "abandoned",
    "exhausted": "exhausted",
    "drained": "fatigued",
    "attracted": "fascinated",
    "shocked": "shocked",
    "foolish": "foolish",
    "alone": "lonely",
    "delicate": "fragile",
    "disorganized": "frazzled",
    "afraid": "afraid",
    "upset": "upset",
    "accomplished": "accomplished",
    "manipulated": "gaslit",
    "pleased": "pleased",
    "grateful": "grateful",
    "pessimistic": "pessimistic",
    "silly": "silly",
    "sleepy": "groggy",
    "stable": "stable",
    "guilty": "guilty",
    "distress": "distressed",
    "helpless": "helpless",
    "unsure": "uncertain",
    "optimistic": "optimistic",
    "defeated": "defeated",
    "despair": "despair",
    "fear": "afraid",
    "hurt": "hurting",
    "energetic": "energized",
    "disgusting": "disgusted",
    "emotion": "impassioned",
    "composed": "poised",
    "attachment": "connected",
    "inadequate": "inadequate",
    "conflicting": "conflicted",
    "caring": "compassionate",
    "angry": "angry",
    "unconfident": "insecure",
    "irritated": "irritated",
    "rejected": "rejected",
    "jumpy": "jittery",
    "judgment": "judged",
    "motivation": "motivated",
    "sadness": "sad",
    "missing": "hollow",
    "boredom": "bored",
    "bored": "bored",
    "tired": "tired",
    "peaceful": "peaceful",
    "calm": "calm",
    "tension": "tense",
    "trapped": "trapped",
    "problem": "troubled",
    "conflict": "conflicted",
    "gratitude": "grateful",
    "clarity": "clear",
    "unsteady": "unstable",
    "bubbly": "upbeat",
    "accepted": "accepted",
    "harm": "hurting",
    "strength": "empowered",
}

WORD_RE = re.compile(r"[a-zA-ZäöüÄÖÜß]{2,}")
AXIS_SCALE = 3.6
GRID_STEP = 10.0


def log_step(msg: str) -> None:
    print(msg, flush=True)


def clamp_coord(val: float) -> float:
    return round(max(-100.0, min(100.0, float(val))), 1)


def resolve_emotion_coords(item: dict, title: str, description: str, idx: int) -> tuple[float, float]:
    if "valence" in item and "energy" in item:
        return clamp_coord(item["valence"]), clamp_coord(item["energy"])
    if "x" in item and "y" in item:
        return clamp_coord(item["x"]), clamp_coord(item["y"])

    candidates = [title.lower()] + [w.lower() for w in WORD_RE.findall(f"{title} {description}")]
    for key in candidates:
        if key in DEFAULT_COORDS:
            return DEFAULT_COORDS[key]

    fx = (((idx * 37) % 161) - 80) * 1.0
    fy = (((idx * 61) % 161) - 80) * 1.0
    return clamp_coord(fx), clamp_coord(fy)


def inner_font_size(size: float) -> float:
    return round(max(8.0, min(22.0, size * 0.42)), 1)


def box_rect(p: dict, size: float, gap: float = 1.5) -> tuple[float, float, float, float]:
    half = size * 0.5 + gap
    return (p["wx"] - half, p["wy"] - half, p["wx"] + half, p["wy"] + half)


def rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def count_box_overlaps(points: list[dict], size: float, gap: float = 1.5) -> int:
    overlaps = 0
    n = len(points)
    for i in range(n):
        ra = box_rect(points[i], size, gap)
        for j in range(i + 1, n):
            rb = box_rect(points[j], size, gap)
            if rects_overlap(ra, rb):
                overlaps += 1
    return overlaps


def fit_sizes_without_moving_points(points: list[dict]) -> float:
    t0 = time.perf_counter()
    for p in points:
        p["wx"] = round(p["x"] * AXIS_SCALE, 1)
        p["wy"] = round(-p["y"] * AXIS_SCALE, 1)

    start_size = 46.0
    min_size = 14.0
    step_size = 1.0
    max_tolerable_overlaps = 2

    best_size = min_size
    best_overlaps = count_box_overlaps(points, min_size)

    size = start_size
    step_idx = 0
    log_step(f"[Layout] Starte Größenanpassung für {len(points)} Bilder auf festen Koordinaten...")

    while size >= min_size - 1e-9:
        step_idx += 1
        ov = count_box_overlaps(points, size)
        if ov <= best_overlaps:
            best_overlaps = ov
            best_size = size

        log_step(f"[Layout] Schritt {step_idx}: Bildgröße {size:.1f}px -> {ov} Überschneidungen")

        if ov <= max_tolerable_overlaps:
            best_size = size
            best_overlaps = ov
            break

        size = round(size - step_size, 2)

    for p in points:
        p["size"] = round(best_size, 1)
        p["fontSize"] = inner_font_size(best_size)

    log_step(
        f"[Layout] Größenrechnung fertig in {time.perf_counter() - t0:.2f}s: "
        f"Bildgröße={best_size:.1f}px (Rest-Überschneidungen: {best_overlaps})."
    )
    return best_size


def build_compacted_grid(points: list[dict], step: float = GRID_STEP) -> dict:
    t0 = time.perf_counter()
    n_steps = int(round(200.0 / step))
    x_coords = [round(-100.0 + i * step, 1) for i in range(n_steps + 1)]
    y_coords = [round(100.0 - i * step, 1) for i in range(n_steps + 1)]

    log_step(f"[Grid] Lege {len(y_coords)}x{len(x_coords)}-Grid (Schrittweite {step}) über {len(points)} Elemente...")

    assigned_cell: dict[tuple[int, int], int] = {}
    grid_centers = [
        (r_idx, c_idx, gx * AXIS_SCALE, -gy * AXIS_SCALE)
        for r_idx, gy in enumerate(y_coords)
        for c_idx, gx in enumerate(x_coords)
    ]

    for p_idx, p in enumerate(points):
        ranked_cells = sorted(
            grid_centers,
            key=lambda gc: math.hypot(p["wx"] - gc[2], p["wy"] - gc[3]),
        )
        for r_idx, c_idx, _, _ in ranked_cells:
            if (r_idx, c_idx) not in assigned_cell:
                assigned_cell[(r_idx, c_idx)] = p_idx
                break

    log_step(f"[Grid] {len(assigned_cell)} Grid-Felder mit jeweils genau einer Emotion belegt.")

    non_empty_rows = sorted({r for r, _ in assigned_cell.keys()})
    non_empty_cols = sorted({c for _, c in assigned_cell.keys()})

    removed_rows = len(y_coords) - len(non_empty_rows)
    removed_cols = len(x_coords) - len(non_empty_cols)
    log_step(
        f"[Grid] Entferne {removed_rows} leere Zeilen und {removed_cols} leere Spalten -> "
        f"kompaktes Grid: {len(non_empty_rows)} Zeilen x {len(non_empty_cols)} Spalten."
    )

    row_map = {orig_r: new_r for new_r, orig_r in enumerate(non_empty_rows)}
    col_map = {orig_c: new_c for new_c, orig_c in enumerate(non_empty_cols)}

    cells: list[dict] = []
    for (orig_r, orig_c), p_idx in sorted(assigned_cell.items(), key=lambda kv: (row_map[kv[0][0]], col_map[kv[0][1]])):
        p = points[p_idx]
        nr = row_map[orig_r]
        nc = col_map[orig_c]
        p["gridRow"] = nr
        p["gridCol"] = nc
        p["gridX"] = x_coords[orig_c]
        p["gridY"] = y_coords[orig_r]
        cells.append({
            "row": nr,
            "col": nc,
            "x": x_coords[orig_c],
            "y": y_coords[orig_r],
            "pointId": p["id"],
        })

    log_step(f"[Grid] Fertig in {time.perf_counter() - t0:.2f}s.")
    return {
        "rows": len(non_empty_rows),
        "cols": len(non_empty_cols),
        "rowLabels": [y_coords[r] for r in non_empty_rows],
        "colLabels": [x_coords[c] for c in non_empty_cols],
        "cells": cells,
    }


def attach_emotion_cross_references(points: list[dict]) -> None:
    point_by_id = {p["id"]: p for p in points}
    term_to_target: dict[str, dict] = {}

    for p in points:
        variants = {
            p["title"].strip().lower(),
            p["id"].strip().lower().replace("_", " "),
            p["id"].strip().lower(),
        }
        for v in variants:
            if len(v) >= 2 and v not in term_to_target:
                term_to_target[v] = p

    for syn_term, target_id in SYNONYMS.items():
        key = syn_term.strip().lower()
        target = point_by_id.get(target_id)
        if len(key) >= 2 and target and key not in term_to_target:
            term_to_target[key] = target

    sorted_terms = sorted(term_to_target.keys(), key=len, reverse=True)
    if not sorted_terms:
        for p in points:
            p["mentionedBy"] = []
        return

    pattern = re.compile(
        r"(?<![a-zA-ZäöüÄÖÜß_])(" + "|".join(re.escape(t) for t in sorted_terms) + r")(?![a-zA-ZäöüÄÖÜß_])",
        re.IGNORECASE,
    )

    incoming: dict[str, list[dict]] = {p["id"]: [] for p in points}
    seen_pairs: set[tuple[str, str]] = set()

    for src in points:
        desc = src.get("description") or ""
        for m in pattern.finditer(desc):
            matched_key = m.group(1).lower()
            tgt = term_to_target.get(matched_key)
            if tgt and tgt["id"] != src["id"]:
                pair = (tgt["id"], src["id"])
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
                    incoming[tgt["id"]].append({
                        "id": src["id"],
                        "title": src["title"],
                        "title_de": src.get("title_de") or src["title"],
                    })

    for p in points:
        p["mentionedBy"] = sorted(incoming.get(p["id"], []), key=lambda x: x["title"].lower())


def normalize_relative_asset_path(img_rel: str | None) -> str | None:
    if not img_rel:
        return None
    cleaned = str(img_rel).strip().lstrip("/").replace("\\", "/")
    return cleaned or None


def build_coordinate_data(moods: list[dict], base_dir: Path) -> dict:
    log_step(f"[Daten] Lade {len(moods)} Emotionen...")
    points: list[dict] = []

    for idx, item in enumerate(moods):
        emo_id = str(item.get("id") or f"emo_{idx}")
        title = (item.get("title") or emo_id).strip()
        description = (item.get("description") or "").strip()
        title_de = (item.get("title_de") or title).strip()
        description_de = (item.get("description_de") or "").strip()
        img_rel = normalize_relative_asset_path(item.get("image"))
        img_src = img_rel

        x, y = resolve_emotion_coords(item, title, description, idx)
        points.append({
            "id": emo_id,
            "title": title,
            "title_de": title_de,
            "description": description,
            "description_de": description_de,
            "image": img_src,
            "assetPath": img_rel,
            "x": x,
            "y": y,
            "size": 30.0,
            "fontSize": 14.0,
        })

    attach_emotion_cross_references(points)
    final_size = fit_sizes_without_moving_points(points)
    grid_data = build_compacted_grid(points, step=GRID_STEP)
    return {
        "points": points,
        "axisScale": AXIS_SCALE,
        "boxSize": final_size,
        "grid": grid_data,
        "synonyms": SYNONYMS,
    }


def generate_html(data: dict, output_html: Path) -> None:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    safe_title = html.escape("Emotions-Grid")

    html_content = f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0, user-scalable=yes" />
  <title>{safe_title}</title>
  <style>
    :root {{
      --bg: #4a5058;
      --panel: #3c4249;
      --border: #636b75;
      --text: #0a0c0f;
      --muted: #1e2329;
      --accent: #000000;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      overflow: hidden;
      user-select: none;
      -webkit-user-select: none;
      touch-action: none;
    }}
    #canvas {{
      display: block;
      width: 100vw;
      height: 100vh;
      cursor: grab;
      touch-action: none;
    }}
    #canvas.dragging {{ cursor: grabbing; }}
    .hud {{
      position: fixed;
      top: 12px;
      left: 12px;
      max-width: calc(100vw - 24px);
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
      background: rgba(88, 95, 104, 0.92);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 8px 12px;
      z-index: 10;
      font-size: 13px;
      color: #090b0d;
      touch-action: manipulation;
    }}
    .hud input[type="search"] {{
      background: rgba(255, 255, 255, 0.78);
      color: #050709;
      border: 1px solid rgba(10, 12, 15, 0.4);
      border-radius: 6px;
      padding: 5px 9px;
      font: inherit;
      width: 190px;
      outline: none;
    }}
    .hud input[type="search"]:focus {{
      background: rgba(255, 255, 255, 0.95);
      border-color: #000000;
    }}
    .hud button {{
      background: #6a727c;
      color: #090b0d;
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 5px 10px;
      cursor: pointer;
      font-weight: 600;
    }}
    .hud button:hover {{ background: #7b848f; }}
    .muted {{ color: #161a1f; }}
    #inspector {{
      position: fixed;
      top: 14px;
      right: 14px;
      width: 340px;
      max-width: calc(100vw - 28px);
      max-height: calc(100vh - 28px);
      overflow-y: auto;
      background: rgba(88, 95, 104, 0.96);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px;
      z-index: 10;
      display: none;
      color: #090b0d;
      user-select: text;
      -webkit-user-select: text;
      touch-action: pan-y;
    }}
    #inspector.open {{ display: block; }}
    @media (max-width: 720px) {{
      #inspector {{
        top: auto;
        bottom: 12px;
        left: 12px;
        right: 12px;
        width: auto;
        max-height: 52vh;
      }}
    }}
    #inspector .close-btn {{
      float: right;
      background: transparent;
      color: #090b0d;
      border: none;
      font-size: 18px;
      cursor: pointer;
      font-weight: 700;
    }}
    #inspector > div img:not(.emo-link-img) {{
      width: 100%;
      max-height: 160px;
      object-fit: contain;
      background: transparent;
      border-radius: 10px;
      display: block;
      margin-bottom: 10px;
    }}
    .de-box {{
      margin-top: 10px;
      padding: 8px 10px;
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.16);
      border: 1px solid rgba(10, 12, 15, 0.2);
      font-size: 13px;
      line-height: 1.5;
    }}
    .emo-link {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      vertical-align: middle;
      background: rgba(255, 255, 255, 0.24);
      color: #050709;
      border: 1px solid rgba(10, 12, 15, 0.35);
      border-radius: 6px;
      padding: 2px 7px;
      margin: 1px 2px;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
      text-decoration: underline;
      text-underline-offset: 2px;
    }}
    .emo-link:hover {{
      background: rgba(255, 255, 255, 0.45);
    }}
    .emo-link-img {{
      width: 18px;
      height: 18px;
      object-fit: contain;
      flex: 0 0 18px;
      display: inline-block;
    }}
    .ref-section {{
      margin-top: 14px;
      padding-top: 10px;
      border-top: 1px solid rgba(10, 12, 15, 0.25);
    }}
    .ref-title {{
      font-size: 12px;
      font-weight: 700;
      margin-bottom: 6px;
      color: #090b0d;
    }}
    .ref-list {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
  </style>
</head>
<body>
  <div class="hud">
    <strong>Emotions-Grid</strong>
    <input id="search-input" type="search" placeholder="Emotion suchen..." aria-label="Emotion suchen" />
    <button id="search-next" type="button" title="Nächster Treffer">↓</button>
    <span class="muted" id="search-count"></span>
    <button id="lang-toggle" type="button" title="Sprache der Grid-Titel wechseln">Grid: EN</button>
    <button id="zoom-in" type="button">+</button>
    <button id="zoom-out" type="button">−</button>
    <button id="zoom-reset" type="button">Reset</button>
    <span class="muted" id="stats"></span>
  </div>

  <aside id="inspector">
    <button class="close-btn" id="close-inspector">×</button>
    <div id="inspector-content"></div>
  </aside>

  <canvas id="canvas"></canvas>

  <script>
    const DATA = {payload};
    const canvas = document.getElementById("canvas");
    const ctx = canvas.getContext("2d");
    const inspector = document.getElementById("inspector");
    const inspectorContent = document.getElementById("inspector-content");
    const statsEl = document.getElementById("stats");
    const searchInput = document.getElementById("search-input");
    const searchNextBtn = document.getElementById("search-next");
    const searchCountEl = document.getElementById("search-count");
    const langToggleBtn = document.getElementById("lang-toggle");

    let dpr = Math.max(1, window.devicePixelRatio || 1);
    let width = Math.max(1, window.innerWidth);
    let height = Math.max(1, window.innerHeight);

    function applyCanvasSize() {{
      dpr = Math.max(1, window.devicePixelRatio || 1);
      width = Math.max(1, window.innerWidth);
      height = Math.max(1, window.innerHeight);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
    }}
    applyCanvasSize();

    let gridLang = "en";

    function getGridTitle(p) {{
      if (gridLang === "de" && p.title_de) {{
        return p.title_de;
      }}
      return p.title;
    }}

    const GRID = DATA.grid || {{ rows: 1, cols: 1, rowLabels: [0], colLabels: [0], cells: [] }};
    const SYNONYM_MAP = DATA.synonyms || {{}};
    const CELL_W = Math.max(64, (DATA.boxSize || 30) + 32);
    const CELL_H = Math.max(64, (DATA.boxSize || 30) + 32);
    const PAD_LEFT = 56;
    const PAD_TOP = 36;

    const totalGridW = GRID.cols * CELL_W;
    const totalGridH = GRID.rows * CELL_H;

    let camX = 0;
    let camY = 0;
    let zoom = 1;
    let animFrame = null;

    let isPanning = false;
    let panStartX = 0;
    let panStartY = 0;
    let clickedPoint = null;
    let selectedPoint = null;
    let downPos = {{ x: 0, y: 0 }};

    // Multi-Touch Pinch-to-Zoom Zustand
    let pinchActive = false;
    let pinchStartDist = 0;
    let pinchStartZoom = 1;
    let pinchStartWorldCenter = {{ x: 0, y: 0 }};
    let touchMovedDist = 0;
    let touchStartSingle = null;

    let searchMatches = [];
    let searchMatchSet = new Set();
    let searchIndex = -1;

    const points = (DATA.points || []).map((p) => {{
      const img = new Image();
      if (p.image) {{
        img.src = p.image;
        img.onload = () => scheduleRender();
      }}
      const col = typeof p.gridCol === "number" ? p.gridCol : 0;
      const row = typeof p.gridRow === "number" ? p.gridRow : 0;
      const cellX = PAD_LEFT + col * CELL_W;
      const cellY = PAD_TOP + row * CELL_H;
      return {{ ...p, img, cellX, cellY }};
    }});

    const pointById = new Map(points.map((p) => [p.id, p]));

    const termToTargetId = new Map();
    for (const p of points) {{
      const candidates = [
        p.title.trim().toLowerCase(),
        p.id.trim().toLowerCase().replaceAll("_", " "),
        p.id.trim().toLowerCase(),
      ];
      for (const c of candidates) {{
        if (c && c.length >= 2 && !termToTargetId.has(c)) {{
          termToTargetId.set(c, p.id);
        }}
      }}
    }}
    for (const [synTerm, targetId] of Object.entries(SYNONYM_MAP)) {{
      const key = String(synTerm).trim().toLowerCase();
      if (key.length >= 2 && pointById.has(targetId) && !termToTargetId.has(key)) {{
        termToTargetId.set(key, targetId);
      }}
    }}

    const sortedTerms = Array.from(termToTargetId.keys()).sort((a, b) => b.length - a.length);

    function escapeRegex(str) {{
      return str.replace(/[.*+?^${{}}()|[\\]\\\\]/g, "\\\\$&");
    }}

    const descLinkRegex = sortedTerms.length
      ? new RegExp(
          `(?<![a-zA-ZäöüÄÖÜß_])(${{sortedTerms.map((t) => escapeRegex(t)).join("|")}})(?![a-zA-ZäöüÄÖÜß_])`,
          "gi"
        )
      : null;

    statsEl.textContent = `${{points.length}} Emotionen · Grid ${{GRID.rows}}×${{GRID.cols}}`;

    function stopAnimation() {{
      if (animFrame !== null) {{
        cancelAnimationFrame(animFrame);
        animFrame = null;
      }}
    }}

    function resetView() {{
      stopAnimation();
      const fullW = totalGridW + PAD_LEFT + 40;
      const fullH = totalGridH + PAD_TOP + 40;
      zoom = Math.max(0.25, Math.min(1.6, Math.min((width - 80) / Math.max(100, fullW), (height - 80) / Math.max(100, fullH))));
      camX = (width - fullW * zoom) * 0.5 + PAD_LEFT * zoom * 0.5;
      camY = Math.max(54, (height - fullH * zoom) * 0.5 + PAD_TOP * zoom * 0.5);
    }}

    resetView();

    let queued = false;
    function scheduleRender() {{
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => {{
        queued = false;
        render();
      }});
    }}

    function screenToWorld(sx, sy) {{
      return {{ x: (sx - camX) / zoom, y: (sy - camY) / zoom }};
    }}

    function zoomAroundScreenPoint(factor, sx, sy) {{
      stopAnimation();
      const before = screenToWorld(sx, sy);
      zoom = Math.max(0.2, Math.min(4.0, zoom * factor));
      camX = sx - before.x * zoom;
      camY = sy - before.y * zoom;
      scheduleRender();
    }}

    function getCellRect(p) {{
      return {{ x: p.cellX, y: p.cellY, w: CELL_W, h: CELL_H }};
    }}

    function findPointAt(wx, wy) {{
      for (let i = points.length - 1; i >= 0; i--) {{
        const p = points[i];
        const r = getCellRect(p);
        if (wx >= r.x && wx <= r.x + r.w && wy >= r.y && wy <= r.y + r.h) {{
          return p;
        }}
      }}
      return null;
    }}

    function escapeHtml(s) {{
      return String(s)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
    }}

    function renderEmotionButton(targetId, labelText) {{
      const target = pointById.get(targetId);
      const imgHtml = target && target.image
        ? `<img class="emo-link-img" src="${{escapeHtml(target.image)}}" alt="" onerror="this.style.display='none'" />`
        : "";
      return `<button type="button" class="emo-link" data-jump-id="${{escapeHtml(targetId)}}">${{imgHtml}}<span>${{escapeHtml(labelText)}}</span></button>`;
    }}

    function formatDescriptionWithLinks(desc, currentId) {{
      const text = desc || "Keine Beschreibung vorhanden.";
      if (!descLinkRegex || !desc) return escapeHtml(text);

      let result = "";
      let lastIndex = 0;
      descLinkRegex.lastIndex = 0;
      let match;
      while ((match = descLinkRegex.exec(desc)) !== null) {{
        const matchedText = match[0];
        const targetId = termToTargetId.get(matchedText.toLowerCase());
        const start = match.index;
        const end = start + matchedText.length;

        result += escapeHtml(desc.slice(lastIndex, start));
        if (targetId && targetId !== currentId && pointById.has(targetId)) {{
          result += renderEmotionButton(targetId, matchedText);
        }} else {{
          result += escapeHtml(matchedText);
        }}
        lastIndex = end;
      }}
      result += escapeHtml(desc.slice(lastIndex));
      return result;
    }}

    function focusPoint(targetId) {{
      const target = pointById.get(targetId);
      if (!target) return;

      openInspector(target, false);
      stopAnimation();

      const isMobile = width <= 720;
      const inspectorWidth = !isMobile && inspector.classList.contains("open") ? 360 : 0;
      const inspectorHeight = isMobile && inspector.classList.contains("open") ? height * 0.45 : 0;
      const availW = Math.max(200, width - inspectorWidth);
      const availH = Math.max(200, height - inspectorHeight);

      const targetZoom = Math.max(zoom, Math.min(1.8, Math.max(0.9, Math.min(availW / (CELL_W * 3.2), availH / (CELL_H * 3.2)))));
      const centerWx = target.cellX + CELL_W * 0.5;
      const centerWy = target.cellY + CELL_H * 0.5;

      const targetCamX = availW * 0.5 - centerWx * targetZoom;
      const targetCamY = availH * 0.5 - centerWy * targetZoom;

      const startZoom = zoom;
      const startCamX = camX;
      const startCamY = camY;
      const duration = 360;
      const tStart = performance.now();

      function stepAnim(now) {{
        const t = Math.min(1, (now - tStart) / duration);
        const ease = 1 - Math.pow(1 - t, 3);
        zoom = startZoom + (targetZoom - startZoom) * ease;
        camX = startCamX + (targetCamX - startCamX) * ease;
        camY = startCamY + (targetCamY - startCamY) * ease;
        render();
        if (t < 1) {{
          animFrame = requestAnimationFrame(stepAnim);
        }} else {{
          animFrame = null;
        }}
      }}
      animFrame = requestAnimationFrame(stepAnim);
    }}

    function runSearch(jumpToCurrent = true) {{
      const q = searchInput.value.trim().toLowerCase();
      if (!q) {{
        searchMatches = [];
        searchMatchSet = new Set();
        searchIndex = -1;
        searchCountEl.textContent = "";
        scheduleRender();
        return;
      }}

      const matchedIds = new Set();
      for (const [synTerm, targetId] of Object.entries(SYNONYM_MAP)) {{
        if (String(synTerm).toLowerCase().includes(q) && pointById.has(targetId)) {{
          matchedIds.add(targetId);
        }}
      }}

      searchMatches = points.filter((p) => {{
        if (matchedIds.has(p.id)) return true;
        const hay = `${{p.title}} ${{p.title_de || ""}} ${{p.id}} ${{p.description || ""}} ${{p.description_de || ""}} x:${{p.x}} y:${{p.y}}`.toLowerCase();
        return hay.includes(q);
      }});

      searchMatchSet = new Set(searchMatches.map((p) => p.id));

      if (!searchMatches.length) {{
        searchIndex = -1;
        searchCountEl.textContent = "0/0";
        scheduleRender();
        return;
      }}

      searchIndex = 0;
      searchCountEl.textContent = `1/${{searchMatches.length}}`;
      if (jumpToCurrent) {{
        focusPoint(searchMatches[0].id);
      }} else {{
        scheduleRender();
      }}
    }}

    function stepSearchMatch(delta) {{
      if (!searchMatches.length) return;
      searchIndex = (searchIndex + delta + searchMatches.length) % searchMatches.length;
      searchCountEl.textContent = `${{searchIndex + 1}}/${{searchMatches.length}}`;
      focusPoint(searchMatches[searchIndex].id);
    }}

    searchInput.addEventListener("input", () => runSearch(true));
    searchInput.addEventListener("keydown", (e) => {{
      if (e.key === "Enter") {{
        e.preventDefault();
        if (!searchMatches.length) {{
          runSearch(true);
        }} else {{
          stepSearchMatch(e.shiftKey ? -1 : 1);
        }}
      }} else if (e.key === "Escape") {{
        searchInput.value = "";
        runSearch(false);
        searchInput.blur();
      }}
    }});
    searchNextBtn.addEventListener("click", () => {{
      if (!searchMatches.length) {{
        runSearch(true);
      }} else {{
        stepSearchMatch(1);
      }}
    }});

    langToggleBtn.addEventListener("click", () => {{
      gridLang = gridLang === "en" ? "de" : "en";
      langToggleBtn.textContent = gridLang === "en" ? "Grid: EN" : "Grid: DE";
      scheduleRender();
    }});

    function openInspector(p, shouldCenter = false) {{
      selectedPoint = p;
      const imgHtml = p.image
        ? `<img src="${{escapeHtml(p.image)}}" alt="${{escapeHtml(p.title)}}" onerror="this.style.display='none'" />`
        : "";

      const descHtml = formatDescriptionWithLinks(p.description, p.id);
      const deHtml = (p.title_de || p.description_de)
        ? `<div class="de-box"><strong>DE: ${{escapeHtml(p.title_de || p.title)}}</strong><br/>${{escapeHtml(p.description_de || "")}}</div>`
        : "";
      const mentionedBy = Array.isArray(p.mentionedBy) ? p.mentionedBy : [];
      const refsHtml = mentionedBy.length
        ? `<div class="ref-list">${{mentionedBy
            .map((ref) => renderEmotionButton(ref.id, ref.title))
            .join("")}}</div>`
        : `<div class="muted" style="font-size:12px;">Von keiner anderen Emotion erwähnt.</div>`;

      inspectorContent.innerHTML = `
        <h2 style="margin:0 0 6px 0;">${{escapeHtml(p.title)}}</h2>
        <div class="muted" style="font-size:12px; margin-bottom:10px;">
          X (angenehm/unangenehm): <strong>${{p.x}}</strong> · Y (Energie): <strong>${{p.y}}</strong><br/>
          Grid-Feld: <strong>X=${{p.gridX ?? p.x}}, Y=${{p.gridY ?? p.y}}</strong>
        </div>
        ${{imgHtml}}
        <p style="margin:0; font-size:14px; line-height:1.55;">${{descHtml}}</p>
        ${{deHtml}}
        <div class="ref-section">
          <div class="ref-title">Wird erwähnt von (${{mentionedBy.length}}):</div>
          ${{refsHtml}}
        </div>
      `;
      inspector.classList.add("open");
      scheduleRender();
      if (shouldCenter) {{
        focusPoint(p.id);
      }}
    }}

    inspectorContent.addEventListener("click", (e) => {{
      const btn = e.target.closest("[data-jump-id]");
      if (!btn) return;
      const jumpId = btn.getAttribute("data-jump-id");
      if (jumpId) {{
        focusPoint(jumpId);
      }}
    }});

    function fitTextToFullWidth(text, targetWidth, maxHeight) {{
      if (!text) return 8;
      let size = Math.min(maxHeight, Math.max(8, targetWidth * 0.45));
      ctx.font = `800 ${{size}}px system-ui, sans-serif`;
      const measured = ctx.measureText(text).width;
      if (measured > 0) {{
        size = size * (targetWidth / measured);
      }}
      size = Math.max(6, Math.min(maxHeight, size));
      ctx.font = `800 ${{size}}px system-ui, sans-serif`;
      while (size > 5 && ctx.measureText(text).width > targetWidth) {{
        size -= 0.5;
        ctx.font = `800 ${{size}}px system-ui, sans-serif`;
      }}
      return size;
    }}

    function drawGrid() {{
      ctx.strokeStyle = "rgba(15, 20, 26, 0.25)";
      ctx.lineWidth = 1;

      for (let r = 0; r <= GRID.rows; r++) {{
        const y = PAD_TOP + r * CELL_H;
        ctx.beginPath();
        ctx.moveTo(PAD_LEFT, y);
        ctx.lineTo(PAD_LEFT + totalGridW, y);
        ctx.stroke();
      }}

      for (let c = 0; c <= GRID.cols; c++) {{
        const x = PAD_LEFT + c * CELL_W;
        ctx.beginPath();
        ctx.moveTo(x, PAD_TOP);
        ctx.lineTo(x, PAD_TOP + totalGridH);
        ctx.stroke();
      }}

      ctx.font = "700 10px system-ui, sans-serif";
      ctx.fillStyle = "#14181d";
      ctx.textAlign = "center";
      ctx.textBaseline = "bottom";
      (GRID.colLabels || []).forEach((lbl, idx) => {{
        const cx = PAD_LEFT + idx * CELL_W + CELL_W * 0.5;
        ctx.fillText(`X:${{lbl}}`, cx, PAD_TOP - 6);
      }});

      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      (GRID.rowLabels || []).forEach((lbl, idx) => {{
        const cy = PAD_TOP + idx * CELL_H + CELL_H * 0.5;
        ctx.fillText(`Y:${{lbl}}`, PAD_LEFT - 8, cy);
      }});
    }}

    function render() {{
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, width, height);
      ctx.save();
      ctx.translate(camX, camY);
      ctx.scale(zoom, zoom);

      drawGrid();

      const hasSearch = searchMatchSet.size > 0;

      for (const p of points) {{
        const isSel = selectedPoint && selectedPoint.id === p.id;
        const isMatch = searchMatchSet.has(p.id);
        const rect = getCellRect(p);
        const label = getGridTitle(p);

        ctx.save();
        ctx.beginPath();
        ctx.rect(rect.x, rect.y, rect.w, rect.h);
        ctx.clip();

        if (hasSearch && !isMatch) {{
          ctx.globalAlpha = 0.28;
        }}

        if (isMatch) {{
          ctx.fillStyle = "rgba(255, 255, 255, 0.24)";
          ctx.fillRect(rect.x, rect.y, rect.w, rect.h);
        }}

        if (isSel) {{
          ctx.fillStyle = "rgba(255, 255, 255, 0.22)";
          ctx.fillRect(rect.x, rect.y, rect.w, rect.h);
        }}

        if (p.img && p.img.complete && p.img.naturalWidth > 0) {{
          ctx.drawImage(p.img, rect.x, rect.y, rect.w, rect.h);
        }}

        const padX = 4;
        const maxTextW = Math.max(8, rect.w - padX * 2);
        const maxTextH = Math.max(10, rect.h * 0.55);
        const fsize = fitTextToFullWidth(label, maxTextW, maxTextH);

        ctx.font = `800 ${{fsize}}px system-ui, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = "#000000";
        ctx.fillText(label, rect.x + rect.w * 0.5, rect.y + rect.h * 0.5, maxTextW);

        if (isSel || isMatch) {{
          ctx.strokeStyle = "#000000";
          ctx.lineWidth = isSel ? 2.5 : 1.5;
          ctx.strokeRect(rect.x + 1, rect.y + 1, rect.w - 2, rect.h - 2);
        }}

        ctx.restore();
      }}

      ctx.restore();
    }}

    canvas.addEventListener("mousedown", (e) => {{
      stopAnimation();
      downPos = {{ x: e.clientX, y: e.clientY }};
      const w = screenToWorld(e.clientX, e.clientY);
      clickedPoint = findPointAt(w.x, w.y);
      isPanning = true;
      panStartX = e.clientX - camX;
      panStartY = e.clientY - camY;
      canvas.classList.add("dragging");
    }});

    window.addEventListener("mousemove", (e) => {{
      if (isPanning) {{
        camX = e.clientX - panStartX;
        camY = e.clientY - panStartY;
        scheduleRender();
      }}
    }});

    window.addEventListener("mouseup", (e) => {{
      const movedDist = Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y);
      if (clickedPoint && movedDist < 6) {{
        openInspector(clickedPoint, false);
      }}
      clickedPoint = null;
      isPanning = false;
      canvas.classList.remove("dragging");
    }});

    function getTouchDistance(t1, t2) {{
      return Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY);
    }}

    function getTouchCenter(t1, t2) {{
      return {{
        x: (t1.clientX + t2.clientX) * 0.5,
        y: (t1.clientY + t2.clientY) * 0.5,
      }};
    }}

    canvas.addEventListener("touchstart", (e) => {{
      e.preventDefault();
      stopAnimation();

      if (e.touches.length >= 2) {{
        pinchActive = true;
        isPanning = false;
        clickedPoint = null;
        const t1 = e.touches[0];
        const t2 = e.touches[1];
        const center = getTouchCenter(t1, t2);
        pinchStartDist = Math.max(10, getTouchDistance(t1, t2));
        pinchStartZoom = zoom;
        pinchStartWorldCenter = screenToWorld(center.x, center.y);
        touchMovedDist = 20;
      }} else if (e.touches.length === 1) {{
        const t = e.touches[0];
        pinchActive = false;
        isPanning = true;
        touchMovedDist = 0;
        touchStartSingle = {{ x: t.clientX, y: t.clientY }};
        panStartX = t.clientX - camX;
        panStartY = t.clientY - camY;
        const w = screenToWorld(t.clientX, t.clientY);
        clickedPoint = findPointAt(w.x, w.y);
      }}
    }}, {{ passive: false }});

    canvas.addEventListener("touchmove", (e) => {{
      e.preventDefault();

      if (e.touches.length >= 2) {{
        const t1 = e.touches[0];
        const t2 = e.touches[1];
        const center = getTouchCenter(t1, t2);
        const dist = Math.max(10, getTouchDistance(t1, t2));

        if (!pinchActive) {{
          pinchActive = true;
          isPanning = false;
          pinchStartDist = dist;
          pinchStartZoom = zoom;
          pinchStartWorldCenter = screenToWorld(center.x, center.y);
        }}

        const nextZoom = Math.max(0.2, Math.min(4.0, pinchStartZoom * (dist / pinchStartDist)));
        zoom = nextZoom;
        camX = center.x - pinchStartWorldCenter.x * zoom;
        camY = center.y - pinchStartWorldCenter.y * zoom;
        touchMovedDist += 10;
        scheduleRender();
      }} else if (e.touches.length === 1 && isPanning && !pinchActive) {{
        const t = e.touches[0];
        if (touchStartSingle) {{
          touchMovedDist = Math.max(
            touchMovedDist,
            Math.hypot(t.clientX - touchStartSingle.x, t.clientY - touchStartSingle.y)
          );
        }}
        camX = t.clientX - panStartX;
        camY = t.clientY - panStartY;
        scheduleRender();
      }}
    }}, {{ passive: false }});

    canvas.addEventListener("touchend", (e) => {{
      e.preventDefault();
      if (e.touches.length === 0) {{
        if (!pinchActive && clickedPoint && touchMovedDist < 12) {{
          openInspector(clickedPoint, false);
        }}
        pinchActive = false;
        isPanning = false;
        clickedPoint = null;
        touchStartSingle = null;
      }} else if (e.touches.length === 1) {{
        pinchActive = false;
        const t = e.touches[0];
        isPanning = true;
        panStartX = t.clientX - camX;
        panStartY = t.clientY - camY;
        touchStartSingle = {{ x: t.clientX, y: t.clientY }};
      }}
    }}, {{ passive: false }});

    canvas.addEventListener("wheel", (e) => {{
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.12 : 0.89;
      zoomAroundScreenPoint(factor, e.clientX, e.clientY);
    }}, {{ passive: false }});

    document.getElementById("zoom-in").onclick = () => {{ zoomAroundScreenPoint(1.2, width * 0.5, height * 0.5); }};
    document.getElementById("zoom-out").onclick = () => {{ zoomAroundScreenPoint(0.8, width * 0.5, height * 0.5); }};
    document.getElementById("zoom-reset").onclick = () => {{ resetView(); scheduleRender(); }};
    document.getElementById("close-inspector").onclick = () => {{
      inspector.classList.remove("open");
      selectedPoint = null;
      scheduleRender();
    }};

    window.addEventListener("resize", () => {{
      applyCanvasSize();
      scheduleRender();
    }});

    render();
  </script>
</body>
</html>
"""
    output_html.write_text(html_content, encoding="utf-8")


def generate_android_project(data: dict, base_dir: Path, android_dir: Path) -> None:
    t0 = time.perf_counter()
    log_step(f"[Android] Generiere natives Android-Projekt in {android_dir}...")

    app_src = android_dir / "app" / "src" / "main"
    kotlin_pkg = app_src / "java" / "com" / "emotionsgrid" / "app"
    assets_dir = app_src / "assets"
    kotlin_pkg.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    (android_dir / "gradle.properties").write_text(
        "android.useAndroidX=true\n"
        "android.nonTransitiveRClass=true\n"
        "org.gradle.jvmargs=-Xmx2048m\n",
        encoding="utf-8",
    )

    (android_dir / "settings.gradle.kts").write_text(
        """pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "EmotionsGrid"
include(":app")
""",
        encoding="utf-8",
    )

    (android_dir / "build.gradle.kts").write_text(
        """plugins {
    id("com.android.application") version "8.7.2" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.0.21" apply false
}
""",
        encoding="utf-8",
    )

    (android_dir / "app" / "build.gradle.kts").write_text(
        """plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "com.emotionsgrid.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.emotionsgrid.app"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }

    buildFeatures {
        compose = true
    }

    packaging {
        jniLibs {
            keepDebugSymbols += "**/*.so"
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.10.01")
    implementation(composeBom)
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.foundation:foundation")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")
}
""",
        encoding="utf-8",
    )

    (app_src / "AndroidManifest.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:allowBackup="true"
        android:label="Emotions-Grid"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
        encoding="utf-8",
    )

    copied_images = 0
    for p in data.get("points", []):
        rel_asset = p.get("assetPath")
        if not rel_asset:
            continue
        src_img = (base_dir / rel_asset).resolve()
        if src_img.exists() and src_img.is_file():
            dst_img = (assets_dir / rel_asset).resolve()
            dst_img.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_img, dst_img)
            copied_images += 1

    (assets_dir / "moods_grid.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    log_step(
        f"[Android] Fertig in {time.perf_counter() - t0:.2f}s "
        f"(Bilder kopiert: {copied_images}, Daten: {assets_dir / 'moods_grid.json'})."
    )


def main(
    json_path: str = "moods_3.json",
    out_html: str = "emotion_grid.html",
    out_index_html: str | None = "index.html",
    android_out_dir: str = "android_app",
    open_browser: bool = True,
) -> None:
    t0 = time.perf_counter()
    base_dir = Path(".").resolve()
    p_json = Path(json_path)
    if not p_json.exists():
        raise FileNotFoundError(f"{json_path} wurde nicht gefunden.")

    log_step(f"[Start] Lade {p_json}...")
    moods = json.loads(p_json.read_text(encoding="utf-8"))
    data = build_coordinate_data(moods, base_dir)

    out_file = Path(out_html)
    log_step(f"[HTML] Schreibe {out_file}...")
    generate_html(data, out_file)

    if out_index_html:
        idx_file = Path(out_index_html)
        log_step(f"[HTML] Schreibe {idx_file} für GitHub Pages...")
        generate_html(data, idx_file)

    android_dir = Path(android_out_dir)
    generate_android_project(data, base_dir, android_dir)

    log_step(f"[Fertig] HTML: {out_file.resolve()} | Android: {android_dir.resolve()} ({time.perf_counter() - t0:.2f}s)")

    if open_browser:
        webbrowser.open(out_file.resolve().as_uri())


if __name__ == "__main__":
    main()