"""Build Presentation/Mealy_Moore_Simulator_Milestone2.pptx (16:9, dark theme matching the dashboard).

Usage: python tools/build_slides.py   (run tools/build_report.py first: it creates Report/figures/shot_*.png)
"""
import json
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
FIG = os.path.join(ROOT, "Report", "figures")
EVID = json.load(open(os.path.join(ROOT, "TestCases", "test_evidence.json"), encoding="utf-8"))

BG, SURF, SURF2 = RGBColor(0x0B, 0x10, 0x20), RGBColor(0x12, 0x1A, 0x2F), RGBColor(0x18, 0x22, 0x3C)
TEXT, MUTED = RGBColor(0xE6, 0xEC, 0xFF), RGBColor(0x94, 0xA3, 0xC8)
ACC, ACC2, WARN, OK = RGBColor(0x6E, 0xA8, 0xFF), RGBColor(0x34, 0xD3, 0xB5), RGBColor(0xFB, 0xBF, 0x24), RGBColor(0x4A, 0xDE, 0x80)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = 13.333, 7.5


def bg(slide):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = BG


def text(slide, x, y, w, h, s, size=18, color=TEXT, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lines = s if isinstance(s, list) else [s]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = ln
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(size), bold, italic, FONT
        r.font.color.rgb = color
    return tb


def bullets(slide, x, y, w, h, items, size=18, gap=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        head, _, tail = it.partition("||")
        r0 = p.add_run()
        r0.text = "▸  "
        r0.font.size, r0.font.color.rgb, r0.font.name = Pt(size), ACC2, FONT
        if tail:
            r1 = p.add_run()
            r1.text = head
            r1.font.size, r1.font.bold, r1.font.color.rgb, r1.font.name = Pt(size), True, TEXT, FONT
            r2 = p.add_run()
            r2.text = tail
            r2.font.size, r2.font.color.rgb, r2.font.name = Pt(size), MUTED, FONT
        else:
            r1 = p.add_run()
            r1.text = head
            r1.font.size, r1.font.color.rgb, r1.font.name = Pt(size), TEXT, FONT
    return tb


def card(slide, x, y, w, h, fill=SURF):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.06
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.color.rgb = RGBColor(0x24, 0x31, 0x52)
    s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def header(slide, title, sub=None, n=None):
    bg(slide)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.16), Inches(H))
    bar.fill.solid(); bar.fill.fore_color.rgb = ACC; bar.line.fill.background()
    text(slide, 0.6, 0.35, 11.8, 0.8, title, 32, TEXT, True)
    if sub:
        text(slide, 0.6, 1.1, 11.8, 0.5, sub, 16, MUTED)
    text(slide, 0.6, 7.05, 9, 0.3, "CSET302 · Automata Theory and Computability · Bennett University", 10, MUTED)
    if n:
        text(slide, 12.2, 7.05, 0.8, 0.3, str(n), 10, MUTED, align=PP_ALIGN.RIGHT)


def pic(slide, path, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(path, Inches(x), Inches(y), **kw)


def framed_pic(slide, path, x, y, w, h):
    """Fit a picture inside a card of size w×h keeping aspect ratio."""
    from PIL import Image
    iw, ih = Image.open(path).size
    card(slide, x, y, w, h, SURF)
    sc = min((w - 0.2) / iw, (h - 0.2) / ih)
    pw, ph = iw * sc, ih * sc
    pic(slide, path, x + (w - pw) / 2, y + (h - ph) / 2, pw, ph)


def new(title, sub=None):
    s = prs.slides.add_slide(BLANK)
    header(s, title, sub, len(prs.slides))
    return s


# ---------------------------------------------------------------- 1 title
s = prs.slides.add_slide(BLANK)
bg(s)
lc = card(s, 0.9, 0.45, 4.1, 1.35, RGBColor(0xFF, 0xFF, 0xFF))
pic(s, f"{FIG}/bennett_logo.png", 1.05, 0.58, h=1.1)
text(s, 5.3, 0.95, 7, 0.5, "School of Computer Science and Engineering Technology (SCSET)", 15, ACC, True)
text(s, 0.9, 2.0, 11.5, 1.6, ["Mealy & Moore", "Machine Simulator"], 54, TEXT, True)
text(s, 0.9, 4.0, 11, 0.6, "Interactive simulation · conversion · minimisation · equivalence checking", 22, ACC2)
text(s, 0.9, 4.9, 11, 0.4, "CSET302 – Automata Theory and Computability   |   Milestone-II: Final Simulator Demonstration", 16, MUTED)
card(s, 0.9, 5.55, 11.5, 1.3, SURF)
text(s, 1.1, 5.62, 11, 1.2, ["Darsh Jasoria (Team Leader) · S24CSEU0844          Mahak Soni · S24CSEU2741",
                              "Dhawni Jain · S24CSEU0864                                  Dev Nirwan · S24CSEU0835",
                              "Faculty: Rashmi Kumari   ·   Batch 43"], 14, TEXT)

# ---------------------------------------------------------------- 2 problem
s = new("Problem & objectives", "Why a Mealy/Moore simulator?")
card(s, 0.6, 1.8, 6.0, 4.9)
text(s, 0.85, 1.95, 5.5, 0.4, "THE PROBLEM", 13, ACC, True)
bullets(s, 0.85, 2.4, 5.5, 4.2, [
    "Sequential controllers||  — traffic lights, vending machines, serial adders, protocol detectors — are Mealy/Moore machines.",
    "Hard to learn by hand:||  conversion, minimisation and “are these two designs identical?” need mechanical care.",
    "Edge cases are usually ignored:||  missing transitions, invalid symbols, the empty string.",
], 16)
card(s, 6.85, 1.8, 5.9, 4.9)
text(s, 7.1, 1.95, 5.4, 0.4, "OUR OBJECTIVES", 13, ACC2, True)
bullets(s, 7.1, 2.4, 5.4, 4.2, [
    "Visual editor + step-by-step simulation",
    "Mealy ⇄ Moore conversion, minimisation",
    "Equivalence checker with counterexamples",
    "Automatic validation and analysis",
    "Verifiable: independent test oracles",
    "Professional UI, deployable on Vercel",
], 16)

# ---------------------------------------------------------------- 3 theory
s = new("Theory in one slide", "M = (Q, Σ, Δ, δ, λ, q₀)  —  they differ only in λ")
for i, (t, col, lines) in enumerate([
    ("MEALY", RGBColor(0xB7, 0x9C, 0xFF), ["λ : Q × Σ → Δ", "Output on the transition", "n inputs → n outputs", "Reacts in the same cycle", "Usually fewer states"]),
    ("MOORE", RGBColor(0x3A, 0xD6, 0xF0), ["λ : Q → Δ", "Output on the state", "n inputs → n + 1 outputs", "Reacts one cycle later", "Glitch-free outputs"]),
]):
    x = 0.6 + i * 6.25
    card(s, x, 1.8, 6.0, 3.3)
    text(s, x + 0.25, 1.95, 5.5, 0.5, t, 24, col, True)
    bullets(s, x + 0.25, 2.55, 5.5, 2.5, lines, 17, 4)
card(s, 0.6, 5.3, 12.25, 1.5, SURF2)
bullets(s, 0.85, 5.4, 11.8, 1.4, [
    "Moore → Mealy:||  λ′(q, a) = λ(δ(q, a)).   Mealy → Moore:  split q into (q, o) per incoming output o.",
    "Equivalent ⇔ same output word for every input word.   Minimal ⇔ no two distinguishable-free states, none unreachable.",
], 15, 4)

# ---------------------------------------------------------------- 4 architecture
s = new("System architecture", "Pure-Python engine · stateless Flask API · static dashboard")
framed_pic(s, f"{FIG}/fig_architecture.png", 0.6, 1.7, 7.6, 5.2)
card(s, 8.45, 1.7, 4.4, 5.2)
bullets(s, 8.65, 1.85, 4.0, 5.0, [
    "Engine||  — standard library only; every result in the UI comes from here",
    "API||  — JSON, size limits, structured errors",
    "UI||  — vanilla JS + Cytoscape.js, no build step",
    "Deploy||  — Vercel: static files + Python function",
    "Stateless||  — Save = JSON file, browser storage for autosave",
], 15)

# ---------------------------------------------------------------- 4b workflow + data flow
s = new("System workflow & data flow", "From drawing a machine to a verified, exported result")
framed_pic(s, f"{FIG}/fig_workflow.png", 0.6, 1.7, 12.25, 2.6)
framed_pic(s, f"{FIG}/fig_sequence.png", 0.6, 4.5, 7.4, 2.4)
card(s, 8.2, 4.5, 4.65, 2.4)
bullets(s, 8.35, 4.6, 4.4, 2.3, ["Browser sends the machine + input as JSON", "API validates, applies limits, calls the engine", "Engine returns trace / result", "No server state — Save = JSON file"], 13, 4)

# ---------------------------------------------------------------- 4c flowcharts
s = new("Algorithm flowcharts", "Simulation (left) and equivalence checking (right)")
framed_pic(s, f"{FIG}/fig_sim_flow.png", 0.6, 1.7, 5.0, 5.2)
framed_pic(s, f"{FIG}/fig_equiv_flow.png", 5.8, 1.7, 5.0, 5.2)
card(s, 11.0, 1.7, 1.85, 5.2)
text(s, 11.1, 1.85, 1.7, 5.0, ["Missing transition:", "strict = error", "trap = ⊥", "", "Equivalence:", "BFS on state pairs", "shortest word"], 11, MUTED)

# ---------------------------------------------------------------- 5 features
s = new("Feature tour", "Everything from the project plan — and more")
feats = [("Diagram editor", "click, drag, undo/redo"), ("Step debugger", "breakpoints, timing diagram"), ("Mealy ⇄ Moore", "state splitting explained"),
         ("Minimisation", "partition rounds shown"), ("Equivalence checker", "shortest counterexample"), ("Reachability", "unreachable detection"),
         ("Validation", "error / warning / info codes"), ("Digital logic", "Quine–McCluskey equations"), ("FA toolkit", "regex → NFA → DFA → min"),
         ("Real-world FSMs", "9 working applications"), ("Quiz mode", "checked by the real engine"), ("Test lab", "T01…Tn, JFLAP, DOT, SVG, PNG")]
for i, (t, d) in enumerate(feats):
    x, y = 0.6 + (i % 4) * 3.1, 1.8 + (i // 4) * 1.65
    card(s, x, y, 2.9, 1.45)
    text(s, x + 0.15, y + 0.18, 2.6, 0.5, t, 17, ACC if i % 2 == 0 else ACC2, True)
    text(s, x + 0.15, y + 0.75, 2.6, 0.6, d, 13, MUTED)

# ---------------------------------------------------------------- 6 editor
s = new("Interactive diagram editor", "Build visually — validated as you type")
framed_pic(s, f"{FIG}/shot_editor.png", 0.6, 1.7, 8.3, 5.2)
card(s, 9.1, 1.7, 3.75, 5.2)
bullets(s, 9.3, 1.85, 3.4, 5.0, ["Tools: select, state, transition, delete", "Double-click: new state / rename", "Undo / redo (120 steps)", "Auto-layout, fit, PNG/SVG export", "Moore ⇄ Mealy type switch", "Generate sequence detectors", "Import JSON / JFLAP"], 14)

# ---------------------------------------------------------------- 7 simulation
s = new("Step-by-step simulation & timing", "Step forward/back, breakpoints, compare Mealy vs Moore")
framed_pic(s, f"{FIG}/shot_simulate.png", 0.6, 1.7, 7.4, 5.2)
framed_pic(s, f"{FIG}/fig_timing.png", 8.2, 1.7, 4.65, 3.0)
card(s, 8.2, 4.85, 4.65, 2.05)
bullets(s, 8.35, 4.95, 4.4, 1.9, ["Mealy: 7 outputs for 7 inputs", "Moore: 8 outputs (start state first)", "Missing transition: strict error or ⊥ trap"], 13, 3)

# ---------------------------------------------------------------- 8 conversion
s = new("Mealy ⇄ Moore conversion", "101 detector: 3 Mealy states → 4 Moore states")
framed_pic(s, f"{FIG}/fig_mealy_detector.png", 0.6, 1.7, 6.0, 2.6)
framed_pic(s, f"{FIG}/fig_moore_from_mealy.png", 6.85, 1.7, 6.0, 2.6)
card(s, 0.6, 4.5, 12.25, 2.35)
bullets(s, 0.85, 4.6, 11.8, 2.2, [
    "State S1 is entered with output 0 and with output 1||  → splits into S1[0] and S1[1]",
    "Moore output = initial output + Mealy output||  (1010101 → 0 0010101)",
    "Verified automatically||  by the equivalence checker for every conversion (4 state pairs explored)",
    "Initial output is a free parameter||  — the tool exposes it",
], 16)

# ---------------------------------------------------------------- 9 minimisation
s = new("Minimisation", "Partition refinement — 5 states → 3")
framed_pic(s, f"{FIG}/shot_minimize.png", 0.6, 1.7, 8.0, 5.2)
card(s, 8.8, 1.7, 4.05, 5.2)
bullets(s, 9.0, 1.85, 3.7, 5.0, ["Remove unreachable states (q4)", "Group by output row", "Split by successor blocks until stable", "Merge equivalent states (q1 ≡ q2)", "Result proven equivalent to original", "Rounds are shown step by step"], 14)

# ---------------------------------------------------------------- 10 equivalence
s = new("★ Machine equivalence checker", "Product-automaton BFS · Mealy vs Moore · shortest counterexample")
framed_pic(s, f"{FIG}/shot_equivalence.png", 0.6, 1.7, 8.0, 5.2)
card(s, 8.8, 1.7, 4.05, 5.2)
bullets(s, 9.0, 1.85, 3.7, 5.0, ["Equivalent → bisimulation proof", "Different → shortest input + both traces", "Works across Mealy/Moore", "Undefined-vs-defined counts as a difference", "Used internally to verify conversion & minimisation"], 14)

# ---------------------------------------------------------------- 11 analysis + logic
s = new("Analysis, validation & digital logic", "From diagram to flip-flop equations")
framed_pic(s, f"{FIG}/shot_logic.png", 0.6, 1.7, 7.4, 5.2)
card(s, 8.2, 1.7, 4.65, 5.2)
bullets(s, 8.4, 1.85, 4.3, 5.0, ["Reachability with shortest witness words", "Completeness map, SCCs, absorbing states", "Validation codes E_/W_/I_", "State codes (binary / Gray)", "Quine–McCluskey with don't-cares", "Equations re-verified against the state table"], 14)

# ---------------------------------------------------------------- 12 real world
s = new("Real-world FSM applications", "Nine working machines with “why Mealy / why Moore?”")
rows = [("Traffic-light controller", "Moore", "lamp depends on phase only"), ("Vending machine", "Mealy", "reaction depends on coin + stored money"),
        ("Metro turnstile", "Moore", "gate actuator = state"), ("Pattern / preamble detection", "Mealy", "pulse in the same cycle"),
        ("Serial binary adder", "Mealy", "carry is the only memory"), ("Elevator floor display", "Moore", "display = state"),
        ("Digital code lock", "Moore", "prefix matching of the code"), ("Parity / error detection", "Mealy", "running parity"), ("Modulo-3 counter", "Moore", "count = state")]
for i, (t, k, why) in enumerate(rows):
    x, y = 0.6 + (i % 3) * 4.15, 1.8 + (i // 3) * 1.65
    card(s, x, y, 3.95, 1.45)
    text(s, x + 0.15, y + 0.1, 3.0, 0.5, t, 15, TEXT, True)
    text(s, x + 3.0, y + 0.12, 0.9, 0.3, k, 11, ACC if k == "Mealy" else ACC2, True, PP_ALIGN.RIGHT)
    text(s, x + 0.15, y + 0.75, 3.7, 0.6, why, 12.5, MUTED)
text(s, 0.6, 6.7, 12, 0.35, "Each card in the app opens the machine in the simulator or editor.", 12, MUTED, italic=True)

# ---------------------------------------------------------------- 13 testing
s = new("Testing & verification", f"{EVID['passed']} automated tests · {len(EVID['cases'])} documented scenario checks · all pass")
card(s, 0.6, 1.8, 5.2, 4.9)
text(s, 0.85, 1.95, 4.8, 0.4, "VERIFICATION STRATEGY", 13, ACC, True)
bullets(s, 0.85, 2.4, 4.8, 4.3, ["Exhaustive word enumeration||  for conversion, minimisation, equivalence",
                                  "Arithmetic oracles||  adder vs integers, 2's complement vs (−x) mod 2ⁿ",
                                  "Python re||  as oracle for regex automata",
                                  "Brute-force cross-check||  of the equivalence checker",
                                  "Robustness||  bad JSON / XML / regex, size limits, HTML injection"], 14, 5)
card(s, 6.05, 1.8, 6.8, 4.9)
text(s, 6.3, 1.95, 6.3, 0.4, "SAMPLE EXPECTED vs ACTUAL", 13, ACC2, True)
tbl = s.shapes.add_table(8, 4, Inches(6.3), Inches(2.4), Inches(6.3), Inches(3.9)).table
for j, hname in enumerate(["ID", "Input / machine", "Expected", "Status"]):
    c = tbl.cell(0, j); c.text = hname
sel = [c for c in EVID["cases"] if c[0] in ("T01", "T03", "T08", "T10", "T13", "T17", "T21")]
for i, c in enumerate(sel, 1):
    for j, v in enumerate([c[0], c[2][:44], c[3][:22], c[5]]):
        tbl.cell(i, j).text = v
for r in range(8):
    for cidx in range(4):
        cell = tbl.cell(r, cidx)
        cell.fill.solid(); cell.fill.fore_color.rgb = SURF2 if r else RGBColor(0x1F, 0x2B, 0x4A)
        for p in cell.text_frame.paragraphs:
            for run in p.runs:
                run.font.size = Pt(11); run.font.name = FONT; run.font.bold = (r == 0)
                run.font.color.rgb = OK if (r and cidx == 3) else TEXT
for cidx, wd in enumerate([0.6, 3.1, 1.8, 0.8]):
    tbl.columns[cidx].width = Inches(wd)

# ---------------------------------------------------------------- 14 results
s = new("Results & performance", "Interactive on machines up to the 60-state limit")
bench = json.loads(__import__("subprocess").run([sys.executable, os.path.join(ROOT, "tools", "benchmark.py")], capture_output=True, text=True).stdout)
kp = [("simulate 2,000 symbols", bench["simulate_2000_symbols_60_states_ms"]), ("Mealy → Moore", bench["mealy_to_moore_60_states_ms"]),
      ("minimise", bench["minimize_60_states_ms"]), ("equivalence check", bench["equivalence_60_vs_minimal_ms"]),
      ("logic synthesis (16 states)", bench["logic_synthesis_16_states_ms"]), ("regex → min DFA", bench["regex_pipeline_ms"])]
for i, (l, v) in enumerate(kp):
    x, y = 0.6 + (i % 3) * 4.15, 1.8 + (i // 3) * 1.55
    card(s, x, y, 3.95, 1.35)
    text(s, x + 0.2, y + 0.1, 3.5, 0.75, f"{v} ms", 32, ACC2 if i % 2 else ACC, True)
    text(s, x + 0.2, y + 0.9, 3.5, 0.4, l, 14, MUTED)
card(s, 0.6, 5.05, 12.25, 1.8)
bullets(s, 0.85, 5.15, 11.8, 1.7, ["Conversion never changes behaviour but often changes the state count||  (3 → 4 for the 101 detector)",
                                    "Only the redundant demo machine shrinks||  under minimisation (5 → 3: q4 unreachable, q1 ≡ q2)",
                                    "Limits:||  60 states · 10 Boolean variables for exact logic minimisation · deterministic machines only"], 14, 4)

# ---------------------------------------------------------------- 15 team
s = new("Team & contributions", "Every member explains their own part in the demo")
team = [("Darsh Jasoria", "S24CSEU0844 · Team Leader", "Planning & integration · dashboard UI & design system · diagram editor · simulator & timing diagram"),
        ("Mahak Soni", "S24CSEU2741", "Engine core (models, simulate, convert) · API · repo, deployment, run guides"),
        ("Dhawni Jain", "S24CSEU0864", "Minimisation · equivalence checker · analysis · validation · digital-logic synthesis"),
        ("Dev Nirwan", "S24CSEU0835", "Test suite & evidence · examples & real-world catalogue · quiz · report & slides")]
for i, (n, e, d) in enumerate(team):
    x, y = 0.6 + (i % 2) * 6.2, 1.8 + (i // 2) * 2.4
    card(s, x, y, 6.0, 2.2)
    text(s, x + 0.25, y + 0.15, 5.5, 0.5, n, 22, TEXT, True)
    text(s, x + 0.25, y + 0.7, 5.5, 0.4, e, 13, ACC2)
    text(s, x + 0.25, y + 1.15, 5.5, 1.0, d, 14, MUTED)
text(s, 0.6, 6.65, 12, 0.4, "Faculty: Rashmi Kumari · Batch 43", 14, MUTED)

# ---------------------------------------------------------------- 16 conclusion
s = new("Conclusion & future scope")
card(s, 0.6, 1.5, 6.0, 5.3)
text(s, 0.85, 1.65, 5.5, 0.4, "ACHIEVED", 13, ACC2, True)
bullets(s, 0.85, 2.1, 5.5, 4.6, ["Complete, verifiable Mealy/Moore toolkit", "Equivalence checker as the headline feature", f"{EVID['passed']} tests, 0 failures", "Dark/light dashboard, responsive", "Run guides for humans and AI agents", "Deployable on Vercel, GitHub-ready"], 16)
card(s, 6.85, 1.5, 6.0, 5.3)
text(s, 7.1, 1.65, 5.5, 0.4, "NEXT", 13, ACC, True)
bullets(s, 7.1, 2.1, 5.5, 4.6, ["Nondeterministic / probabilistic transducers", "Pushdown automata & Turing machines", "Hopcroft O(n log n) minimisation", "Verilog / VHDL export", "Shareable links, classroom assignment mode", "Open the exported .jff in JFLAP to double-check"], 16)

# ---------------------------------------------------------------- 17 demo / Q&A
s = prs.slides.add_slide(BLANK)
bg(s)
text(s, 0.9, 1.5, 11.5, 1.2, "Live demo & questions", 48, TEXT, True)
card(s, 0.9, 3.0, 11.5, 3.3)
text(s, 1.15, 3.15, 11, 0.4, "DEMO ORDER (≈ 6 min)", 13, ACC2, True)
bullets(s, 1.15, 3.6, 11, 2.7, ["Load “Mealy 101 detector” → Simulate (step, back, timing, compare with Moore)",
                                  "Convert → Moore (4 states) → equivalence verified",
                                  "Load “redundant demo” → Minimise (5 → 3)",
                                  "Equivalence: detector vs parity → shortest counterexample “1”",
                                  "Analysis & Logic → Real-world → Quiz → Test lab"], 16, 5)
text(s, 0.9, 6.7, 11.5, 0.4, "Thank you  ·  Darsh Jasoria · Mahak Soni · Dhawni Jain · Dev Nirwan", 14, MUTED)

os.makedirs(os.path.join(ROOT, "Presentation"), exist_ok=True)
out = os.path.join(ROOT, "Presentation", "Mealy_Moore_Simulator_Milestone2.pptx")
prs.save(out)
print("saved", out, len(prs.slides), "slides")
