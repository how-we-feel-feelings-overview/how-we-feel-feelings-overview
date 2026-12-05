import html
import json
import math
import re
import time
import webbrowser
from collections import defaultdict
from pathlib import Path

# NUR Wörter auf dieser Whitelist (Kleinschreibung) dürfen als Wort-Knoten
# und für gemeinsame Wort-Verbindungen verwendet werden.
WHITELIST_WORDS: set[str] = {
    "fear", "threat", "anger", "sadness", "joy", "love", "trust", "alone",
    "lonely", "isolated", "rejected", "unwanted", "cared", "safe", "secure",
    "calm", "peaceful", "anxious", "worried", "tense", "restless", "happy",
    "excited", "hopeful", "grateful", "guilty", "ashamed", "jealous", "envious",
    "disgusted", "contempt", "surprised", "confused", "curious", "interested",
    "focused", "energized", "tired", "exhausted", "overwhelmed", "helpless",
    "powerless", "confident", "proud", "respected", "accepted", "valued",
    "hurt", "pain", "loss", "grief", "frustrated", "annoyed", "irritated",
}

MIN_SHARED_EMOTIONS = 2
MAX_CLUSTERS = 8

WORD_RE = re.compile(r"[a-zA-ZäöüÄÖÜß]{2,}")


def log_step(msg: str) -> None:
    print(msg, flush=True)


def normalize_token(raw: str) -> str:
    word = raw.lower()
    if len(word) > 4 and word.endswith("ies"):
        word = word[:-3] + "y"
    elif len(word) > 5 and word.endswith("ing"):
        stem = word[:-3]
        if len(stem) >= 3:
            word = stem
    elif len(word) > 4 and word.endswith("ed"):
        stem = word[:-2]
        if len(stem) >= 3:
            word = stem
    elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    return word


def extract_whitelisted_tokens(text: str) -> set[str]:
    wl = {w.lower() for w in WHITELIST_WORDS}
    matched: set[str] = set()
    for raw in WORD_RE.findall(text):
        low = raw.lower()
        norm = normalize_token(low)
        if low in wl:
            matched.add(low)
        elif norm in wl:
            matched.add(norm)
    return matched


def assign_clusters(
    emotions: list[dict],
    wl_tokens_by_id: dict[str, set[str]],
    directed_pairs: set[tuple[str, str]],
    max_clusters: int = MAX_CLUSTERS,
) -> dict[str, int]:
    n = len(emotions)
    if n == 0:
        return {}

    ids = [e["id"] for e in emotions]
    adj: dict[str, set[str]] = {eid: set() for eid in ids}

    for src, tgt in directed_pairs:
        if src in adj and tgt in adj:
            adj[src].add(tgt)
            adj[tgt].add(src)

    for i in range(n):
        a_id = ids[i]
        a_tok = wl_tokens_by_id[a_id]
        for j in range(i + 1, n):
            b_id = ids[j]
            b_tok = wl_tokens_by_id[b_id]
            if len(a_tok & b_tok) >= 1:
                adj[a_id].add(b_id)
                adj[b_id].add(a_id)

    visited: set[str] = set()
    components: list[list[str]] = []

    for start_id in ids:
        if start_id in visited:
            continue
        comp: list[str] = []
        stack = [start_id]
        visited.add(start_id)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for nxt in sorted(adj[cur]):
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        components.append(comp)

    components.sort(key=len, reverse=True)
    clusters: dict[str, int] = {}
    cluster_sizes = [0] * max_clusters

    for comp in components:
        for eid in comp:
            target_c = min(range(max_clusters), key=lambda c: cluster_sizes[c])
            clusters[eid] = target_c
            cluster_sizes[target_c] += 1

    return clusters


def separate_all_nodes(nodes: list[dict], connected_set: set[tuple[str, str]], min_gap: float = 38.0) -> None:
    n_count = len(nodes)
    for i in range(n_count):
        a = nodes[i]
        for j in range(i + 1, n_count):
            b = nodes[j]
            is_linked = (a["id"], b["id"]) in connected_set
            dx = b["x"] - a["x"]
            dy = b["y"] - a["y"]
            dist = math.hypot(dx, dy) or 0.001
            req_dist = (
                a["r"]
                + b["r"]
                + (min_gap if is_linked else min_gap * 2.2)
                + max(a["extraBottom"], b["extraBottom"]) * 0.5
            )
            if dist < req_dist:
                push = (req_dist - dist) * 0.55
                nx = dx / dist
                ny = dy / dist
                a["x"] -= nx * push
                a["y"] -= ny * push
                b["x"] += nx * push
                b["y"] += ny * push


def point_to_segment_info(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> tuple[float, float, float]:
    abx = bx - ax
    aby = by - ay
    len_sq = abx * abx + aby * aby
    if len_sq < 1e-6:
        return math.hypot(px - ax, py - ay), 0.5, 1.0
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / len_sq))
    proj_x = ax + t * abx
    proj_y = ay + t * aby
    dist = math.hypot(px - proj_x, py - proj_y)
    cross = abx * (py - ay) - aby * (px - ax)
    side = 1.0 if cross >= 0 else -1.0
    return dist, t, side


def clear_nodes_from_arrows(
    nodes: list[dict],
    directed_links: list[tuple[dict, dict]],
    connected_set: set[tuple[str, str]],
) -> None:
    clearance_pad = 16.0
    for _ in range(2):
        for a, b in directed_links:
            abx = b["x"] - a["x"]
            aby = b["y"] - a["y"]
            seg_len = math.hypot(abx, aby)
            if seg_len < 1.0:
                continue
            perp_x = -aby / seg_len
            perp_y = abx / seg_len

            for m in nodes:
                if m["id"] in (a["id"], b["id"]):
                    continue
                dist, t, side = point_to_segment_info(m["x"], m["y"], a["x"], a["y"], b["x"], b["y"])
                if 0.08 < t < 0.92:
                    min_clear = m["r"] + clearance_pad
                    if dist < min_clear:
                        shift = (min_clear - dist) * 0.65 * side
                        m["x"] += perp_x * shift
                        m["y"] += perp_y * shift
        separate_all_nodes(nodes, connected_set, min_gap=34.0)


def compute_arrow_curves(nodes: list[dict], links: list[dict]) -> None:
    """Setzt bei Pfeilen, die einen anderen Knoten kreuzen, einen Kontrollpunkt (cx, cy)."""
    node_by_id = {n["id"]: n for n in nodes}
    for l in links:
        if not l.get("directed"):
            continue
        a = node_by_id.get(l["source"])
        b = node_by_id.get(l["target"])
        if not a or not b:
            continue

        abx = b["x"] - a["x"]
        aby = b["y"] - a["y"]
        seg_len = math.hypot(abx, aby)
        if seg_len < 1.0:
            continue
        perp_x = -aby / seg_len
        perp_y = abx / seg_len

        for m in nodes:
            if m["id"] in (a["id"], b["id"]):
                continue
            dist, t, side = point_to_segment_info(m["x"], m["y"], a["x"], a["y"], b["x"], b["y"])
            min_clear = m["r"] + 12.0
            if 0.1 < t < 0.9 and dist < min_clear:
                bend = (min_clear - dist + 20.0) * side
                mid_x = (a["x"] + b["x"]) * 0.5 + perp_x * bend
                mid_y = (a["y"] + b["y"]) * 0.5 + perp_y * bend
                l["cx"] = round(mid_x, 1)
                l["cy"] = round(mid_y, 1)
                break


def segments_intersect(p1: dict, p2: dict, p3: dict, p4: dict) -> bool:
    def ccw(a: dict, b: dict, c: dict) -> bool:
        return (c["y"] - a["y"]) * (b["x"] - a["x"]) > (b["y"] - a["y"]) * (c["x"] - a["x"])

    if p1["id"] in (p3["id"], p4["id"]) or p2["id"] in (p3["id"], p4["id"]):
        return False
    return (ccw(p1, p3, p4) != ccw(p2, p3, p4)) and (ccw(p1, p2, p3) != ccw(p1, p2, p4))


def count_arrow_crossings(directed_links: list[tuple[dict, dict]]) -> int:
    crossings = 0
    m = len(directed_links)
    for i in range(m):
        a1, b1 = directed_links[i]
        for j in range(i + 1, m):
            a2, b2 = directed_links[j]
            if segments_intersect(a1, b1, a2, b2):
                crossings += 1
    return crossings


def reduce_arrow_crossings(
    nodes: list[dict],
    directed_links: list[tuple[dict, dict]],
    connected_set: set[tuple[str, str]],
) -> None:
    passes = 6
    m = len(directed_links)
    for _ in range(passes):
        improved = False
        for i in range(m):
            a1, b1 = directed_links[i]
            for j in range(i + 1, m):
                a2, b2 = directed_links[j]
                if not segments_intersect(a1, b1, a2, b2):
                    continue

                before_crossings = count_arrow_crossings(directed_links)
                candidates = [a1, b1, a2, b2]

                for a_idx in range(len(candidates)):
                    for b_idx in range(a_idx + 1, len(candidates)):
                        na = candidates[a_idx]
                        nb = candidates[b_idx]
                        ox_a, oy_a = na["x"], na["y"]
                        ox_b, oy_b = nb["x"], nb["y"]

                        na["x"], na["y"] = ox_b, oy_b
                        nb["x"], nb["y"] = ox_a, oy_a
                        separate_all_nodes(nodes, connected_set, min_gap=34.0)

                        after_crossings = count_arrow_crossings(directed_links)
                        if after_crossings < before_crossings:
                            improved = True
                            break
                        na["x"], na["y"] = ox_a, oy_a
                        nb["x"], nb["y"] = ox_b, oy_b
                    if improved:
                        break
        if not improved:
            break


def prerender_layout(nodes: list[dict], links: list[dict]) -> None:
    t0 = time.perf_counter()
    log_step(f"[Layout] Starte Vorberechnung für {len(nodes)} Knoten und {len(links)} Kanten...")

    total_nodes = max(1, len(nodes))
    cols = math.ceil(math.sqrt(total_nodes * 1.4))
    cell_spacing = 165.0
    rows_count = math.ceil(total_nodes / cols)

    for i, n in enumerate(nodes):
        col = i % cols
        row = i // cols
        jitter_x = ((i * 37) % 29) - 14
        jitter_y = ((i * 53) % 29) - 14
        n["x"] = float((col - cols / 2.0) * cell_spacing + jitter_x)
        n["y"] = float((row - rows_count / 2.0) * cell_spacing + jitter_y)
        n["vx"] = 0.0
        n["vy"] = 0.0

    node_by_id = {n["id"]: n for n in nodes}
    resolved_links = [
        (l, node_by_id[l["source"]], node_by_id[l["target"]])
        for l in links
        if l["source"] in node_by_id and l["target"] in node_by_id
    ]
    directed_links = [(a, b) for l, a, b in resolved_links if l.get("directed")]

    connected_set: set[tuple[str, str]] = set()
    for _, a, b in resolved_links:
        connected_set.add((a["id"], b["id"]))
        connected_set.add((b["id"], a["id"]))

    steps = 220
    damping = 0.78
    report_every = max(1, steps // 10)

    for s in range(steps):
        for i in range(len(nodes)):
            a = nodes[i]
            for j in range(i + 1, len(nodes)):
                b = nodes[j]
                is_linked = (a["id"], b["id"]) in connected_set
                dx = b["x"] - a["x"]
                dy = b["y"] - a["y"]
                dist = max(1.0, math.hypot(dx, dy))
                desired_min = a["r"] + b["r"] + (65.0 if is_linked else 145.0)

                if dist < desired_min * 1.4:
                    strength = 0.04 if is_linked else 0.11
                    force = (desired_min * 1.35 - dist) * strength
                    fx = (dx / dist) * force
                    fy = (dy / dist) * force
                    a["vx"] -= fx
                    a["vy"] -= fy
                    b["vx"] += fx
                    b["vy"] += fy

        for l, a, b in resolved_links:
            dx = b["x"] - a["x"]
            dy = b["y"] - a["y"]
            dist = max(1.0, math.hypot(dx, dy))
            target_dist = max(a["r"] + b["r"] + 55.0, float(l["distance"]))
            diff = dist - target_dist
            pull = diff * 0.022 * float(l["pull"])
            fx = (dx / dist) * pull
            fy = (dy / dist) * pull
            a["vx"] += fx
            a["vy"] += fy
            b["vx"] -= fx
            b["vy"] -= fy

        for n in nodes:
            n["vx"] *= damping
            n["vy"] *= damping
            n["x"] += n["vx"]
            n["y"] += n["vy"]

        if s % 2 == 0:
            separate_all_nodes(nodes, connected_set, min_gap=32.0)

        if (s + 1) % report_every == 0 or s == steps - 1:
            pct = int(((s + 1) / steps) * 100)
            log_step(f"[Layout] Kraft & Abstand: {pct}% ({s + 1}/{steps})")

    before_crossings = count_arrow_crossings(directed_links)
    log_step(f"[Layout] Kreuzungs-Reduktion startet ({before_crossings} Pfeilkreuzungen)...")
    reduce_arrow_crossings(nodes, directed_links, connected_set)
    after_crossings = count_arrow_crossings(directed_links)
    log_step(f"[Layout] Kreuzungs-Reduktion fertig ({before_crossings} -> {after_crossings} Kreuzungen).")

    log_step("[Layout] Räume Knoten aus Pfeilkorridoren...")
    clear_nodes_from_arrows(nodes, directed_links, connected_set)

    for _ in range(60):
        separate_all_nodes(nodes, connected_set, min_gap=38.0)

    compute_arrow_curves(nodes, links)

    for n in nodes:
        n["x"] = round(n["x"], 1)
        n["y"] = round(n["y"], 1)
        n.pop("vx", None)
        n.pop("vy", None)

    log_step(f"[Layout] Fertig in {time.perf_counter() - t0:.2f}s.")


def build_graph_data(moods: list[dict], base_dir: Path) -> dict:
    log_step(f"[Daten] Verarbeite {len(moods)} Einträge...")
    emotions: list[dict] = []

    for idx, item in enumerate(moods):
        emo_id = str(item.get("id") or f"emo_{idx}")
        title = (item.get("title") or emo_id).strip()
        description = (item.get("description") or "").strip()
        img_rel = item.get("image")

        img_src = (base_dir / img_rel).as_posix() if img_rel else None

        emotions.append({
            "id": emo_id,
            "title": title,
            "description": description,
            "image": img_src,
        })

    wl_tokens_by_id: dict[str, set[str]] = {}
    for emo in emotions:
        own_wl = extract_whitelisted_tokens(emo["title"])
        desc_wl = extract_whitelisted_tokens(emo["description"])
        wl_tokens_by_id[emo["id"]] = desc_wl - own_wl

    directed_pairs: set[tuple[str, str]] = set()
    for emo in emotions:
        desc_lower = emo["description"].lower()
        for other in emotions:
            if other["id"] == emo["id"]:
                continue
            other_title_lower = other["title"].lower()
            if other_title_lower and re.search(rf"\b{re.escape(other_title_lower)}\b", desc_lower):
                directed_pairs.add((emo["id"], other["id"]))

    log_step(f"[Daten] {len(emotions)} Emotionen, {len(directed_pairs)} gerichtete Pfeile erkannt.")
    cluster_by_emo = assign_clusters(emotions, wl_tokens_by_id, directed_pairs, MAX_CLUSTERS)

    cluster_palette = [
        "#58a6ff", "#34d399", "#f472b6", "#fbbf24",
        "#a78bfa", "#2dd4bf", "#fb7185", "#a3e635"
    ]

    nodes: list[dict] = []
    links: list[dict] = []

    for emo in emotions:
        eid = emo["id"]
        c = cluster_by_emo.get(eid, 0)
        nodes.append({
            "id": f"emo:{eid}",
            "rawId": eid,
            "label": emo["title"],
            "title": emo["title"],
            "description": emo["description"],
            "image": emo["image"],
            "kind": "emotion",
            "cluster": c,
            "color": cluster_palette[c % len(cluster_palette)],
            "r": 30,
            "extraBottom": 24,
            "weight": 1,
        })

    for src_id, tgt_id in sorted(directed_pairs):
        links.append({
            "source": f"emo:{src_id}",
            "target": f"emo:{tgt_id}",
            "kind": "emotion-ref",
            "directed": True,
            "pull": 1.3,
            "distance": 140,
        })

    word_to_emotions: dict[str, list[str]] = defaultdict(list)
    for emo in emotions:
        for w in sorted(wl_tokens_by_id[emo["id"]]):
            word_to_emotions[w].append(emo["id"])

    shared_words_count = 0
    for word, emo_ids in sorted(word_to_emotions.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(emo_ids) < MIN_SHARED_EMOTIONS:
            continue

        shared_words_count += 1
        word_node_id = f"word:{word}"
        freq = len(emo_ids)
        cluster_counts: dict[int, int] = defaultdict(int)
        for eid in emo_ids:
            cluster_counts[cluster_by_emo.get(eid, 0)] += 1
        main_cluster = max(cluster_counts.items(), key=lambda kv: kv[1])[0]

        nodes.append({
            "id": word_node_id,
            "rawId": word,
            "label": word,
            "title": word,
            "description": f"Whitelist-Wort in {freq} Emotionsbeschreibungen.",
            "image": None,
            "kind": "word",
            "cluster": main_cluster,
            "color": cluster_palette[main_cluster % len(cluster_palette)],
            "r": min(22, 13 + freq * 1.8),
            "extraBottom": 8,
            "weight": freq,
        })

        for eid in emo_ids:
            links.append({
                "source": f"emo:{eid}",
                "target": word_node_id,
                "kind": "shared-word",
                "directed": False,
                "pull": 1.1,
                "distance": 130,
            })

    log_step(f"[Daten] {shared_words_count} Whitelist-Wortknoten angelegt ({len(nodes)} Knoten gesamt).")
    prerender_layout(nodes, links)

    return {
        "nodes": nodes,
        "links": links,
    }


def generate_html(graph_data: dict, output_html: Path) -> None:
    json_payload = json.dumps(graph_data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    safe_title = html.escape("Emotions-Graph (Prerendered)")

    html_content = f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
    :root {{
      --bg: #0f131a;
      --panel: #171d28;
      --panel-border: #2a3446;
      --text: #eef2f7;
      --muted: #9aa7bd;
      --accent: #58a6ff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      overflow: hidden;
      user-select: none;
    }}
    #canvas {{
      display: block;
      width: 100vw;
      height: 100vh;
      cursor: grab;
    }}
    #canvas.dragging {{ cursor: grabbing; }}

    .hud-top {{
      position: fixed;
      top: 14px;
      left: 14px;
      display: flex;
      gap: 10px;
      align-items: center;
      background: rgba(23, 29, 40, 0.92);
      backdrop-filter: blur(8px);
      border: 1px solid var(--panel-border);
      border-radius: 10px;
      padding: 8px 12px;
      z-index: 10;
      font-size: 13px;
    }}
    .hud-top button {{
      background: #232c3d;
      color: var(--text);
      border: 1px solid var(--panel-border);
      border-radius: 6px;
      padding: 5px 10px;
      cursor: pointer;
      font-size: 13px;
    }}
    .hud-top button:hover {{ background: #2e3a50; }}
    .stats {{ color: var(--muted); }}

    #inspector {{
      position: fixed;
      top: 14px;
      right: 14px;
      width: 340px;
      max-height: calc(100vh - 28px);
      overflow-y: auto;
      background: rgba(23, 29, 40, 0.95);
      backdrop-filter: blur(10px);
      border: 1px solid var(--panel-border);
      border-radius: 12px;
      padding: 16px;
      z-index: 10;
      display: none;
    }}
    #inspector.open {{ display: block; }}
    #inspector .close-btn {{
      float: right;
      background: transparent;
      color: var(--muted);
      border: none;
      font-size: 18px;
      cursor: pointer;
    }}
    #inspector .close-btn:hover {{ color: var(--text); }}
    #inspector img {{
      width: 96px;
      height: 96px;
      object-fit: contain;
      background: #0c0f14;
      border-radius: 10px;
      padding: 6px;
      border: 1px solid var(--panel-border);
      display: block;
      margin-bottom: 12px;
    }}
    #inspector h2 {{ margin: 0 0 8px 0; font-size: 20px; }}
    #inspector .badge {{
      display: inline-block;
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 999px;
      background: #233044;
      color: var(--accent);
      margin-bottom: 10px;
    }}
    #inspector .desc {{
      line-height: 1.5;
      color: var(--text);
      margin: 0 0 14px 0;
      font-size: 14px;
    }}
    #inspector .rel-list {{
      font-size: 12px;
      color: var(--muted);
      border-top: 1px solid var(--panel-border);
      padding-top: 10px;
    }}
    #inspector .rel-list div {{ margin-bottom: 6px; }}
  </style>
</head>
<body>
  <div class="hud-top">
    <strong>Emotions-Graph</strong>
    <button id="zoom-in" title="Hineinzoomen">+</button>
    <button id="zoom-out" title="Herauszoomen">−</button>
    <button id="zoom-reset" title="Ansicht einpassen">Reset</button>
    <span class="stats" id="stats"></span>
  </div>

  <aside id="inspector">
    <button class="close-btn" id="close-inspector" title="Schließen">×</button>
    <div id="inspector-content"></div>
  </aside>

  <canvas id="canvas"></canvas>

  <script>
    const GRAPH_DATA = {json_payload};

    const canvas = document.getElementById("canvas");
    const ctx = canvas.getContext("2d");
    const inspector = document.getElementById("inspector");
    const inspectorContent = document.getElementById("inspector-content");
    const statsEl = document.getElementById("stats");

    let width = Math.max(1, window.innerWidth);
    let height = Math.max(1, window.innerHeight);
    canvas.width = width;
    canvas.height = height;

    let camX = width / 2;
    let camY = height / 2;
    let zoom = 0.7;

    let isPanning = false;
    let panStartX = 0;
    let panStartY = 0;
    let clickedNode = null;
    let selectedNode = null;
    let pointerDownPos = {{ x: 0, y: 0 }};

    const nodes = (GRAPH_DATA.nodes || []).map((n) => {{
      const img = new Image();
      if (n.image) {{
        img.src = n.image;
        img.onload = () => scheduleRender();
      }}
      return {{ ...n, img }};
    }});

    const nodeById = Object.fromEntries(nodes.map(n => [n.id, n]));
    const links = (GRAPH_DATA.links || [])
      .filter(l => nodeById[l.source] && nodeById[l.target])
      .map(l => ({{
        ...l,
        sourceNode: nodeById[l.source],
        targetNode: nodeById[l.target]
      }}));

    const emoCount = nodes.filter(n => n.kind === "emotion").length;
    const wordCount = nodes.filter(n => n.kind === "word").length;
    const arrowCount = links.filter(l => l.directed).length;
    statsEl.textContent = `${{emoCount}} Emotionen · ${{wordCount}} Whitelist-Wörter · ${{arrowCount}} Pfeile`;

    let renderQueued = false;
    function scheduleRender() {{
      if (renderQueued) return;
      renderQueued = true;
      requestAnimationFrame(() => {{
        renderQueued = false;
        render();
      }});
    }}

    function centerCamera() {{
      if (nodes.length === 0) return;
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (const n of nodes) {{
        minX = Math.min(minX, n.x - n.r - 40);
        minY = Math.min(minY, n.y - n.r - 40);
        maxX = Math.max(maxX, n.x + n.r + 40);
        maxY = Math.max(maxY, n.y + n.r + n.extraBottom + 30);
      }}
      const graphW = Math.max(200, maxX - minX);
      const graphH = Math.max(200, maxY - minY);
      zoom = Math.max(0.18, Math.min(1.1, Math.min((width - 120) / graphW, (height - 120) / graphH)));
      const cx = (minX + maxX) / 2;
      const cy = (minY + maxY) / 2;
      camX = width / 2 - cx * zoom;
      camY = height / 2 - cy * zoom;
    }}

    centerCamera();

    function screenToWorld(sx, sy) {{
      return {{
        x: (sx - camX) / zoom,
        y: (sy - camY) / zoom
      }};
    }}

    function findNodeAt(wx, wy) {{
      for (let i = nodes.length - 1; i >= 0; i--) {{
        const n = nodes[i];
        const dx = wx - n.x;
        const dy = wy - n.y;
        const hitR = n.r + 6;
        if (dx * dx + dy * dy <= hitR * hitR) {{
          return n;
        }}
      }}
      return null;
    }}

    function openInspector(node) {{
      selectedNode = node;
      const outgoing = links
        .filter(l => l.directed && l.sourceNode.id === node.id)
        .map(l => l.targetNode.title);
      const incoming = links
        .filter(l => l.directed && l.targetNode.id === node.id)
        .map(l => l.sourceNode.title);
      const connectedWords = links
        .filter(l => !l.directed && (l.sourceNode.id === node.id || l.targetNode.id === node.id))
        .map(l => (l.sourceNode.kind === "word" ? l.sourceNode.label : l.targetNode.label));

      const imgHtml = node.image
        ? `<img src="${{node.image}}" alt="${{escapeHtml(node.title)}}" onerror="this.style.display='none'" />`
        : "";

      inspectorContent.innerHTML = `
        <span class="badge">${{node.kind === "emotion" ? "Emotion" : "Whitelist-Wort"}}</span>
        <h2>${{escapeHtml(node.title)}}</h2>
        ${{imgHtml}}
        <p class="desc">${{escapeHtml(node.description || "Keine Beschreibung vorhanden.")}}</p>
        <div class="rel-list">
          ${{outgoing.length ? `<div><strong>Erwähnt:</strong> ${{outgoing.map(escapeHtml).join(", ")}}</div>` : ""}}
          ${{incoming.length ? `<div><strong>Erwähnt von:</strong> ${{incoming.map(escapeHtml).join(", ")}}</div>` : ""}}
          ${{connectedWords.length ? `<div><strong>Geteilte Whitelist-Wörter:</strong> ${{connectedWords.map(escapeHtml).join(", ")}}</div>` : ""}}
        </div>
      `;
      inspector.classList.add("open");
      scheduleRender();
    }}

    function escapeHtml(str) {{
      return String(str)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
    }}

    function drawArrow(link, highlight = false) {{
      const a = link.sourceNode;
      const b = link.targetNode;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 1) return;

      const angle = Math.atan2(dy, dx);
      const startX = a.x + Math.cos(angle) * (a.r + 3);
      const startY = a.y + Math.sin(angle) * (a.r + 3);
      const endX = b.x - Math.cos(angle) * (b.r + 4);
      const endY = b.y - Math.sin(angle) * (b.r + 4);

      const hasCurve = typeof link.cx === "number" && typeof link.cy === "number";

      ctx.beginPath();
      ctx.moveTo(startX, startY);
      if (hasCurve) {{
        ctx.quadraticCurveTo(link.cx, link.cy, endX, endY);
      }} else {{
        ctx.lineTo(endX, endY);
      }}
      ctx.strokeStyle = highlight ? "#facc15" : "#f97316";
      ctx.lineWidth = highlight ? 3 : 2;
      ctx.stroke();

      // Tangente am Ende der Kurve (bei t = 1 ist sie P_end - P_ctrl)
      const tipAngle = hasCurve ? Math.atan2(endY - link.cy, endX - link.cx) : angle;
      const headLen = 10;
      ctx.beginPath();
      ctx.moveTo(endX, endY);
      ctx.lineTo(endX - headLen * Math.cos(tipAngle - Math.PI / 6), endY - headLen * Math.sin(tipAngle - Math.PI / 6));
      ctx.lineTo(endX - headLen * Math.cos(tipAngle + Math.PI / 6), endY - headLen * Math.sin(tipAngle + Math.PI / 6));
      ctx.closePath();
      ctx.fillStyle = highlight ? "#facc15" : "#f97316";
      ctx.fill();
    }}

    function render() {{
      ctx.clearRect(0, 0, width, height);
      ctx.save();
      ctx.translate(camX, camY);
      ctx.scale(zoom, zoom);

      for (const l of links) {{
        const a = l.sourceNode;
        const b = l.targetNode;
        const isHighlighted = selectedNode && (a.id === selectedNode.id || b.id === selectedNode.id);
        if (l.directed) {{
          drawArrow(l, isHighlighted);
        }} else {{
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = isHighlighted ? "rgba(250, 204, 21, 0.7)" : "rgba(148, 163, 184, 0.22)";
          ctx.lineWidth = isHighlighted ? 2.2 : 1.1;
          ctx.stroke();
        }}
      }}

      for (const n of nodes) {{
        const isSelected = selectedNode && selectedNode.id === n.id;

        if (n.kind === "emotion") {{
          ctx.save();
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
          ctx.closePath();
          ctx.fillStyle = "#1c2433";
          ctx.fill();
          ctx.clip();

          if (n.img && n.img.complete && n.img.naturalWidth > 0) {{
            ctx.drawImage(n.img, n.x - n.r, n.y - n.r, n.r * 2, n.r * 2);
          }}
          ctx.restore();

          ctx.beginPath();
          ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
          ctx.strokeStyle = isSelected ? "#facc15" : n.color;
          ctx.lineWidth = isSelected ? 3.5 : 2.2;
          ctx.stroke();

          ctx.font = "600 12px system-ui, sans-serif";
          ctx.textAlign = "center";
          ctx.fillStyle = "#eef2f7";
          ctx.fillText(n.label, n.x, n.y + n.r + 15);
        }} else {{
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
          ctx.fillStyle = isSelected ? "#334155" : "#1e293b";
          ctx.fill();
          ctx.strokeStyle = isSelected ? "#facc15" : "#38bdf8";
          ctx.lineWidth = 1.5;
          ctx.stroke();

          const fontSize = Math.min(16, 10.5 + n.weight * 0.9);
          ctx.font = `500 ${{fontSize}}px system-ui, sans-serif`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = "#bae6fd";
          ctx.fillText(n.label, n.x, n.y);
        }}
      }}

      ctx.restore();
    }}

    canvas.addEventListener("mousedown", (e) => {{
      pointerDownPos = {{ x: e.clientX, y: e.clientY }};
      const wPos = screenToWorld(e.clientX, e.clientY);
      clickedNode = findNodeAt(wPos.x, wPos.y);
      if (!clickedNode) {{
        isPanning = true;
        panStartX = e.clientX - camX;
        panStartY = e.clientY - camY;
        canvas.classList.add("dragging");
      }}
    }});

    window.addEventListener("mousemove", (e) => {{
      if (isPanning) {{
        camX = e.clientX - panStartX;
        camY = e.clientY - panStartY;
        scheduleRender();
      }}
    }});

    window.addEventListener("mouseup", (e) => {{
      const movedDist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
      if (clickedNode && movedDist < 6 && clickedNode.kind === "emotion") {{
        openInspector(clickedNode);
      }}
      clickedNode = null;
      isPanning = false;
      canvas.classList.remove("dragging");
    }});

    canvas.addEventListener("wheel", (e) => {{
      e.preventDefault();
      const zoomFactor = e.deltaY < 0 ? 1.12 : 0.89;
      const before = screenToWorld(e.clientX, e.clientY);
      zoom = Math.max(0.15, Math.min(4.0, zoom * zoomFactor));
      camX = e.clientX - before.x * zoom;
      camY = e.clientY - before.y * zoom;
      scheduleRender();
    }}, {{ passive: false }});

    document.getElementById("zoom-in").onclick = () => {{ zoom = Math.min(4.0, zoom * 1.2); scheduleRender(); }};
    document.getElementById("zoom-out").onclick = () => {{ zoom = Math.max(0.15, zoom * 0.8); scheduleRender(); }};
    document.getElementById("zoom-reset").onclick = () => {{
      centerCamera();
      scheduleRender();
    }};
    document.getElementById("close-inspector").onclick = () => {{
      inspector.classList.remove("open");
      selectedNode = null;
      scheduleRender();
    }};

    window.addEventListener("resize", () => {{
      width = Math.max(1, window.innerWidth);
      height = Math.max(1, window.innerHeight);
      canvas.width = width;
      canvas.height = height;
      scheduleRender();
    }});

    render();
  </script>
</body>
</html>
"""
    output_html.write_text(html_content, encoding="utf-8")


def main(json_path: str = "moods.json", out_html: str = "emotion_graph.html", open_browser: bool = True) -> None:
    t_start = time.perf_counter()
    base_dir = Path(".").resolve()
    p_json = Path(json_path)
    if not p_json.exists():
        raise FileNotFoundError(f"{json_path} wurde nicht gefunden.")

    log_step(f"[Start] Lade {p_json}...")
    moods = json.loads(p_json.read_text(encoding="utf-8"))
    graph_data = build_graph_data(moods, base_dir)
    out_file = Path(out_html)
    log_step(f"[HTML] Schreibe {out_file}...")
    generate_html(graph_data, out_file)
    log_step(f"[Fertig] Webseite erstellt: {out_file.resolve()} ({time.perf_counter() - t_start:.2f}s)")

    if open_browser:
        webbrowser.open(out_file.resolve().as_uri())


if __name__ == "__main__":
    main()