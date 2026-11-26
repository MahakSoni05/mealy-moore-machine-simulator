"""Diagram geometry, SVG rendering and Graphviz-DOT export (pure Python).

The same geometry (:func:`geometry`) feeds

* the browser (``/api/layout`` → node positions for the interactive editor),
* the SVG export / machine report,
* the PNG figures of the IEEE report (via matplotlib, see ``tools/``).

Layout: a *layered* left-to-right drawing.  Level = BFS distance from the start
state; unreachable states are put in extra trailing columns so they are visible.
Edges between the same pair of states are merged into one labelled arc.
"""
from __future__ import annotations

import math
from collections import deque
from typing import Dict, List, Optional, Set, Tuple
from xml.sax.saxutils import escape

from .analysis import reachable_states
from .models import Machine

DX, DY, MARGIN = 150.0, 105.0, 70.0


def _node_radius(m: Machine) -> float:
    return 34.0 if m.is_moore else 27.0


def layout(m: Machine) -> Dict[str, Tuple[float, float]]:
    """Layered layout: ``{state: (x, y)}`` in diagram units."""
    level: Dict[str, int] = {}
    order: List[str] = []
    if m.start in m.states:
        level[m.start] = 0
        order.append(m.start)
        q = deque([m.start])
        declared = set(m.states)
        while q:
            s = q.popleft()
            for a in m.input_alphabet:
                p = m.delta.get((s, a))
                if p in declared and p not in level:
                    level[p] = level[s] + 1
                    order.append(p)
                    q.append(p)
    extra = [s for s in m.states if s not in level]
    top = max(level.values()) if level else -1
    for i, s in enumerate(extra):          # unreachable: trailing columns, 4 per column
        level[s] = top + 1 + i // 4
        order.append(s)
    cols: Dict[int, List[str]] = {}
    for s in order:
        cols.setdefault(level[s], []).append(s)
    tallest = max((len(v) for v in cols.values()), default=1)
    pos: Dict[str, Tuple[float, float]] = {}
    for lv, names in cols.items():
        total = (tallest - 1) * DY
        y0 = MARGIN + (total - (len(names) - 1) * DY) / 2
        for i, s in enumerate(names):
            pos[s] = (MARGIN + 30 + lv * DX, y0 + i * DY)
    return pos


def merged_edges(m: Machine) -> List[dict]:
    """One entry per ordered pair of states with a combined label."""
    groups: Dict[Tuple[str, str], List[str]] = {}
    for (s, a), p in m.delta.items():
        if s not in m.states or p not in m.states:
            continue
        lab = f"{a}/{m.mealy_out.get((s, a), '?')}" if m.is_mealy else a
        groups.setdefault((s, p), []).append(lab)
    return [{"from": s, "to": p, "label": ", ".join(labs), "labels": labs} for (s, p), labs in groups.items()]


def geometry(m: Machine) -> dict:
    """Node positions and edge curves (quadratic Béziers, cubic for loops)."""
    pos = layout(m)
    r = _node_radius(m)
    edges = merged_edges(m)
    pairs = {(e["from"], e["to"]) for e in edges}
    out_edges = []
    for e in edges:
        u, v = e["from"], e["to"]
        (x1, y1), (x2, y2) = pos[u], pos[v]
        if u == v:
            # put the loop above the state, or below it when another state sits right above
            up = not any(abs(pos[w][0] - x1) < 2.4 * r and -4.2 * r < pos[w][1] - y1 < -0.2 * r for w in pos if w != u)
            k = 1.0 if up else -1.0
            p0 = (x1 - 0.55 * r, y1 - k * 0.83 * r)
            p1 = (x1 + 0.55 * r, y1 - k * 0.83 * r)
            c0 = (x1 - 1.5 * r, y1 - k * 3.0 * r)
            c1 = (x1 + 1.5 * r, y1 - k * 3.0 * r)
            out_edges.append({**e, "kind": "loop", "p0": p0, "c0": c0, "c1": c1, "p1": p1,
                              "label_pos": (x1, y1 - k * (2.55 * r + 6))})
            continue
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / dist, dx / dist
        both = (v, u) in pairs
        skips = abs(x2 - x1) > DX * 1.01 or (abs(x2 - x1) < 1 and abs(y2 - y1) > DY * 1.01)
        off = 0.0
        if both:
            off = max(26.0, 0.16 * dist)
        elif skips:
            off = max(34.0, 0.22 * dist)
        cx, cy = (x1 + x2) / 2 + nx * off, (y1 + y2) / 2 + ny * off
        # tangents at both ends, start/end on the circle outline
        ux, uy = cx - x1, cy - y1
        n1 = math.hypot(ux, uy) or 1.0
        p0 = (x1 + ux / n1 * r, y1 + uy / n1 * r)
        wx, wy = cx - x2, cy - y2
        n2 = math.hypot(wx, wy) or 1.0
        p1 = (x2 + wx / n2 * (r + 4), y2 + wy / n2 * (r + 4))
        lx = 0.25 * p0[0] + 0.5 * cx + 0.25 * p1[0]
        ly = 0.25 * p0[1] + 0.5 * cy + 0.25 * p1[1]
        if off == 0:                     # straight edge: label sits just above the line
            ly -= 11
        else:                            # curved edge: label just outside the bow
            lx, ly = lx + nx * 12, ly + ny * 12
        out_edges.append({**e, "kind": "quad", "p0": p0, "c": (cx, cy), "p1": p1, "label_pos": (lx, ly)})
    _declutter_labels(out_edges, pos, r)
    width = max((x for x, _ in pos.values()), default=0) + MARGIN + 40
    height = max((y for _, y in pos.values()), default=0) + MARGIN + 30
    return {"nodes": pos, "radius": r, "edges": out_edges, "width": width, "height": height}


def _declutter_labels(edges: List[dict], pos: Dict[str, Tuple[float, float]], r: float) -> None:
    """Nudge edge labels so they do not sit on top of a state or on another label."""
    placed: List[Tuple[float, float]] = []
    for e in edges:
        lx, ly = e["label_pos"]
        if e["kind"] == "loop":
            placed.append((lx, ly))
            continue
        (x0, y0), (x1, y1) = e["p0"], e["p1"]
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1.0
        px, py = -dy / n, dx / n

        def clear(x: float, y: float) -> bool:
            if any(math.hypot(x - nx, y - ny) < r + 11 for nx, ny in pos.values()):
                return False
            return all(math.hypot(x - ox, y - oy) > 26 for ox, oy in placed)

        for step in (0, 13, -13, 26, -26, 40, -40):
            for along in (0.0, 0.12, -0.12):
                cx, cy = lx + px * step + dx * along, ly + py * step + dy * along
                if clear(cx, cy):
                    e["label_pos"] = (cx, cy)
                    break
            else:
                continue
            break
        placed.append(e["label_pos"])


THEMES = {
    "light": {"bg": "#ffffff", "node": "#eef3ff", "stroke": "#3b5bdb", "text": "#1c2433", "edge": "#475569",
              "hl": "#e8590c", "hlfill": "#ffe8cc", "dead": "#adb5bd", "deadfill": "#f1f3f5", "label": "#1c2433"},
    "dark": {"bg": "#0f172a", "node": "#1e293b", "stroke": "#60a5fa", "text": "#e2e8f0", "edge": "#94a3b8",
             "hl": "#fb923c", "hlfill": "#4a2c12", "dead": "#64748b", "deadfill": "#1e293b", "label": "#e2e8f0"},
}


def to_svg(m: Machine, theme: str = "light", highlight_state: Optional[str] = None,
           highlight_edge: Optional[Tuple[str, str]] = None, show_unreachable: bool = True,
           transparent: bool = False) -> str:
    """Render *m* as a standalone SVG document string."""
    t = THEMES.get(theme, THEMES["light"])
    g = geometry(m)
    r = g["radius"]
    dead = set(m.states) - reachable_states(m) if show_unreachable else set()
    w, h = g["width"] + 20, g["height"] + 40
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -30 {w:.0f} {h + 30:.0f}" width="{w:.0f}" height="{h + 30:.0f}" '
             f'font-family="Inter, Segoe UI, Helvetica, Arial, sans-serif" font-size="13">']
    if not transparent:
        parts.append(f'<rect x="0" y="-30" width="{w:.0f}" height="{h + 30:.0f}" fill="{t["bg"]}"/>')
    for name, col in (("a", t["edge"]), ("h", t["hl"])):
        parts.append(f'<defs><marker id="arrow-{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
                     f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker></defs>')
    # edges
    for e in g["edges"]:
        hl = highlight_edge == (e["from"], e["to"])
        col = t["hl"] if hl else t["edge"]
        mk = "arrow-h" if hl else "arrow-a"
        sw = 2.6 if hl else 1.6
        if e["kind"] == "loop":
            d = (f'M{e["p0"][0]:.1f},{e["p0"][1]:.1f} C{e["c0"][0]:.1f},{e["c0"][1]:.1f} '
                 f'{e["c1"][0]:.1f},{e["c1"][1]:.1f} {e["p1"][0]:.1f},{e["p1"][1]:.1f}')
        else:
            d = (f'M{e["p0"][0]:.1f},{e["p0"][1]:.1f} Q{e["c"][0]:.1f},{e["c"][1]:.1f} '
                 f'{e["p1"][0]:.1f},{e["p1"][1]:.1f}')
        parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" marker-end="url(#{mk})"/>')
        lx, ly = e["label_pos"]
        lines = _wrap(e["labels"])
        for i, ln in enumerate(lines):
            yy = ly + (i - (len(lines) - 1) / 2) * 14
            parts.append(f'<text x="{lx:.1f}" y="{yy:.1f}" text-anchor="middle" fill="{t["label"]}" '
                         f'stroke="{t["bg"] if not transparent else "none"}" stroke-width="3" paint-order="stroke" '
                         f'font-weight="{600 if hl else 500}">{escape(ln)}</text>')
    # start arrow
    if m.start in g["nodes"]:
        sx, sy = g["nodes"][m.start]
        parts.append(f'<path d="M{sx - r - 42:.1f},{sy:.1f} L{sx - r - 3:.1f},{sy:.1f}" stroke="{t["edge"]}" '
                     f'stroke-width="1.8" marker-end="url(#arrow-a)"/>')
    # nodes
    for s in m.states:
        x, y = g["nodes"][s]
        is_hl = s == highlight_state
        is_dead = s in dead
        fill = t["hlfill"] if is_hl else (t["deadfill"] if is_dead else t["node"])
        stroke = t["hl"] if is_hl else (t["dead"] if is_dead else t["stroke"])
        dash = ' stroke-dasharray="5 4"' if is_dead else ""
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" '
                     f'stroke-width="{3 if is_hl else 2}"{dash}/>')
        if m.is_moore:
            parts.append(f'<line x1="{x - r + 5:.1f}" y1="{y + 2:.1f}" x2="{x + r - 5:.1f}" y2="{y + 2:.1f}" stroke="{stroke}" stroke-width="1"/>')
            parts.append(f'<text x="{x:.1f}" y="{y - 6:.1f}" text-anchor="middle" fill="{t["text"]}" font-weight="600">{escape(_short(s))}</text>')
            parts.append(f'<text x="{x:.1f}" y="{y + 16:.1f}" text-anchor="middle" fill="{t["text"]}" font-size="12">{escape(_short(m.moore_out.get(s, "?")))}</text>')
        else:
            parts.append(f'<text x="{x:.1f}" y="{y + 4.5:.1f}" text-anchor="middle" fill="{t["text"]}" font-weight="600">{escape(_short(s))}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _short(s: str, n: int = 9) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"


def _wrap(labels: List[str], per_line: int = 2) -> List[str]:
    return [", ".join(labels[i:i + per_line]) for i in range(0, len(labels), per_line)] or [""]


def to_dot(m: Machine) -> str:
    """Graphviz DOT source (render with ``dot -Tpng``)."""
    esc = lambda s: s.replace('"', '\\"')
    lines = [f'digraph "{esc(m.name)}" {{', "  rankdir=LR;", '  node [shape=circle, fontname="Helvetica"];',
             '  __start [shape=point];', f'  __start -> "{esc(m.start)}";']
    for s in m.states:
        if m.is_moore:
            lines.append(f'  "{esc(s)}" [label="{esc(s)}\\n/ {esc(m.moore_out.get(s, "?"))}"];')
        else:
            lines.append(f'  "{esc(s)}";')
    for e in merged_edges(m):
        lines.append(f'  "{esc(e["from"])}" -> "{esc(e["to"])}" [label="{esc(e["label"])}"];')
    lines.append("}")
    return "\n".join(lines)
