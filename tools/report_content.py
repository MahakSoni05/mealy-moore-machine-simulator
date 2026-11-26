"""Single source of truth for the IEEE-format technical report (rendered to PDF via HTML and to DOCX).

Block model (tuples):
  ("h1", text) ("h2", text) ("p", text) ("ul", [text]) ("ol", [text])
  ("table", caption, header, rows, {"span": bool, "widths": [..], "small": bool})
  ("fig", image_path, caption, {"span": bool, "width": inches})
  ("code", text) ("note", text)
Inline markup inside text: **bold**, *italic*, `code`.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "SourceCode"))

from automata.convert import mealy_to_moore, moore_to_mealy  # noqa: E402
from automata.examples import EXAMPLES, get_example, list_examples  # noqa: E402
from automata.minimize import minimize  # noqa: E402

FIG = os.path.join(ROOT, "Report", "figures")
EVID = json.load(open(os.path.join(ROOT, "TestCases", "test_evidence.json"), encoding="utf-8"))

def _count(globs):
    import glob
    return sum(len(open(f, encoding="utf-8").read().splitlines()) for g in globs for f in glob.glob(os.path.join(ROOT, g)))


def _endpoints():
    from api.index import app
    return len({r.rule for r in app.url_map.iter_rules() if r.rule.startswith("/api/")})


STATS = {"engine": _count(["SourceCode/automata/*.py"]), "api": _count(["SourceCode/api/index.py"]),
         "ui": _count(["SourceCode/public/js/*.js", "SourceCode/public/css/*.css", "SourceCode/public/index.html"]),
         "tests": _count(["TestCases/*.py"]), "endpoints": _endpoints()}

TITLE = "Mealy and Moore Machine Simulator: An Interactive Platform for Simulation, Conversion, Minimisation and Equivalence Checking"
SHORT_TITLE = "Mealy and Moore Machine Simulator"
UNIVERSITY = "Bennett University"
SCHOOL = "School of Computer Science and Engineering Technology (SCSET)"
COURSE = "CSET302 – Automata Theory and Computability"
FACULTY = "Rashmi Kumari"
BATCH = "43"
DATE = "November 2026"
EVAL_WINDOW = "23–27 November 2026"
TEAM = [("Darsh Jasoria", "S24CSEU0844", "Team Leader"), ("Mahak Soni", "S24CSEU2741", "Member"),
        ("Dhawni Jain", "S24CSEU0864", "Member"), ("Dev Nirwan", "S24CSEU0835", "Member")]

ABSTRACT = (
    "Mealy and Moore machines are the standard finite-state transducers behind sequential controllers, protocol handlers and "
    "serial arithmetic circuits, yet students rarely get to experiment with them interactively. This report presents an interactive "
    "simulator for both machine types, developed for the CSET302 course. A pure-Python engine implements simulation with full "
    "execution traces, explicit policies for missing transitions, Mealy-to-Moore and Moore-to-Mealy conversion, partition-refinement "
    "minimisation, a product-automaton equivalence checker that returns the shortest counterexample, reachability analysis, "
    "automatic validation and digital-logic synthesis with Quine–McCluskey minimisation. A supporting toolkit converts regular "
    "expressions to NFAs, DFAs and minimal DFAs. The engine is exposed through a stateless Flask API and used by a dark-theme browser "
    "dashboard with a visual diagram editor, a step-by-step debugger, timing diagrams, a quiz mode and real-world application "
    "examples; the whole system deploys on Vercel. Correctness is established by 195 automated tests that cross-check every "
    "algorithm against exhaustive enumeration, independent arithmetic oracles and Python's regular-expression engine, together with "
    "26 documented scenario checks. All tests pass. Converting a Mealy machine to Moore adds states while preserving behaviour "
    "(three to four for a 101 detector), which the equivalence checker proves, and every operation completes within milliseconds "
    "on machines of 60 states."
)
KEYWORDS = "Mealy machine, Moore machine, finite-state transducer, state minimisation, equivalence checking, automata simulator, Flask, Vercel"

REFS = [
    "J. E. Hopcroft, R. Motwani, and J. D. Ullman, *Introduction to Automata Theory, Languages, and Computation*, 3rd ed. Boston, MA, USA: Pearson, 2006.",
    "G. H. Mealy, “A method for synthesizing sequential circuits,” *Bell Syst. Tech. J.*, vol. 34, no. 5, pp. 1045–1079, Sep. 1955.",
    "E. F. Moore, “Gedanken-experiments on sequential machines,” in *Automata Studies*. Princeton, NJ, USA: Princeton Univ. Press, 1956, pp. 129–153.",
    "Z. Kohavi and N. K. Jha, *Switching and Finite Automata Theory*, 3rd ed. Cambridge, U.K.: Cambridge Univ. Press, 2010.",
    "M. Sipser, *Introduction to the Theory of Computation*, 3rd ed. Boston, MA, USA: Cengage Learning, 2013.",
    "K. Thompson, “Programming techniques: Regular expression search algorithm,” *Commun. ACM*, vol. 11, no. 6, pp. 419–422, Jun. 1968.",
    "E. J. McCluskey, “Minimization of Boolean functions,” *Bell Syst. Tech. J.*, vol. 35, no. 6, pp. 1417–1444, Nov. 1956.",
    "R. E. Tarjan, “Depth-first search and linear graph algorithms,” *SIAM J. Comput.*, vol. 1, no. 2, pp. 146–160, Jun. 1972.",
    "S. H. Rodger and T. W. Finley, *JFLAP: An Interactive Formal Languages and Automata Package*. Sudbury, MA, USA: Jones & Bartlett, 2006.",
    "J. E. Hopcroft, “An n log n algorithm for minimizing states in a finite automaton,” in *Theory of Machines and Computations*. New York, NY, USA: Academic Press, 1971, pp. 189–196.",
    "D. E. Knuth, J. H. Morris, Jr., and V. R. Pratt, “Fast pattern matching in strings,” *SIAM J. Comput.*, vol. 6, no. 2, pp. 323–350, Jun. 1977.",
    "M. Franz *et al.*, “Cytoscape.js 2023 update: a graph theory library for visualization and analysis,” *Bioinformatics*, vol. 39, no. 1, Art. no. btad031, Jan. 2023.",
    "Pallets Projects, “Flask documentation (version 3.1),” 2025. [Online]. Available: https://flask.palletsprojects.com/",
]


def example_rows():
    rows = []
    for e in list_examples():
        m = get_example(e["id"])
        other = mealy_to_moore(m) if m.is_mealy else moore_to_mealy(m)
        rows.append([m.name.replace("Mealy ", "").replace("Moore ", ""), m.kind.title(), len(m.states), len(m.delta),
                     f"{other.kind.title()}: {len(other.states)}", minimize(m)["after"]])
    return rows


def table_items(blk):
    """Convert a table block into (intro, [markup items]) — the report uses lists, not tables."""
    _, cap, head, rows, opts = blk
    rows = [[str(c).replace("*", "∗") for c in r] for r in rows]   # "*" in regexes must not trigger italics
    items = []
    if head[0] == "ID" and len(head) == 6:                      # test evidence
        for r in rows:
            r = [str(c) for c in r]
            items.append(f"**{r[0]}** {r[1]}: {r[2]} — expected {r[3]}; actual {r[4]}; **{r[5]}**.")
        return cap, items
    mode = opts.get("mode", "labeled")
    for r in rows:
        r = [str(c) for c in r]
        if mode == "plain":
            items.append(f"**{r[0]}** – {r[1]}" + (f" ({'; '.join(r[2:])})" if len(r) > 2 else ""))
        else:
            items.append(f"**{r[0]}** – " + "; ".join(f"{h}: {v}" for h, v in zip(head[1:], r[1:])))
    return cap, items


def roman(n):
    out = ""
    for v, t in [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= v:
            out += t
            n -= v
    return out


def index_data(blocks):
    """Return (sections, figures) for the printed index.  sections: [(no, title, [subtitles])]."""
    secs, figs = [], []
    n1 = n2 = nf = 0
    for b in blocks:
        if b[0] == "h1" and b[1] != "APPENDIX":
            n1 += 1
            n2 = 0
            secs.append([roman(n1), b[1], []])
        elif b[0] == "refs":
            secs.append(["", "References", ["Thirteen numbered IEEE-style references"]])
        elif b[0] == "h1":
            secs.append(["", "Appendix", []])
        elif b[0] == "h2":
            n2 += 1
            if secs:
                secs[-1][2].append(b[1])
        elif b[0] == "fig":
            nf += 1
            figs.append((nf, b[2]))
    fill = {"Team Contributions": ["Member-wise contributions"], "Conclusion and Future Scope": ["Conclusion", "Future scope"]}
    for sc in secs:
        if not sc[2] and sc[1] in fill:
            sc[2] = fill[sc[1]]
    return secs, figs


def build(bench):
    ex = example_rows()
    B = []
    add = B.append
    n_tests = EVID["passed"]
    n_cases = len(EVID["cases"])

    # ------------------------------------------------------------------ I
    add(("h1", "Introduction"))
    add(("h2", "Motivation"))
    add(("p", "Sequential systems such as traffic-light controllers, vending machines, serial adders and communication-protocol "
              "detectors are naturally described as finite-state machines that *produce output*. Two classical models dominate: the Mealy machine [2], "
              "whose output depends on the current state and the current input, and the Moore machine [3], whose output depends on the current state "
              "alone. Understanding the difference, converting between the two, and proving that two designs behave identically are core skills of an "
              "automata-theory course [1], [4], [5]."))
    add(("p", "Desktop tools such as JFLAP [9] are widely used for teaching, and we use them as a reference for cross-checking. Our aim was a "
              "web-based, interactive and *verifiable* alternative that runs in any browser, shows every step of every algorithm, and treats edge cases "
              "(incomplete machines, invalid symbols, the empty string) explicitly rather than silently."))
    add(("h2", "Problem Statement and Scope"))
    add(("p", "Design and implement a simulator for Mealy and Moore machines that (i) lets a user build a machine visually, (ii) simulates it step by "
              "step with a full trace, (iii) converts between the two models, (iv) minimises and compares machines, and (v) validates machines "
              "automatically. The scope is deterministic Mealy/Moore machines; a supporting module covers DFAs, NFAs, ε-NFAs and regular expressions. "
              "Pushdown automata and Turing machines are outside the scope of this milestone."))
    add(("h2", "Contributions"))
    add(("ul", [
        "A dependency-free Python engine for Mealy/Moore machines with explicit, documented semantics for edge cases.",
        "A **machine equivalence checker** (product-automaton BFS) that returns the shortest distinguishing input or a bisimulation proof, working across Mealy and Moore.",
        "Interactive dark-theme dashboard: diagram editor with undo/redo, step-by-step debugger with timing diagram, conversion, minimisation, analysis, digital-logic view, quiz mode and a Real-World FSM Applications section.",
        f"A rigorous test strategy: {n_tests} automated tests plus {n_cases} documented scenario checks, using independent oracles.",
        "A stateless architecture that deploys unchanged on Vercel, with an open GitHub repository layout and run guides for humans and AI agents.",
    ]))

    # ------------------------------------------------------------------ II
    add(("h1", "Objectives and Requirements"))
    add(("h2", "Objectives"))
    add(("ol", [
        "Simulate Mealy and Moore machines on arbitrary input strings and expose every step.",
        "Convert Mealy ⇄ Moore and demonstrate behavioural equivalence.",
        "Minimise machines and detect unreachable and equivalent states.",
        "Decide equivalence of any two machines and explain a negative answer with a counterexample.",
        "Validate machines automatically and report problems with stable codes.",
        "Provide a professional, accessible, responsive user interface and a deployable code base.",
    ]))
    add(("h2", "Functional Requirements"))
    add(("table", "Functional requirements and the modules that satisfy them",
         ["ID", "Requirement", "Module"],
         [["FR1", "Visual editor: add/move/rename/delete states and transitions, undo/redo, save/load", "diagram.js, core.js"],
          ["FR2", "Step-by-step simulation, step back, breakpoints, trace and timing diagram", "simulate.py, views_build.js"],
          ["FR3", "Mealy → Moore and Moore → Mealy conversion with state-mapping table", "convert.py"],
          ["FR4", "Minimisation with partition-refinement rounds", "minimize.py"],
          ["FR5", "Automatic validation (error/warning/info codes)", "validate.py"],
          ["FR6", "Equivalence checking with shortest counterexample", "equivalence.py"],
          ["FR7", "Reachability, completeness map, SCCs, machine comparison", "analysis.py"],
          ["FR8", "State assignment and minimised Boolean equations", "logic.py"],
          ["FR9", "Regex → ε-NFA → DFA → minimal DFA; custom NFA/DFA tools", "fa.py"],
          ["FR10", "Examples, sequence-detector generator, real-world catalogue", "examples.py, generators.py"],
          ["FR11", "Quiz mode checked by the real engine; batch test runner; exports (JSON, JFLAP, DOT, SVG, PNG); machine report", "quiz.py, report.py, jflap.py"]],
         {"mode": "plain", "widths": [0.12, 0.64, 0.24], "small": True}))
    add(("h2", "Non-Functional Requirements"))
    add(("ul", [
        "**Correctness:** every algorithm is verified against an independent oracle (Section VI).",
        "**Robustness:** hostile or malformed input must never crash the server; all failures return structured errors; request size and machine size are bounded.",
        "**Usability:** dark and light themes, keyboard shortcuts, responsive layout down to phone width, reduced-motion support.",
        "**Portability:** one dependency (Flask), no build step, runs locally and on Vercel.",
        "**Security:** all dynamic HTML is escaped through a tagged-template helper; security headers on every response; no secrets in the repository.",
        "**Performance:** interactive response (< 100 ms) for machines up to the 60-state limit.",
    ]))
    add(("h2", "Non-Functional Requirements and Limitations"))
    add(("p", "The system must be correct (verified against independent oracles, Section VI), robust against malformed input, portable (one dependency, no build step) and interactive (< 100 ms). Machines are deterministic. Exact Boolean minimisation is limited to 10 input bits, machines to 60 states and 30 symbols per alphabet. "
              "JFLAP import/export covers Mealy and Moore machines and was written from the documented file structure."))

    # ------------------------------------------------------------------ III
    add(("h1", "Background and Theory"))
    add(("h2", "Mealy and Moore Machines"))
    add(("p", "Both machines are 6-tuples M = (Q, Σ, Δ, δ, λ, q₀) where Q is a finite set of states, Σ the input alphabet, Δ the output alphabet, "
              "δ : Q × Σ → Q the transition function and q₀ ∈ Q the start state. They differ in the output function λ (Fig. 1):"))
    add(("ul", [
        "**Mealy:** λ : Q × Σ → Δ. The output is produced by the *transition*; an input word of length n yields exactly n outputs.",
        "**Moore:** λ : Q → Δ. The output belongs to the *state*; the start state emits before any input, so n inputs yield n + 1 outputs.",
    ]))
    add(("fig", f"{FIG}/fig_block_diagrams.png", "Block diagrams: (a) Mealy — output logic sees the state and the input; (b) Moore — output logic sees the state only.", {"span": True, "width": 5.6}))
    add(("table", "Mealy versus Moore machines", ["Property", "Mealy", "Moore"],
         [["Output depends on", "state and input", "state only"],
          ["Outputs for n inputs", "n", "n + 1"],
          ["Reaction to input", "same clock cycle", "one cycle later"],
          ["Typical state count", "fewer", "more"],
          ["Output glitches", "possible", "none (registered)"],
          ["Natural applications", "detectors, arithmetic", "controllers, displays"]],
         {"mode": "labeled", "widths": [0.38, 0.31, 0.31], "small": True}))
    add(("h2", "Equivalence and Conversion"))
    add(("p", "Two machines are *equivalent* if every input word produces the same output word. Because a Moore machine has the extra initial output, the "
              "comparison is made on the transition behaviour: after reading a symbol, a Mealy machine emits λ(q, a) and a Moore machine emits λ(δ(q, a)). "
              "**Moore → Mealy** keeps the states and sets λ′(q, a) = λ(δ(q, a)). **Mealy → Moore** splits each state q into pairs (q, o), one for every output o that "
              "labels a transition entering q; the start state is (q₀, o₀) for a freely chosen initial output o₀. The Moore output string is then o₀ followed by the Mealy "
              "output string (Fig. 2)."))
    add(("fig", f"{FIG}/fig_conversion_flow.png", "Conversion between the two models and verification by the equivalence checker.", {"width": 3.4}))
    add(("h2", "Minimisation"))
    add(("p", "Two states are *distinguishable* if some input word makes them produce different outputs. Partition refinement [1], [10] starts from the partition "
              "induced by outputs (output rows for Mealy, state outputs for Moore) and repeatedly splits blocks whose members have successors in different blocks, "
              "until a fixed point is reached; each final block becomes one state of the minimal machine. States unreachable from q₀ are removed first."))
    add(("h2", "Digital Implementation"))
    add(("p", "A machine with |Q| states needs ⌈log₂|Q|⌉ flip-flops. After a state assignment, the next-state functions Dᵢ and output functions Zⱼ are Boolean functions "
              "of the state bits (and the input bits, for Mealy outputs). Unused codes and undefined transitions are don't-care conditions, which the "
              "Quine–McCluskey method [7] exploits to obtain minimal sum-of-products equations [4]."))
    add(("h2", "Supporting Automata"))
    add(("p", "The toolkit module uses Thompson's construction [6] to turn a regular expression into an ε-NFA, the subset construction with ε-closure to obtain a DFA, "
              "and the same partition-refinement idea to obtain the minimal DFA. Sequence detectors are built from the Knuth–Morris–Pratt automaton [11]."))

    # ------------------------------------------------------------------ IV
    add(("h1", "System Design"))
    add(("h2", "System Architecture"))
    add(("p", "The system has three layers (Fig. 3); a typical request is shown in Fig. 4. A pure-Python *engine* implements all automata logic. A thin, *stateless Flask API* validates requests, enforces size "
              "limits and returns JSON. A static *browser front end* (HTML, CSS, JavaScript and Cytoscape.js [12]) renders diagrams and pages. Because the API keeps no "
              "state, the identical code runs locally and as a Vercel serverless function; the editor keeps the current machine in browser storage and Save downloads a JSON file."))
    add(("fig", f"{FIG}/fig_architecture.png", "System architecture: browser, stateless Flask API and the pure-Python engine.", {"span": True, "width": 5.6}))
    add(("fig", f"{FIG}/fig_sequence.png", "System data flow: request sequence for one simulation (the API is stateless).", {"width": 3.1}))
    add(("h2", "Module Responsibilities"))
    add(("table", "Engine modules", ["Module", "Responsibility"],
         [["models", "Machine data model, JSON I/O, input tokenising (ε, multi-character symbols)"],
          ["simulate", "Step-wise simulation, traces, missing-transition policies, batch runner"],
          ["convert", "Mealy ⇄ Moore with state-mapping explanation"],
          ["minimize", "Reachability pruning and partition refinement"],
          ["equivalence", "Product-automaton BFS, shortest counterexample"],
          ["analysis / validate", "Reachability, completeness, SCCs; error/warning/info codes"],
          ["logic", "State assignment, truth tables, Quine–McCluskey"],
          ["fa / generators", "Regex → NFA → DFA; KMP sequence detectors"],
          ["render / jflap / report", "SVG/DOT export, JFLAP import/export, printable report"]],
         {"mode": "plain", "widths": [0.30, 0.70], "small": True}))
    add(("h2", "Data Structures"))
    add(("p", "A machine stores δ as a dictionary keyed by (state, symbol), and λ either as a dictionary keyed by (state, symbol) (Mealy) or by state (Moore). "
              "Using *partial* functions is deliberate: a missing key is an observable fact the simulator reports, never an assumption. State and symbol names are "
              "arbitrary strings, so machines such as the serial adder (symbols 00, 01, 10, 11) need no special casing."))
    add(("h2", "Algorithms and Flowcharts"))
    add(("code", "Algorithm 1  SIMULATE(M, w, policy)\n"
                 "  q ← q0 ; if M is Moore: emit λ(q)\n"
                 "  for i = 1 .. |w|:\n"
                 "     if w[i] ∉ Σ: return error(unknown symbol, i)\n"
                 "     if δ(q, w[i]) undefined:\n"
                 "         strict: return error(missing transition, i)\n"
                 "         trap  : q ← ⊥ ; emit ⊥ ; continue\n"
                 "     emit λ(q,w[i]) (Mealy) | λ(δ(q,w[i])) (Moore)\n"
                 "     q ← δ(q, w[i])\n"
                 "  return trace"))
    add(("fig", f"{FIG}/fig_sim_flow.png", "Flowchart of Algorithm 1 (simulation).", {"width": 2.5}))
    add(("code", "Algorithm 2  MEALY→MOORE(M, o0)\n"
                 "  start ← (q0, o0) ; queue ← [start]\n"
                 "  while queue: (q, o) ← pop\n"
                 "     for a ∈ Σ with δ(q, a) defined:\n"
                 "         next ← (δ(q, a), λ(q, a))\n"
                 "         δ'((q, o), a) ← next ; add next if new\n"
                 "  λ'((q, o)) ← o"))
    add(("code", "Algorithm 3  MINIMISE(M)\n"
                 "  remove states unreachable from q0\n"
                 "  block[q] ← id of initial signature(q)\n"
                 "  repeat\n"
                 "     sig(q) ← (block[q], [block[δ(q,a)] for a ∈ Σ])\n"
                 "     block' ← relabel by sig\n"
                 "  until |blocks| does not grow\n"
                 "  one state per block"))
    add(("code", "Algorithm 4  EQUIVALENT(A, B)\n"
                 "  queue ← [(a0, b0)] ; seen ← {(a0, b0)}\n"
                 "  while queue: (p, q) ← pop\n"
                 "     for each symbol x:\n"
                 "         (p', o1) ← step(A,p,x) ; (q', o2) ← step(B,q,x)\n"
                 "         if exactly one is undefined or o1 ≠ o2:\n"
                 "             return NOT equivalent, word(p,q)·x\n"
                 "         push (p', q') if unseen\n"
                 "  return equivalent (seen is a bisimulation)"))
    add(("fig", f"{FIG}/fig_equiv_flow.png", "Flowchart of Algorithm 4 (equivalence checking).", {"width": 2.5}))
    add(("table", "Complexity of the main algorithms", ["Operation", "Time"],
         [["Simulation of a word of length n", "O(n)"], ["Mealy → Moore", "O(|Q|·|Δ|·|Σ|)"], ["Minimisation", "O(|Q|²·|Σ|)"],
          ["Equivalence of A and B", "O(|Q_A|·|Q_B|·|Σ|)"], ["Reachability / SCC (Tarjan [8])", "O(|Q|·|Σ|)"]],
         {"mode": "plain", "widths": [0.62, 0.38], "small": True}))
    add(("h2", "System Workflow"))
    add(("p", "The dashboard groups its pages into Build, Transform, Verify, Learn and Tools, with a live validation pill, undo/redo, save/load and a theme toggle in the top bar. The typical workflow is shown in Fig. 7."))
    add(("fig", f"{FIG}/fig_workflow.png", "System workflow: typical user workflow through the dashboard.", {"span": True, "width": 5.8}))

    # ------------------------------------------------------------------ V
    add(("h1", "Implementation"))
    add(("h2", "Language, Frameworks and Versions"))
    add(("p", "The engine is written in Python 3.12 using only the standard library. Flask 3.1.3 [13] provides the HTTP layer. The browser code is plain JavaScript with the vendored "
              "Cytoscape.js 3.30.2 library; there is no build step. Tests use pytest 9.2. The Python engine contains " + f"{STATS['engine']:,} lines, the API {STATS['api']:,}, the front end {STATS['ui']:,} and the tests {STATS['tests']:,} lines."))
    add(("h2", "Handling of Invalid and Edge Cases"))
    add(("table", "Documented behaviour for invalid cases", ["Case", "Behaviour"],
         [["Symbol not in Σ", "Always an error with its position, in both policies; partial trace kept"],
          ["Missing transition, strict", "Stops with error type missing_transition; partial trace kept"],
          ["Missing transition, trap", "Moves to explicit state ⊥ that outputs ⊥; no silent trap otherwise"],
          ["Empty input ε", "Mealy: no output. Moore: one output (start state)"],
          ["Duplicate (state, symbol)", "Reported as E_NONDETERMINISTIC; first definition kept"],
          ["Undeclared state/output", "Validation error; conversion/minimisation refuse to run"],
          ["Malformed regex / JSON / XML", "Structured error message; XML entities rejected"],
          ["Oversized request", "HTTP 413 / 400 with message; limits in Section V-C"]],
         {"mode": "plain", "widths": [0.34, 0.66], "small": True}))
    add(("h2", "Validation Codes"))
    add(("p", "Every problem has a stable code and a level. *Errors* (for example E_BAD_START, E_UNKNOWN_SYMBOL, E_MISSING_OUTPUT) block simulation and conversion; *warnings* "
              "(W_INCOMPLETE, W_UNREACHABLE, W_UNUSED_SYMBOL) flag legal but suspicious machines; *info* items (I_MINIMIZABLE, I_UNUSED_OUTPUT) are observations. The complete list is given in Appendix B."))
    add(("h2", "API and Limits"))
    add(("p", f"The API offers {STATS['endpoints']} routes. To prevent resource exhaustion the server enforces a 1 MB request limit, at most 60 states, 30 symbols per alphabet, "
              "4,000 transitions, 2,000 input symbols and 200 regex characters. Unexpected exceptions are logged server-side and returned as a generic message, so internals never leak."))
    add(("h2", "Front End"))
    add(("p", "All pages are rendered through a tagged-template function that HTML-escapes every interpolated value, which removes the usual injection risk from state names or file "
              "contents. The machine lives in a small store with snapshot-based undo/redo (120 steps) and automatic persistence. Diagrams use Cytoscape.js with a layered "
              "layout computed by the server, automatic bending of edges that would cross a state, and node sizes derived from label length. The simulator draws a "
              "timing diagram (clock, input, state, output) that makes the Mealy-versus-Moore output timing visible (Fig. 8)."))
    add(("fig", f"{FIG}/fig_timing.png", "Timing diagrams for the 101 detector on input 1010101: Mealy (7 outputs) versus its Moore conversion (8 outputs).", {"width": 3.4}))
    add(("h2", "Deployment"))
    add(("p", "A vercel.json rewrites /api/* to the Flask function and Vercel's CDN serves the static dashboard. The same application runs locally with python run.py. A GitHub "
              "Actions workflow runs the test suite on every push. Run instructions for humans (HOW_TO_RUN.txt) and for AI agents (AI_RUN_GUIDE.txt) are part of the repository."))
    add(("h2", "Code Documentation"))
    add(("p", "Every public function carries a docstring stating purpose, arguments, return value and raised exceptions, and non-obvious steps (state splitting, ε-closure, "
              "partition refinement, acceptance checks) are commented. The repository map and per-file responsibilities are listed in the README."))

    # ------------------------------------------------------------------ VI
    add(("h1", "Testing and Verification"))
    add(("h2", "Test Plan"))
    add(("p", f"The suite contains **{n_tests} automated tests** in eight modules (simulation, conversion, minimisation, equivalence, analysis/validation, generators/logic, "
              "FA toolkit, API/IO) covering normal inputs, invalid input, boundary cases (ε, single symbols) and cases that target mathematical correctness. "
              f"In addition **{n_cases} scenario checks** compare expected and actual results for the table required by the course guide (Appendix A)."))
    add(("h2", "Verification Strategy"))
    add(("ul", [
        "**Exhaustive enumeration:** conversion, minimisation and equivalence results are compared with the original machine on *every* input word up to length 6–9.",
        "**Independent arithmetic oracles:** the serial adder is compared with integer addition for all 4-bit operand pairs (with a carry-out bit); the 2's complementer with (−x) mod 32; parity with popcount.",
        "**Reference implementations:** sequence detectors are compared with a string-matching counter on random and exhaustive inputs; regex automata with Python's re module.",
        "**Brute-force cross-check of the equivalence checker** on random machine pairs, plus a check that no shorter counterexample exists for the detector example.",
        "**Equation verification:** minimised Boolean equations are re-evaluated against every defined row of the state table.",
        "**Robustness tests:** malformed JSON/XML/regex, oversize requests, unknown endpoints and HTML injection in names.",
    ]))
    add(("h2", "Results"))
    add(("p", f"All {n_tests} automated tests and all {n_cases} scenario checks pass. Failures found *during development* were instructive: three of our own hand-computed expected values "
              "(vending-machine change, 2's complement and parity outputs) were wrong and were corrected after independent arithmetic oracles disagreed with them, and a greedy "
              "Quine–McCluskey cover was replaced by an exact branch-and-bound cover after a cyclic function exposed a non-minimal result."))

    # ------------------------------------------------------------------ VII
    add(("h1", "Results and Discussion"))
    add(("h2", "Illustrative Machines"))
    add(("fig", f"{FIG}/fig_mealy_detector.png", "Mealy 101 sequence detector (overlapping); edge labels are input/output.", {"width": 3.3}))
    add(("fig", f"{FIG}/fig_moore_from_mealy.png", "Moore machine obtained from Fig. 8: state S1 splits into S1[0] and S1[1].", {"width": 3.4}))
    add(("p", "The conversion of the 101 detector (Fig. 8 → Fig. 9) shows the characteristic cost of the Moore form: state S1 is entered both with output 0 and with output 1, so it "
              "splits into two states, giving four states instead of three. The equivalence checker confirms that both machines produce the same outputs for every input. Fig. 10 contrasts their output timing: seven outputs for the Mealy machine, eight for the Moore machine."))
    add(("fig", f"{FIG}/fig_timing.png", "Timing diagrams for the 101 detector on input 1010101: Mealy (7 outputs) versus its Moore conversion (8 outputs).", {"width": 3.1}))
    add(("table", "State counts of selected built-in machines (all verified error-free)", ["Machine", "Type", "|Q|", "|δ|", "Converted", "Minimal |Q|"],
         [r for r in ex if any(k in r[0] for k in ("detector 101", "vending", "serial", "redundant", "detector 1011"))], {"mode": "labeled", "span": True, "widths": [0.34, 0.09, 0.07, 0.07, 0.25, 0.18], "small": True}))
    add(("p", "The list above shows that conversion never loses behaviour but usually changes the state count; only the deliberately redundant demo machine shrinks under minimisation "
              "(five states to three, with q₄ removed as unreachable and q₁ ≡ q₂ merged)."))
    add(("fig", f"{FIG}/shot_dashboard.png", "Dashboard: live statistics, validation panel, diagram and example gallery (dark theme).", {"span": True, "width": 4.6}))
    add(("fig", f"{FIG}/shot_simulate.png", "Simulator: step 5 of 7 for the 101 detector — highlighted state and edge, output so far, trace table and timing diagram.", {"span": True, "width": 4.6}))
    add(("fig", f"{FIG}/shot_minimize.png", "Minimisation page: before/after diagrams, partition rounds and equivalence verification.", {"span": True, "width": 4.6}))
    add(("fig", f"{FIG}/shot_equivalence.png", "Equivalence checker: the 101 detector versus the parity checker — shortest counterexample is the input 1.", {"span": True, "width": 4.6}))
    add(("h2", "Performance Observations"))
    add(("table", "Median execution time of engine operations (60-state random Mealy machine unless stated)", ["Operation", "Time (ms)"],
         [["Simulate 2,000 input symbols", f"{bench['simulate_2000_symbols_60_states_ms']} ms"],
          ["Mealy → Moore conversion", f"{bench['mealy_to_moore_60_states_ms']} ms"],
          ["Minimisation", f"{bench['minimize_60_states_ms']} ms"],
          ["Equivalence (machine vs. its minimal form)", f"{bench['equivalence_60_vs_minimal_ms']} ms"],
          ["Logic synthesis (16 states)", f"{bench['logic_synthesis_16_states_ms']} ms"],
          ["Regex → NFA → DFA → minimal DFA", f"{bench['regex_pipeline_ms']} ms"]],
         {"mode": "plain", "widths": [0.70, 0.30], "small": True}))
    add(("p", "All operations complete in well under 100 ms on a laptop, so every page updates interactively. Logic synthesis is the most expensive operation because Quine–McCluskey "
              "is exponential in the number of Boolean variables; it is therefore capped at 10 variables and the exact-cover search has a node budget with a greedy fallback."))
    add(("h2", "Discussion and Limitations"))
    add(("ul", [
        "**Unreachable states are silent:** they never affect an output, which is why the dashboard marks them and the validator warns about them.",
        "**Initial output choice:** the Moore start-state output in Mealy → Moore is a free parameter; the tool exposes it and documents that it only changes the first output symbol.",
        "**Exhaustive tests are bounded:** equivalence is *proved* by the product construction, while the tests' brute-force cross-checks are bounded in word length (a sanity check, not a proof).",
        "**JFLAP compatibility** was implemented from the file-format structure and round-trip tested; users should confirm with their JFLAP version.",
        "**Scope:** nondeterministic transducers, pushdown automata and Turing machines are not covered in this milestone.",
    ]))

    # ------------------------------------------------------------------ VIII
    add(("h1", "Team Contributions"))
    add(("table", "Member-wise contributions", ["Member (enrollment no.)", "Contribution"],
         [["Darsh Jasoria (S24CSEU0844), Team Leader", "Project planning and integration; dashboard UI and design system; interactive diagram editor; simulator, debugger and timing diagram"],
          ["Mahak Soni (S24CSEU2741)", "Core engine (models, simulation, conversion); API; repository, deployment and run guides"],
          ["Dhawni Jain (S24CSEU0864)", "Minimisation, equivalence checker, analysis, validation codes and digital-logic synthesis"],
          ["Dev Nirwan (S24CSEU0835)", "Test suite and evidence tables; examples and real-world catalogue; quiz mode; report and presentation"]],
         {"mode": "plain", "widths": [0.34, 0.66], "small": True}))
    add(("p", "All members take part in the demonstration and can explain their modules and the underlying automata concepts."))

    # ------------------------------------------------------------------ IX
    add(("h1", "Conclusion and Future Scope"))
    add(("p", "We built an interactive, verifiable simulator for Mealy and Moore machines whose engine, API and dashboard cover simulation, conversion, minimisation, equivalence "
              f"checking, analysis and logic synthesis. Correctness is supported by {n_tests} automated tests with independent oracles, and the system is documented, "
              "responsive, and deployable on Vercel. The main unresolved limitations are the size caps (60 states, 10 Boolean variables) and the unverified-against-JFLAP file format."))
    add(("p", "Realistic enhancements are: nondeterministic and probabilistic transducers; pushdown automata and Turing-machine simulation; Hopcroft's O(n log n) minimisation for very "
              "large machines; one-hot and user-defined state assignments in the logic view; HDL (Verilog/VHDL) export of the synthesised machine; collaborative sharing links; "
              "and an LMS-style assignment mode in which instructors define machines and the quiz grades student-drawn diagrams with the equivalence checker."))

    # ---------------------------------------------------------- appendices
    add(("refs",))
    add(("h1", "APPENDIX"))
    add(("h2", "A. Complete Test Evidence"))
    add(("table", "Expected versus actual results (generated by tools/make_test_evidence.py)", ["ID", "Feature", "Machine / input", "Expected", "Actual", "Status"],
         [list(c) for c in EVID["cases"]], {"span": True, "widths": [0.05, 0.19, 0.31, 0.19, 0.19, 0.07], "small": True}))
    add(("h2", "B. Validation Codes"))
    add(("table", "Validation codes", ["Level", "Code", "Meaning"],
         [["Error", "E_NO_STATES, E_NO_INPUTS", "No states / empty input alphabet"],
          ["Error", "E_BAD_START", "Start state not declared"],
          ["Error", "E_UNKNOWN_STATE / SYMBOL / OUTPUT", "Reference to an undeclared state, input or output symbol"],
          ["Error", "E_MISSING_OUTPUT", "Mealy transition or Moore state without output"],
          ["Error", "E_NONDETERMINISTIC", "Two transitions for the same (state, symbol)"],
          ["Error", "E_EPSILON_SYMBOL", "ε used as an input symbol"],
          ["Warning", "W_INCOMPLETE", "Undefined transitions (policy applies)"],
          ["Warning", "W_UNREACHABLE", "States that can never be entered"],
          ["Warning", "W_UNUSED_SYMBOL, W_NO_OUTPUTS", "Unused input symbol / empty output alphabet"],
          ["Info", "I_MINIMIZABLE, I_UNUSED_OUTPUT, I_OK", "Equivalent states exist / unused output / no problems"]],
         {"span": True, "widths": [0.10, 0.35, 0.55], "small": True}))
    add(("h2", "C. API Endpoints"))
    add(("table", "REST endpoints (JSON; all POST except the GET list)", ["Endpoint", "Purpose"],
         [["GET /api/health, /examples, /examples/{id}, /applications", "Status, built-in machines, real-world catalogue"],
          ["POST /api/validate, /analyze, /layout, /svg", "Validation, reachability analysis, node positions, SVG diagram"],
          ["POST /api/simulate, /simulate/compare", "Trace of a run; Mealy-vs-Moore side-by-side run"],
          ["POST /api/convert, /minimize, /logic", "Conversion, minimisation, digital-logic synthesis"],
          ["POST /api/equivalence, /compare", "Equivalence verdict, structural + behavioural comparison"],
          ["POST /api/batch, /generate/detector", "Batch test runner, sequence-detector generator"],
          ["POST /api/import/jff, /export, /report", "JFLAP import, export (json/jff/dot/svg), printable report"],
          ["POST /api/fa/regex, /fa/nfa2dfa, /fa/minimize, /fa/accepts", "Finite-automata toolkit"],
          ["POST /api/quiz/new, /quiz/check", "Quiz generation and checking"]],
         {"span": True, "widths": [0.45, 0.55], "small": True}))
    add(("h2", "D. Quick User Manual"))
    add(("ol", [
        "Install and start: pip install -r requirements-dev.txt, then python SourceCode/run.py and open http://127.0.0.1:8000.",
        "Load an example from the top bar or draw a machine in the Diagram Editor (double-click for a state, Transition tool to connect).",
        "Open Simulate & Debug, enter an input and use Step, Back, Play; tick the compare box to see the converted machine.",
        "Use Convert, Minimise and Equivalence & Compare; each shows a verified verdict.",
        "Export from Test Lab & Export (JSON, JFLAP, DOT, SVG, PNG, printable report) and run batch tests.",
    ]))
    add(("h2", "E. Additional Screenshots"))
    add(("fig", f"{FIG}/shot_editor.png", "Diagram editor with the tool palette, inspector and Moore traffic-light controller.", {"span": True, "width": 6.4}))
    add(("fig", f"{FIG}/shot_logic.png", "Digital-logic view: state codes, minimised equations and binary state table (Moore 1011 detector).", {"span": True, "width": 6.4}))
    add(("fig", f"{FIG}/shot_toolkit.png", "Finite-automata toolkit: (a|b)*abb → ε-NFA → DFA → minimal DFA with acceptance tests.", {"span": True, "width": 6.4}))
    add(("fig", f"{FIG}/shot_light.png", "Light theme of the dashboard.", {"span": True, "width": 6.4}))
    return prune(B)


DROP = {"Non-Functional Requirements", "Validation Codes", "Code Documentation", "B. Validation Codes", "C. API Endpoints",
        "D. Quick User Manual", "E. Additional Screenshots", "Front End"}


def prune(B):
    out, skip = [], False
    for blk in B:
        if blk[0] in ("h1", "h2"):
            skip = blk[0] == "h2" and blk[1] in DROP
        if not skip:
            out.append(blk)
    return out
