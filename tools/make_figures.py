"""Draw the report/presentation figures with matplotlib, using the SAME geometry as the app's SVG renderer.

Usage:  python tools/make_figures.py        → Report/figures/*.png
"""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon  # noqa: E402
from matplotlib.path import Path  # noqa: E402
from matplotlib.patches import PathPatch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "SourceCode"))

from automata.analysis import reachable_states  # noqa: E402
from automata.convert import mealy_to_moore  # noqa: E402
from automata.examples import get_example  # noqa: E402
from automata.minimize import minimize  # noqa: E402
from automata.render import _wrap, geometry  # noqa: E402

OUT = os.path.join(ROOT, "Report", "figures")
os.makedirs(OUT, exist_ok=True)

PAL = {"node": "#eef3ff", "stroke": "#2f5bea", "edge": "#475569", "text": "#14203a", "start": "#0d9488", "dead": "#9aa5b8"}
plt.rcParams["font.family"] = ["Times New Roman", "DejaVu Serif"]


def draw_machine(m, path, title=None, scale=1.0):
    g = geometry(m)
    r = g["radius"]
    dead = set(m.states) - reachable_states(m)
    pts = []
    for (x, y) in g["nodes"].values():
        pts += [(x - r - 46, y - r), (x + r, y + r)]
    for e in g["edges"]:
        for k in ("p0", "p1", "c", "c0", "c1", "label_pos"):
            if k in e:
                pts.append(e[k])
    x0, x1 = min(p[0] for p in pts) - 14, max(p[0] for p in pts) + 14
    y0, y1 = min(p[1] for p in pts) - 18, max(p[1] for p in pts) + 18
    fig, ax = plt.subplots(figsize=((x1 - x0) / 100 * scale, (y1 - y0) / 100 * scale), dpi=220)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.set_aspect("equal")
    ax.axis("off")
    for e in g["edges"]:
        if e["kind"] == "loop":
            verts = [e["p0"], e["c0"], e["c1"], e["p1"]]
            codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
            tail = e["c1"]
        else:
            verts = [e["p0"], e["c"], e["p1"]]
            codes = [Path.MOVETO, Path.CURVE3, Path.CURVE3]
            tail = e["c"]
        ax.add_patch(PathPatch(Path(verts, codes), fill=False, ec=PAL["edge"], lw=1.1))
        p1 = e["p1"]
        dx, dy = p1[0] - tail[0], p1[1] - tail[1]
        n = math.hypot(dx, dy) or 1
        ux, uy = dx / n, dy / n
        a = 9
        tip = p1
        left = (tip[0] - a * ux + a * 0.45 * -uy, tip[1] - a * uy + a * 0.45 * ux)
        right = (tip[0] - a * ux - a * 0.45 * -uy, tip[1] - a * uy - a * 0.45 * ux)
        ax.add_patch(Polygon([tip, left, right], closed=True, fc=PAL["edge"], ec=PAL["edge"], lw=0.5))
        lines = _wrap(e["labels"])
        lx, ly = e["label_pos"]
        for i, ln in enumerate(lines):
            ax.text(lx, ly + (i - (len(lines) - 1) / 2) * 14, ln, ha="center", va="center", fontsize=8.2, color=PAL["text"],
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))
    if m.start in g["nodes"]:
        sx, sy = g["nodes"][m.start]
        ax.add_patch(FancyArrowPatch((sx - r - 40, sy), (sx - r - 2, sy), arrowstyle="-|>", mutation_scale=9, color=PAL["start"], lw=1.4))
    for s in m.states:
        x, y = g["nodes"][s]
        d = s in dead
        ax.add_patch(Circle((x, y), r, fc="#f1f3f5" if d else PAL["node"], ec=PAL["dead"] if d else (PAL["start"] if s == m.start else PAL["stroke"]),
                            lw=1.6, ls="--" if d else "-"))
        if m.is_moore:
            ax.plot([x - r + 6, x + r - 6], [y + 2, y + 2], color=PAL["stroke"], lw=0.7)
            ax.text(x, y - 8, s if len(s) <= 9 else s[:8] + "…", ha="center", va="center", fontsize=8.5, fontweight="bold", color=PAL["text"])
            ax.text(x, y + 14, m.moore_out.get(s, "?"), ha="center", va="center", fontsize=8, color=PAL["text"])
        else:
            ax.text(x, y, s if len(s) <= 9 else s[:8] + "…", ha="center", va="center", fontsize=8.8, fontweight="bold", color=PAL["text"])
    if title:
        ax.set_title(title, fontsize=9, color=PAL["text"], pad=2)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, text, fc="#eef3ff", ec="#2f5bea", fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=PAL["text"], fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, p, q, text=None, both=False):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="<|-|>" if both else "-|>", mutation_scale=10, color="#475569", lw=1.2))
    if text:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.07, text, ha="center", fontsize=7, color="#475569")


def architecture(path):
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 6.4); ax.axis("off")
    ax.text(5, 6.15, "Browser (static front end, JavaScript + Cytoscape.js)", ha="center", fontsize=9, fontweight="bold", color="#14203a")
    ui = ["Diagram\neditor", "Simulator &\ndebugger", "Convert /\nMinimise", "Equivalence\n& compare", "Analysis /\nLogic", "FA toolkit\nQuiz · Lab"]
    for i, t in enumerate(ui):
        box(ax, 0.2 + i * 1.62, 4.95, 1.45, 0.85, t, fs=7.6)
    ax.add_patch(FancyBboxPatch((0.1, 4.8), 9.8, 1.35, boxstyle="round,pad=0.02,rounding_size=0.1", fc="none", ec="#94a3b8", lw=1, ls="--"))
    box(ax, 3.2, 3.55, 3.6, 0.7, "State store · undo/redo · localStorage", fc="#e6fffa", ec="#0d9488", fs=8)
    arrow(ax, (5, 4.95), (5, 4.25), "")
    arrow(ax, (5, 3.55), (5, 2.95), "JSON over HTTPS (stateless)")
    ax.text(5, 2.72, "Flask API  ·  api/index.py  (Vercel serverless function)", ha="center", fontsize=9, fontweight="bold", color="#14203a")
    ax.add_patch(FancyBboxPatch((0.1, 0.1), 9.8, 2.5, boxstyle="round,pad=0.02,rounding_size=0.1", fc="none", ec="#94a3b8", lw=1, ls="--"))
    mods = ["models\nvalidate", "simulate", "convert\nminimize", "equivalence\nanalysis", "logic\n(Q-M)", "fa · render\nquiz · report"]
    for i, t in enumerate(mods):
        box(ax, 0.2 + i * 1.62, 0.35, 1.45, 0.9, t, fc="#fff7e6", ec="#d97706", fs=7.6)
    box(ax, 1.2, 1.55, 7.6, 0.55, "REST routes /api/*  ·  input validation  ·  size limits  ·  error handling", fc="#fdf2f8", ec="#be185d", fs=7.8)
    ax.text(5, 2.38, "automata/  —  pure-Python engine (standard library only)", ha="center", fontsize=8.2, color="#14203a", style="italic")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)


def conversion_flow(path):
    fig, ax = plt.subplots(figsize=(7.2, 2.4), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.3); ax.axis("off")
    box(ax, 0.1, 1.9, 2.0, 0.9, "Mealy machine\nλ : Q×Σ → Δ", fs=8)
    box(ax, 0.1, 0.2, 2.0, 0.9, "Moore machine\nλ : Q → Δ", fc="#e6fffa", ec="#0d9488", fs=8)
    box(ax, 3.7, 1.9, 2.9, 0.9, "split each state q into\n(q, o) per incoming output o", fs=7.6)
    box(ax, 3.7, 0.2, 2.9, 0.9, "move λ(q) onto every\ntransition entering q", fc="#e6fffa", ec="#0d9488", fs=7.6)
    box(ax, 7.8, 1.0, 2.0, 1.0, "Equivalence\nchecker\n(product BFS)", fc="#fff7e6", ec="#d97706", fs=8, bold=True)
    arrow(ax, (2.1, 2.35), (3.7, 2.35)); arrow(ax, (2.1, 0.65), (3.7, 0.65))
    arrow(ax, (6.6, 2.35), (7.8, 1.75)); arrow(ax, (6.6, 0.65), (7.8, 1.25))
    ax.text(2.9, 2.55, "Mealy→Moore", fontsize=7, ha="center", color="#475569")
    ax.text(2.9, 0.85, "Moore→Mealy", fontsize=7, ha="center", color="#475569")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)


def timing_figure(path):
    from automata.simulate import simulate
    m = get_example("mealy-seq101")
    mo = mealy_to_moore(m)
    word = "1010101"
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 3.6), dpi=220, sharex=False)
    for ax, mach, ttl in ((axes[0], m, "Mealy (n = 7 outputs)"), (axes[1], mo, "Moore (n + 1 = 8 outputs)")):
        r = simulate(mach, word)
        n = len(word)
        ax.set_xlim(0, n + 1); ax.set_ylim(-0.6, 3.6); ax.axis("off")
        ax.set_title(ttl, fontsize=8.5, loc="left", color="#14203a")
        path_states = r.state_path
        outs = {s.index: s.output for s in r.steps}
        for t in range(n + 1):
            if t > 0:
                ax.text(t + 0.5, 2.7, word[t - 1], ha="center", va="center", fontsize=8, bbox=dict(boxstyle="round", fc="#f1f3f5", ec="#94a3b8"))
            ax.text(t + 0.5, 1.7, path_states[t].split("[")[0] if mach.is_mealy else path_states[t], ha="center", va="center", fontsize=6.6,
                    bbox=dict(boxstyle="round", fc="#eef3ff", ec="#2f5bea"))
            if t in outs:
                hi = outs[t] == "1"
                ax.plot([t, t + 1], [0.9 if hi else 0.1] * 2, color="#0d9488", lw=1.6)
                if t - 1 in outs:
                    ax.plot([t, t], [0.9 if outs[t - 1] == "1" else 0.1, 0.9 if hi else 0.1], color="#0d9488", lw=1.6)
                ax.text(t + 0.5, (0.9 if hi else 0.1) - 0.32, outs[t], ha="center", va="center", fontsize=7, color="#14203a")
        for i, lab in enumerate(["output", "state", "input"]):
            ax.text(-0.05, [0.5, 1.7, 2.7][i], lab, ha="right", va="center", fontsize=7, color="#475569")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)


def diamond(ax, cx, cy, w, h, text, fs=7.4):
    ax.add_patch(Polygon([(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)], closed=True, fc="#fff7e6", ec="#d97706", lw=1.3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color=PAL["text"])


def flow_box(ax, cx, cy, w, h, text, fc="#eef3ff", ec="#2f5bea", fs=7.6, rounded=True):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.09" if rounded else "square,pad=0.02", fc=fc, ec=ec, lw=1.3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color=PAL["text"])


def save(fig, path):
    fig.savefig(path, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)


def block_diagrams(path):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6), dpi=220)
    for ax, kind in zip(axes, ("Mealy", "Moore")):
        ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
        ax.set_title(f"{kind} machine", fontsize=9, color=PAL["text"], fontweight="bold")
        flow_box(ax, 3.1, 3.6, 3.4, 1.7, "Next-state\nlogic  δ", fs=8)
        flow_box(ax, 7.6, 3.6, 2.6, 1.7, "State\nregister\n(clock)", fc="#e6fffa", ec="#0d9488", fs=8)
        arrow(ax, (4.8, 3.6), (6.3, 3.6)); arrow(ax, (8.9, 3.6), (9.7, 3.6)); ax.plot([9.7, 9.7, 0.6, 0.6], [3.6, 5.3, 5.3, 3.6], color="#475569", lw=1.2)
        arrow(ax, (0.6, 3.6), (1.4, 3.6)) if False else None
        ax.annotate("", xy=(1.4, 3.6), xytext=(0.6, 3.6), arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.2))
        ax.text(0.2, 2.9, "input\nx", fontsize=8, ha="center")
        ax.annotate("", xy=(2.2, 2.75), xytext=(0.5, 2.75), arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.2)) if False else None
        if kind == "Mealy":
            flow_box(ax, 5.2, 0.9, 3.4, 1.2, "Output logic\nλ(q, x)", fc="#fff7e6", ec="#d97706", fs=8)
            ax.plot([8.9, 8.9], [3.0, 0.9], color="#475569", lw=1.2); arrow(ax, (8.9, 0.9), (6.9, 0.9))
            ax.plot([0.6, 0.6], [3.6, 0.9], color="#475569", lw=1.0, ls="--"); arrow(ax, (0.6, 0.9), (3.5, 0.9))
        else:
            flow_box(ax, 7.6, 0.9, 2.6, 1.2, "Output logic\nλ(q)", fc="#fff7e6", ec="#d97706", fs=8)
            arrow(ax, (7.6, 2.75), (7.6, 1.5))
        ax.text(9.7, 0.2, "output y", fontsize=8, ha="right") if kind == "Moore" else ax.text(3.0, 0.2, "output y", fontsize=8, ha="center")
        ax.text(5.0, 5.55, "state q", fontsize=7.5, ha="center", color="#475569")
    fig.tight_layout()
    save(fig, path)


def workflow(path):
    fig, ax = plt.subplots(figsize=(7.2, 2.5), dpi=220)
    ax.set_xlim(0, 10.4); ax.set_ylim(0.5, 3.6); ax.axis("off")
    steps = [("Load example\nor draw machine", "#eef3ff", "#2f5bea"), ("Validate\n(live pill)", "#eef3ff", "#2f5bea"), ("Simulate &\ndebug", "#e6fffa", "#0d9488"),
             ("Convert /\nMinimise", "#e6fffa", "#0d9488"), ("Check\nequivalence", "#fff7e6", "#d97706"), ("Export / test\nreport", "#fdf2f8", "#be185d")]
    for i, (t, fc, ec) in enumerate(steps):
        cx = 0.95 + i * 1.7
        flow_box(ax, cx, 2.5, 1.45, 1.0, t, fc, ec, fs=7.4)
        if i:
            arrow(ax, (cx - 1.7 + 0.74, 2.5), (cx - 0.74, 2.5))
    ax.text(5.2, 3.45, "Typical user workflow", ha="center", fontsize=8.5, fontweight="bold", color=PAL["text"])
    for cx, t in ((0.95, "editor"), (2.65, "error codes"), (4.35, "trace · timing"), (6.05, "verified"), (7.75, "proof / cex"), (9.45, "JSON · JFLAP")):
        ax.text(cx, 1.55, t, ha="center", fontsize=6.6, color="#475569", style="italic")
    ax.text(5.2, 0.8, "edit and repeat — every change is undoable and re-validated", ha="center", fontsize=7, color="#475569", style="italic")
    save(fig, path)


def sequence(path):
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 5.2); ax.axis("off")
    cols = [("Browser UI", 1.2), ("Flask API", 4.2), ("Engine", 7.2)]
    for t, x in cols:
        flow_box(ax, x, 4.75, 1.9, 0.6, t, fs=8, fc="#eef3ff")
        ax.plot([x, x], [4.4, 0.2], color="#94a3b8", lw=1, ls="--")
    msgs = [(1.2, 4.2, 3.9, "POST /api/simulate {machine, input}"), (4.2, 4.2, 3.35, ""), (4.2, 7.2, 3.35, "validate · tokenise · simulate"),
            (7.2, 4.2, 2.7, "trace (steps, outputs)"), (4.2, 1.2, 2.1, "JSON {steps, outputs, error}"), (1.2, 1.2, 1.2, "")]
    arrow(ax, (1.2, 3.9), (4.2, 3.9)); ax.text(2.7, 4.0, "POST /api/simulate {machine, input}", ha="center", fontsize=6.8)
    arrow(ax, (4.2, 3.2), (7.2, 3.2)); ax.text(5.7, 3.3, "limits check · parse · simulate()", ha="center", fontsize=6.8)
    arrow(ax, (7.2, 2.5), (4.2, 2.5)); ax.text(5.7, 2.6, "SimulationResult (steps, outputs)", ha="center", fontsize=6.8)
    arrow(ax, (4.2, 1.8), (1.2, 1.8)); ax.text(2.7, 1.9, "200 JSON  ·  400 {error} on bad input", ha="center", fontsize=6.8)
    flow_box(ax, 1.2, 1.0, 1.9, 0.7, "highlight state,\ntrace table, timing", fs=7, fc="#e6fffa", ec="#0d9488")
    ax.text(8.8, 1.0, "stateless:\nno session, no DB", fontsize=7, color="#475569", ha="center", style="italic")
    save(fig, path)


def sim_flow(path):
    fig, ax = plt.subplots(figsize=(3.4, 4.4), dpi=220)
    ax.set_xlim(0, 6); ax.set_ylim(0, 9.4); ax.axis("off")
    flow_box(ax, 2.6, 8.9, 3.0, 0.7, "q ← q₀  (Moore: emit λ(q))", fs=7)
    arrow(ax, (2.6, 8.55), (2.6, 8.05))
    diamond(ax, 2.6, 7.5, 3.6, 1.1, "next symbol a?", 7)
    ax.text(4.55, 7.55, "none", fontsize=6.5, color="#475569"); arrow(ax, (4.4, 7.5), (5.2, 7.5)); flow_box(ax, 5.2, 6.7, 1.5, 0.7, "return\ntrace", fs=7, fc="#e6fffa", ec="#0d9488"); ax.plot([5.2, 5.2], [7.5, 7.05], color="#475569", lw=1.2)
    arrow(ax, (2.6, 6.95), (2.6, 6.4)); ax.text(2.75, 6.65, "yes", fontsize=6.5, color="#475569")
    diamond(ax, 2.6, 5.85, 3.6, 1.1, "a ∈ Σ ?", 7)
    ax.text(4.5, 5.9, "no", fontsize=6.5, color="#475569"); arrow(ax, (4.4, 5.85), (5.0, 5.85)); flow_box(ax, 5.3, 5.2, 1.3, 0.7, "error:\nunknown\nsymbol", fs=6.3, fc="#fdecec", ec="#b91c1c")
    ax.plot([5.3, 5.3], [5.85, 5.55], color="#475569", lw=1.2)
    arrow(ax, (2.6, 5.3), (2.6, 4.75)); ax.text(2.75, 5.0, "yes", fontsize=6.5, color="#475569")
    diamond(ax, 2.6, 4.2, 3.6, 1.1, "δ(q, a) defined?", 7)
    ax.text(4.5, 4.25, "no", fontsize=6.5, color="#475569"); arrow(ax, (4.4, 4.2), (5.0, 4.2)); flow_box(ax, 5.25, 3.35, 1.4, 0.95, "strict: error\ntrap: q ← ⊥", fs=6.3, fc="#fff7e6", ec="#d97706")
    ax.plot([5.25, 5.25], [4.2, 3.82], color="#475569", lw=1.2)
    arrow(ax, (2.6, 3.65), (2.6, 3.1)); ax.text(2.75, 3.35, "yes", fontsize=6.5, color="#475569")
    flow_box(ax, 2.6, 2.6, 3.4, 0.9, "emit λ(q, a)  or  λ(δ(q, a))\nq ← δ(q, a)", fs=6.8)
    ax.plot([2.6, 2.6], [2.15, 1.6], color="#475569", lw=1.2); ax.plot([2.6, 0.35, 0.35, 2.6], [1.6, 1.6, 7.5, 7.5], color="#475569", lw=1.2); arrow(ax, (0.6, 7.5), (0.8, 7.5))
    ax.text(0.2, 4.6, "loop", fontsize=6.5, rotation=90, color="#475569")
    save(fig, path)


def equiv_flow(path):
    fig, ax = plt.subplots(figsize=(3.4, 4.4), dpi=220)
    ax.set_xlim(0, 6); ax.set_ylim(0, 9.4); ax.axis("off")
    flow_box(ax, 2.6, 8.9, 3.6, 0.7, "queue ← [(a₀, b₀)];  seen ← {…}", fs=7)
    arrow(ax, (2.6, 8.55), (2.6, 8.05))
    diamond(ax, 2.6, 7.5, 3.6, 1.1, "queue empty?", 7)
    ax.text(4.5, 7.55, "yes", fontsize=6.5, color="#475569"); arrow(ax, (4.4, 7.5), (5.0, 7.5)); flow_box(ax, 5.2, 6.65, 1.5, 0.95, "EQUIVALENT\n(seen is a\nbisimulation)", fs=6.2, fc="#e6fffa", ec="#0d9488"); ax.plot([5.2, 5.2], [7.5, 7.12], color="#475569", lw=1.2)
    arrow(ax, (2.6, 6.95), (2.6, 6.4)); ax.text(2.75, 6.65, "no", fontsize=6.5, color="#475569")
    flow_box(ax, 2.6, 5.9, 3.6, 0.9, "pop (p, q); for each symbol x:\n(p′, o₁) ← step(A, p, x)\n(q′, o₂) ← step(B, q, x)", fs=6.6)
    arrow(ax, (2.6, 5.45), (2.6, 4.9))
    diamond(ax, 2.6, 4.35, 3.8, 1.1, "one undefined\nor o₁ ≠ o₂ ?", 6.8)
    ax.text(4.6, 4.4, "yes", fontsize=6.5, color="#475569"); arrow(ax, (4.5, 4.35), (5.0, 4.35)); flow_box(ax, 5.3, 3.5, 1.35, 1.0, "NOT equivalent:\nshortest word\n+ both traces", fs=5.9, fc="#fdecec", ec="#b91c1c"); ax.plot([5.3, 5.3], [4.35, 4.0], color="#475569", lw=1.2)
    arrow(ax, (2.6, 3.8), (2.6, 3.25)); ax.text(2.75, 3.5, "no", fontsize=6.5, color="#475569")
    flow_box(ax, 2.6, 2.75, 3.4, 0.9, "push (p′, q′) if unseen\n(remember parent for the word)", fs=6.6)
    ax.plot([2.6, 2.6], [2.3, 1.7], color="#475569", lw=1.2); ax.plot([2.6, 0.35, 0.35, 0.8], [1.7, 1.7, 7.5, 7.5], color="#475569", lw=1.2); arrow(ax, (0.55, 7.5), (0.8, 7.5))
    save(fig, path)


def ln(ax, pts, head=True, color="#475569", lw=1.2, ls="-"):
    xs, ys = zip(*pts)
    if head:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls)
        ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=9, color=color, lw=lw, shrinkA=0, shrinkB=0))
    else:
        ax.plot(xs, ys, color=color, lw=lw, ls=ls)


def block_diagrams(path):  # noqa: F811
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), dpi=220)
    for ax, kind in zip(axes, ("Mealy", "Moore")):
        ax.set_xlim(-0.2, 10.6); ax.set_ylim(-0.9, 6.0); ax.axis("off")
        ax.set_title(f"({'a' if kind == 'Mealy' else 'b'}) {kind} machine", fontsize=9, color=PAL["text"], fontweight="bold")
        flow_box(ax, 3.2, 3.6, 2.8, 1.5, "Next-state\nlogic  δ", fs=8)
        flow_box(ax, 7.4, 3.6, 2.2, 1.5, "State\nregister", fc="#e6fffa", ec="#0d9488", fs=8)
        ln(ax, [(0.0, 3.2), (1.8, 3.2)]); ax.text(0.45, 3.45, "x", fontsize=8.5)
        ln(ax, [(4.6, 3.6), (6.3, 3.6)]); ax.text(5.1, 3.82, "q⁺", fontsize=8)
        ln(ax, [(8.5, 3.6), (9.4, 3.6), (9.4, 5.3), (2.6, 5.3), (2.6, 4.35)]); ax.text(6.0, 5.5, "q (current state)", fontsize=7.5, ha="center", color="#475569")
        if kind == "Mealy":
            flow_box(ax, 4.6, 0.7, 3.0, 1.2, "Output logic\nλ(q, x)", fc="#fff7e6", ec="#d97706", fs=8)
            ln(ax, [(0.9, 3.2), (0.9, 0.45), (3.1, 0.45)], head=True)
            ln(ax, [(9.4, 3.6), (9.4, 0.95), (6.1, 0.95)])
            ln(ax, [(4.6, 0.1), (4.6, -0.7)]); ax.text(4.9, -0.65, "y", fontsize=8.5)
        else:
            flow_box(ax, 7.4, 0.7, 2.6, 1.2, "Output logic\nλ(q)", fc="#fff7e6", ec="#d97706", fs=8)
            ln(ax, [(7.4, 2.85), (7.4, 1.3)])
            ln(ax, [(8.7, 0.7), (10.4, 0.7)]); ax.text(10.0, 0.95, "y", fontsize=8.5)
    fig.tight_layout()
    save(fig, path)


def _flow_common(ax, ymax):
    ax.set_xlim(0, 6.2); ax.set_ylim(0.9, ymax); ax.axis("off")


def sim_flow(path):  # noqa: F811
    fig, ax = plt.subplots(figsize=(3.4, 4.6), dpi=220)
    _flow_common(ax, 9.6)
    X = 2.4
    flow_box(ax, X, 9.1, 3.2, 0.7, "q ← q₀  (Moore: emit λ(q))", fs=6.8)
    ln(ax, [(X, 8.75), (X, 8.25)])
    ys = [7.7, 6.0, 4.3]
    texts = ["more input\nsymbols?", "a ∈ Σ ?", "δ(q, a)\ndefined?"]
    side = [("return\ntrace", "#e6fffa", "#0d9488"), ("error:\nunknown\nsymbol", "#fdecec", "#b91c1c"), ("strict: error\ntrap: q ← ⊥", "#fff7e6", "#d97706")]
    flags = [("no", "yes"), ("no", "yes"), ("no", "yes")]
    for y, t, (st, sc, se), (a, b) in zip(ys, texts, [(side[i], 0, 0) for i in range(3)] and zip(side, [0, 0, 0], [0, 0, 0]), flags):
        pass
    for i, y in enumerate(ys):
        diamond(ax, X, y, 3.0, 1.2, texts[i], 6.8)
        label, fc, ec = side[i]
        ln(ax, [(X + 1.5, y), (4.35, y)])
        ax.text(X + 1.62, y + 0.15, "no" if i else "no", fontsize=6.3, color="#475569")
        flow_box(ax, 5.2, y, 1.6, 0.95, label, fc, ec, fs=6.0)
        nxt = ys[i + 1] + 0.6 if i < 2 else 3.0
        ln(ax, [(X, y - 0.6), (X, nxt if i < 2 else 3.2)])
        ax.text(X + 0.12, y - 0.95, "yes", fontsize=6.3, color="#475569")
    flow_box(ax, X, 2.55, 3.4, 0.95, "emit λ(q, a)  or  λ(δ(q, a))\nq ← δ(q, a)", fs=6.5)
    ln(ax, [(X, 2.07), (X, 1.2), (0.3, 1.2), (0.3, 7.7), (0.9, 7.7)])
    ax.text(0.5, 1.4, "next symbol", fontsize=6.0, color="#475569")
    save(fig, path)


def equiv_flow(path):  # noqa: F811
    fig, ax = plt.subplots(figsize=(3.4, 4.6), dpi=220)
    _flow_common(ax, 9.6)
    X = 2.4
    flow_box(ax, X, 9.1, 3.4, 0.7, "queue ← [(a₀, b₀)];  seen ← {(a₀, b₀)}", fs=6.2)
    ln(ax, [(X, 8.75), (X, 8.25)])
    diamond(ax, X, 7.7, 3.0, 1.2, "queue empty?", 6.8)
    ln(ax, [(X + 1.5, 7.7), (4.35, 7.7)]); ax.text(X + 1.62, 7.85, "yes", fontsize=6.3, color="#475569")
    flow_box(ax, 5.2, 7.7, 1.6, 1.05, "EQUIVALENT\n(seen is a\nbisimulation)", "#e6fffa", "#0d9488", fs=5.8)
    ln(ax, [(X, 7.1), (X, 6.5)]); ax.text(X + 0.12, 6.75, "no", fontsize=6.3, color="#475569")
    flow_box(ax, X, 5.85, 3.4, 1.15, "pop (p, q); for each symbol x:\n(p′, o₁) ← step(A, p, x)\n(q′, o₂) ← step(B, q, x)", fs=6.2)
    ln(ax, [(X, 5.27), (X, 4.85)])
    diamond(ax, X, 4.25, 3.0, 1.2, "one undefined\nor o₁ ≠ o₂ ?", 6.4)
    ln(ax, [(X + 1.5, 4.25), (4.35, 4.25)]); ax.text(X + 1.62, 4.4, "yes", fontsize=6.3, color="#475569")
    flow_box(ax, 5.2, 4.25, 1.6, 1.05, "NOT equivalent:\nshortest word\n+ both traces", "#fdecec", "#b91c1c", fs=5.6)
    ln(ax, [(X, 3.65), (X, 3.2)]); ax.text(X + 0.12, 3.4, "no", fontsize=6.3, color="#475569")
    flow_box(ax, X, 2.7, 3.4, 0.95, "push (p′, q′) if unseen\n(store parent → word)", fs=6.3)
    ln(ax, [(X, 2.22), (X, 1.3), (0.3, 1.3), (0.3, 7.7), (0.9, 7.7)])
    ax.text(0.5, 1.5, "next pair", fontsize=6.0, color="#475569")
    save(fig, path)


def main():
    seq = get_example("mealy-seq101")
    draw_machine(seq, os.path.join(OUT, "fig_mealy_detector.png"))
    draw_machine(mealy_to_moore(seq), os.path.join(OUT, "fig_moore_from_mealy.png"))
    draw_machine(get_example("moore-traffic-light"), os.path.join(OUT, "fig_moore_traffic.png"))
    draw_machine(get_example("mealy-vending"), os.path.join(OUT, "fig_mealy_vending.png"))
    red = get_example("mealy-redundant")
    draw_machine(red, os.path.join(OUT, "fig_min_before.png"))
    draw_machine(minimize(red)["machine"], os.path.join(OUT, "fig_min_after.png"))
    architecture(os.path.join(OUT, "fig_architecture.png"))
    conversion_flow(os.path.join(OUT, "fig_conversion_flow.png"))
    timing_figure(os.path.join(OUT, "fig_timing.png"))
    block_diagrams(os.path.join(OUT, "fig_block_diagrams.png"))
    workflow(os.path.join(OUT, "fig_workflow.png"))
    sequence(os.path.join(OUT, "fig_sequence.png"))
    sim_flow(os.path.join(OUT, "fig_sim_flow.png"))
    equiv_flow(os.path.join(OUT, "fig_equiv_flow.png"))
    for f in sorted(os.listdir(OUT)):
        print(f, os.path.getsize(os.path.join(OUT, f)))


if __name__ == "__main__":
    main()
