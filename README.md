# Mealy & Moore Machine Simulator

**CSET302 · Automata Theory and Computability · Bennett University (SCSET)**
Milestone-II: Final Simulator Demonstration & Evaluation · Batch 43 · Faculty: Rashmi Kumari

An interactive, professional simulator for **Mealy and Moore machines** with a dark-theme dashboard:
visual diagram editor, step-by-step debugger, Mealy ⇄ Moore conversion, minimisation, a machine
**equivalence checker**, reachability analysis, digital-logic synthesis, a finite-automata toolkit
(regex → NFA → DFA → minimal DFA), real-world applications, a quiz mode and a test lab.

---

## Overview

The core is a **pure-Python engine** (`SourceCode/automata/`, standard library only) that is exposed by a
small **Flask JSON API** and used by a **static browser front end** (HTML/CSS/JS + Cytoscape.js).
All behaviour you see in the UI is computed by the Python engine, which is covered by **195 automated tests**.
The API is stateless, so the whole app deploys to **Vercel** as a serverless function plus static files.

## Supported features

| # | Feature | Where |
|---|---|---|
| 1 | Interactive state-diagram editor (add/drag/rename/delete, undo/redo, auto-layout, PNG/SVG export) | *Diagram Editor* |
| 2 | Step-by-step simulation, step back, breakpoints, speed control, timing diagram | *Simulate & Debug* |
| 3 | Mealy → Moore and Moore → Mealy conversion with state-mapping explanation | *Convert* |
| 4 | State minimisation (partition-refinement rounds shown) | *Minimise* |
| 5 | Automatic validation (error / warning / info codes) | everywhere (top-bar pill), *Analysis* |
| 6 | **Machine equivalence checker** with shortest counterexample or bisimulation proof | *Equivalence & Compare* |
| 7 | Machine comparison (structural table + behaviour) | *Equivalence & Compare* |
| 8 | Reachability analysis, unreachable-state detection, completeness map, SCCs | *Analysis & Validation* |
| 9 | Digital-logic view: state assignment, state table, Quine–McCluskey equations | *Digital-Logic View* |
| 10 | Finite-automata toolkit: regex → ε-NFA → DFA → minimal DFA, custom NFA/DFA | *FA Toolkit* |
| 11 | **Real-World FSM Applications** (9 working machines with explanations) | *Real-World Applications* |
| 12 | Practice & quiz mode (answers checked by the real engine) | *Practice & Quiz* |
| 13 | Batch test runner (T01…Tn table), exports (JSON, JFLAP `.jff`, DOT, SVG, PNG), printable machine report | *Test Lab & Export* |
| 14 | Save / load machines (JSON, JFLAP import), 13 built-in examples, sequence-detector generator | top bar, *Editor* |
| 15 | Dark / light theme, keyboard shortcuts, responsive layout | top bar |

## Technology stack and dependencies

| Component | Version |
|---|---|
| Python | 3.10+ (developed and tested on **3.12**) |
| Flask (only runtime dependency) | **3.1.3** |
| Cytoscape.js (vendored, MIT) | **3.30.2** → `SourceCode/public/vendor/` |
| pytest (tests) | 9.2.0 |
| python-docx / python-pptx / matplotlib / pillow (only to rebuild report, slides, figures) | 1.2.0 / 1.0.2 / 3.11.2 / 13.0.0 |

No Node.js, no build step, no database.

**Prerequisites and environment:** Python 3.10+ and `pip`; any modern browser (Chrome, Edge, Firefox, Safari);
runs on macOS, Linux and Windows 10/11. Internet is needed only to install Flask the first time.

## Installation

1. Open a terminal in the project folder: `cd MealyMoore_Simulator_Milestone2`
2. Create a virtual environment: `python3 -m venv .venv`
3. Activate it: `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`)
4. Install dependencies: `pip install -r requirements.txt`
   (runtime only: `pip install -r SourceCode/requirements.txt`)

## How to run

1. Start the server: `python SourceCode/run.py`
2. Open **http://127.0.0.1:8000** in a browser (other port: `PORT=9000 python SourceCode/run.py`).
3. Stop with `Ctrl+C`.

Entry point: `SourceCode/run.py` → `SourceCode/api/index.py` (Flask app) → static files in `SourceCode/public/`.

Sample commands (while the server is running):

```bash
curl http://127.0.0.1:8000/api/health
curl -X POST http://127.0.0.1:8000/api/simulate -H "Content-Type: application/json" \
     -d @TestCases/sim_request_example.json
```

See `HOW_TO_RUN.txt` (humans) and `AI_RUN_GUIDE.txt` (AI agents) for the full walkthrough including
Vercel deployment and pushing to GitHub.

## Example

**Automaton definition** — `Mealy sequence detector 101` (overlapping), Σ = {0, 1}, Δ = {0, 1}, start S0
(file: `TestCases/example_machines/mealy-seq101.json`; load it with *Load* in the app):

| State | on 0 → next / out | on 1 → next / out |
|---|---|---|
| S0 | S0 / 0 | S1 / 0 |
| S1 | S2 / 0 | S1 / 0 |
| S2 | S0 / 0 | S1 / 1 |

**Input** `1010101` → **output** `0010101`:

```text
state:   S0 -1/0-> S1 -0/0-> S2 -1/1-> S1 -0/0-> S2 -1/1-> S1 -0/0-> S2 -1/1-> S1
output:  0 0 1 0 1 0 1  →  "0010101"      (n = 7 inputs → 7 outputs)
```

The same machine converted to Moore has 4 states (`S0[0] S1[0] S2[0] S1[1]`) and produces
`0 0010101` (n + 1 outputs). The equivalence checker proves the two machines equivalent.

Programmatic use of the engine:

```python
import sys; sys.path.insert(0, "SourceCode")
from automata.examples import get_example
from automata.simulate import simulate
from automata.convert import mealy_to_moore
from automata.equivalence import check_equivalence

m = get_example("mealy-seq101")
print(simulate(m, "1010101").output_string)               # 0010101
print(check_equivalence(m, mealy_to_moore(m))["equivalent"])  # True
```

## Project structure

```text
MealyMoore_Simulator_Milestone2/
├── README.md · HOW_TO_RUN.txt · AI_RUN_GUIDE.txt · VIVA_PREP_FOR_AI.txt · LICENSE · THIRD_PARTY_NOTICES.md
├── requirements.txt            all dependencies (runtime + tests + report tools)
├── SourceCode/                     ← deployable project (Vercel "Root Directory")
│   ├── run.py                      local server (entry point)
│   ├── vercel.json · requirements.txt · .python-version
│   ├── api/index.py                Flask JSON API (+ serves public/ locally)
│   ├── automata/                   pure-Python engine
│   │   ├── models.py               Machine data model, JSON I/O, input tokenising
│   │   ├── simulate.py             simulation, traces, missing-transition policies, batch runner
│   │   ├── convert.py              Mealy ⇄ Moore
│   │   ├── minimize.py             partition-refinement minimisation
│   │   ├── equivalence.py          product-automaton equivalence checker
│   │   ├── analysis.py             reachability, completeness, SCCs, statistics
│   │   ├── validate.py             validation codes (E_*/W_*/I_*)
│   │   ├── logic.py                state assignment + Quine–McCluskey
│   │   ├── fa.py                   regex→NFA→DFA→minimal DFA
│   │   ├── generators.py           KMP-based sequence detectors
│   │   ├── examples.py             13 machines + real-world catalogue
│   │   ├── render.py               SVG / DOT rendering, layered layout
│   │   ├── jflap.py                JFLAP .jff import/export
│   │   ├── quiz.py · report.py     quiz generator · printable machine report
│   └── public/                     dashboard (index.html, css/, js/, vendor/)
├── TestCases/                      pytest suite (195 tests), pytest_log.txt, test_evidence.*, example_machines/ (13 JSON), sample_batches/ (13 CSV)
├── Screenshots/                    UI screenshots used in the report and slides
├── Report/                         IEEE-format report: PDF + editable DOCX (figures/ = images used in it)
├── Presentation/                   PowerPoint deck
└── tools/                          scripts that regenerate screenshots, figures, evidence, report, slides
```

## Testing

```bash
pytest TestCases -q          # expected: 195 passed
python tools/make_test_evidence.py   # regenerates TestCases/test_evidence.{csv,md,json}
```

The suite follows the guide's template (normal, invalid, boundary and mathematical-correctness cases):
exhaustive/random cross-checks (conversion, minimisation and equivalence are verified against brute-force
enumeration of all input words up to a length), independent arithmetic oracles (serial adder vs integer
addition, 2's complementer vs `(-x) mod 2ⁿ`), Python `re` as the oracle for regex automata, and API
limit/error tests. Cross-checking with JFLAP is supported via *Export → JFLAP (.jff)*.

**Test data:** `TestCases/example_machines/` (13 machine definitions), `TestCases/sample_batches/` (13 `input,expected` CSV files
for the *Test Lab*), `TestCases/sim_request_example.json` (API request used above).
**Expected behaviour:** all 195 tests pass; `TestCases/pytest_log.txt` is the log of a passing run and
`TestCases/test_evidence.md` lists expected vs actual for 26 scenarios (Test ID, input, expected, actual, status).
In the app, load a CSV from `sample_batches/` in *Test Lab & Export* → *Run tests*: every row should show **Pass**.

## Known limitations and troubleshooting

* Exact logic minimisation (Quine–McCluskey) is capped at 10 Boolean input bits; machines are limited to
  60 states / 30 symbols per alphabet for responsiveness (API limits).
* JFLAP import/export covers Mealy and Moore machines only and was written from the documented file
  structure; round-trips are tested, but open an exported file in JFLAP to double-check on your version.
* Missing transitions are **never** filled in silently: `strict` stops with an error, `trap` uses an explicit ⊥ state.
* macOS: port 5000 is used by AirPlay Receiver, which is why the default port is **8000**.
* "Cannot reach the server": start `python SourceCode/run.py` and open the printed URL.
* Diagrams are drawn with Cytoscape.js; very large machines (> 60 states) are rejected by the API.

## Team contributions and acknowledgements

| Member | Enrollment no. | Role / main modules |
|---|---|---|
| Darsh Jasoria | S24CSEU0844 | **Team leader** · planning & integration · dashboard UI · diagram editor · simulator & timing diagram |
| Mahak Soni | S24CSEU2741 | Core engine (`models`, `simulate`, `convert`) · API · repository, deployment, run guides |
| Dhawni Jain | S24CSEU0864 | Analysis, minimisation, equivalence checker, validation, logic synthesis |
| Dev Nirwan | S24CSEU0835 | Test suite & evidence, examples/real-world catalogue, quiz mode, report & slides |

> **Before submitting:** every member must be able to explain their own part; edit this table so it
> states exactly what each person actually did.

Licence: MIT (`LICENSE`); third-party components are listed in `THIRD_PARTY_NOTICES.md`.

Acknowledgements: Cytoscape.js (MIT) for diagram rendering; JFLAP for cross-checking; Python `re` as a test oracle.
