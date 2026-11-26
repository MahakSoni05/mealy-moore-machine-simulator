"""HTTP API (Flask) for the Mealy & Moore Machine Simulator.

Runs both locally (``python run.py``) and on Vercel as a serverless function
(``vercel.json`` rewrites ``/api/*`` here).  Every endpoint is *stateless*:
the machine travels in the request body as JSON, so nothing is stored on the
server.

Limits (denial-of-service protection): request body ≤ 1 MB, ≤ 60 states,
≤ 30 input symbols, ≤ 4 000 transitions, ≤ 2 000 input symbols per run.
"""
from __future__ import annotations

import csv
import io
import os
import sys
from typing import Any, Dict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask, Response, jsonify, request, send_from_directory  # noqa: E402
from werkzeug.exceptions import HTTPException  # noqa: E402

from automata import __version__  # noqa: E402
from automata import analysis, convert, equivalence, examples, fa, generators, jflap, logic  # noqa: E402
from automata import minimize as minimize_mod  # noqa: E402
from automata import quiz, render, report, simulate as sim, validate as val  # noqa: E402
from automata.models import MEALY, MOORE, Machine, MachineError  # noqa: E402

PUBLIC = os.path.join(ROOT, "public")
MAX_STATES, MAX_SYMBOLS, MAX_TRANSITIONS, MAX_INPUT = 60, 30, 4000, 2000

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
app.json.ensure_ascii = False  # type: ignore[attr-defined]


# ----------------------------------------------------------------- helpers
def _body() -> Dict[str, Any]:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise MachineError("Request body must be a JSON object.")
    return data


def _machine(d: Any) -> Machine:
    if not isinstance(d, dict):
        raise MachineError("'machine' must be an object.")
    m = Machine.from_dict(d)
    if len(m.states) > MAX_STATES:
        raise MachineError(f"Too many states (limit {MAX_STATES}).")
    if len(m.input_alphabet) > MAX_SYMBOLS or len(m.output_alphabet) > MAX_SYMBOLS:
        raise MachineError(f"Too many symbols (limit {MAX_SYMBOLS} per alphabet).")
    if len(m.delta) > MAX_TRANSITIONS:
        raise MachineError(f"Too many transitions (limit {MAX_TRANSITIONS}).")
    return m


def _need_valid(m: Machine) -> None:
    errs = [i for i in val.validate(m) if i["level"] == "error"]
    if errs:
        raise MachineError("The machine has validation errors: " + "; ".join(e["message"] for e in errs[:3]))


def _input_text(d: Dict[str, Any]) -> str:
    text = str(d.get("input", ""))
    if len(text) > MAX_INPUT * 4:
        raise MachineError("Input too long.")
    return text


@app.errorhandler(MachineError)
def _machine_error(e: MachineError):
    return jsonify({"error": str(e)}), 400


@app.errorhandler(413)
def _too_large(_e):
    return jsonify({"error": "Request too large (limit 1 MB)."}), 413


@app.errorhandler(404)
def _not_found(e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Unknown endpoint."}), 404
    return send_from_directory(PUBLIC, "index.html")


@app.errorhandler(Exception)
def _unexpected(e):
    if isinstance(e, HTTPException):          # 400/405/... keep their own status code
        return jsonify({"error": e.description or e.name}), e.code or 500
    # never leak internals
    app.logger.exception("unexpected error")
    return jsonify({"error": "Internal error while processing the request."}), 500


# --------------------------------------------------------------- read-only
@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "version": __version__})


@app.get("/api/examples")
def list_examples():
    return jsonify({"examples": examples.list_examples()})


@app.get("/api/examples/<key>")
def get_example(key: str):
    try:
        m = examples.get_example(key)
    except KeyError:
        return jsonify({"error": "Unknown example."}), 404
    return jsonify({"machine": m.to_dict(), "demo_input": examples.DEMO_INPUT.get(key, "")})


@app.get("/api/applications")
def applications():
    return jsonify({"applications": examples.applications()})


# --------------------------------------------------------------- machines
@app.post("/api/validate")
def validate():
    m = _machine(_body().get("machine"))
    issues = val.validate(m)
    return jsonify({"issues": issues, "summary": val.summarize(issues), "statistics": analysis.statistics(m)})


@app.post("/api/layout")
def layout():
    m = _machine(_body().get("machine"))
    pos = render.layout(m)
    return jsonify({"positions": {k: [v[0], v[1]] for k, v in pos.items()}})


@app.post("/api/svg")
def svg():
    d = _body()
    m = _machine(d.get("machine"))
    edge = d.get("highlight_edge")
    svg_text = render.to_svg(m, theme=str(d.get("theme", "light")), highlight_state=d.get("highlight_state"),
                             highlight_edge=tuple(edge) if isinstance(edge, list) and len(edge) == 2 else None)
    return jsonify({"svg": svg_text})


@app.post("/api/simulate")
def simulate():
    d = _body()
    m = _machine(d.get("machine"))
    tokens = sim.tokenize_input(m, _input_text(d))
    if len(tokens) > MAX_INPUT:
        raise MachineError(f"Input too long (limit {MAX_INPUT} symbols).")
    res = sim.simulate(m, tokens, str(d.get("policy", "strict")))
    return jsonify(res.to_dict())


@app.post("/api/simulate/compare")
def simulate_compare():
    """Run a machine and its Mealy↔Moore counterpart on the same input (shows n vs n+1 outputs)."""
    d = _body()
    m = _machine(d.get("machine"))
    _need_valid(m)
    tokens = sim.tokenize_input(m, _input_text(d))
    if len(tokens) > MAX_INPUT:
        raise MachineError(f"Input too long (limit {MAX_INPUT} symbols).")
    policy = str(d.get("policy", "strict"))
    other = convert.mealy_to_moore(m, d.get("initial_output")) if m.is_mealy else convert.moore_to_mealy(m)
    return jsonify({"a": sim.simulate(m, tokens, policy).to_dict(), "b": sim.simulate(other, tokens, policy).to_dict(),
                    "b_machine": other.to_dict()})


@app.post("/api/convert")
def convert_route():
    d = _body()
    m = _machine(d.get("machine"))
    _need_valid(m)
    if m.is_mealy:
        init = d.get("initial_output") or None
        if init is not None and init not in m.output_alphabet:
            raise MachineError(f"Initial output '{init}' is not in the output alphabet.")
        out = convert.mealy_to_moore(m, init)
    else:
        out = convert.moore_to_mealy(m)
    eq = equivalence.check_equivalence(m, out)
    return jsonify({"result": out.to_dict(), "table": convert.conversion_table(m, out),
                    "equivalent": eq["equivalent"], "pairs_explored": eq["pairs_explored"],
                    "direction": f"{m.kind}->{out.kind}"})


@app.post("/api/minimize")
def minimize_route():
    m = _machine(_body().get("machine"))
    _need_valid(m)
    res = minimize_mod.minimize(m)
    eq = equivalence.check_equivalence(m, res["machine"])
    return jsonify({"result": res["machine"].to_dict(), "rounds": res["rounds"], "removed": res["removed"],
                    "groups": res["groups"], "before": res["before"], "after": res["after"],
                    "already_minimal": res["already_minimal"], "verified_equivalent": eq["equivalent"]})


@app.post("/api/equivalence")
def equivalence_route():
    d = _body()
    a, b = _machine(d.get("a")), _machine(d.get("b"))
    _need_valid(a)
    _need_valid(b)
    return jsonify(equivalence.check_equivalence(a, b))


@app.post("/api/compare")
def compare():
    d = _body()
    a, b = _machine(d.get("a")), _machine(d.get("b"))
    _need_valid(a)
    _need_valid(b)
    return jsonify({"structure": analysis.compare_machines(a, b), "equivalence": equivalence.check_equivalence(a, b)})


@app.post("/api/analyze")
def analyze():
    m = _machine(_body().get("machine"))
    return jsonify(analysis.analyse(m))


@app.post("/api/logic")
def logic_route():
    d = _body()
    m = _machine(d.get("machine"))
    _need_valid(m)
    s = logic.synthesize(m, str(d.get("encoding", "binary")))
    bad = logic.verify_equations(m, s)
    out = logic.public(s)
    out["verified"] = not bad
    out["mismatches"] = bad
    return jsonify(out)


@app.post("/api/batch")
def batch():
    d = _body()
    m = _machine(d.get("machine"))
    cases = d.get("cases")
    if cases is None:                          # CSV text: "input,expected" per line
        rows = list(csv.reader(io.StringIO(str(d.get("csv", "")))))
        cases = [{"input": r[0] if r else "", "expected": r[1] if len(r) > 1 else ""} for r in rows
                 if r and not (r[0].strip().lower() in ("input", "#") or r[0].strip().startswith("#"))]
    if not isinstance(cases, list) or len(cases) > 500:
        raise MachineError("Provide at most 500 test cases.")
    results = sim.run_batch(m, cases, str(d.get("policy", "strict")))
    return jsonify({"results": results, "passed": sum(r["status"] == "Pass" for r in results), "total": len(results)})


@app.post("/api/generate/detector")
def gen_detector():
    d = _body()
    pattern = str(d.get("pattern", ""))
    if len(pattern) > 20:
        raise MachineError("Pattern too long (limit 20 symbols).")
    m = generators.sequence_detector(pattern, bool(d.get("overlapping", True)), str(d.get("kind", MEALY)),
                                     d.get("alphabet") or None)
    return jsonify({"machine": m.to_dict()})


# ------------------------------------------------------------ import/export
@app.post("/api/import/jff")
def import_jff():
    text = str(_body().get("text", ""))
    if len(text) > 500_000:
        raise MachineError("File too large.")
    return jsonify({"machine": jflap.from_jff(text).to_dict()})


@app.post("/api/export")
def export():
    d = _body()
    m = _machine(d.get("machine"))
    fmt = str(d.get("format", "json"))
    if fmt == "json":
        text, mime, ext = m.to_json(), "application/json", "json"
    elif fmt == "jff":
        text, mime, ext = jflap.to_jff(m), "application/xml", "jff"
    elif fmt == "dot":
        text, mime, ext = render.to_dot(m), "text/vnd.graphviz", "dot"
    elif fmt == "svg":
        text, mime, ext = render.to_svg(m, str(d.get("theme", "light"))), "image/svg+xml", "svg"
    else:
        raise MachineError("format must be json, jff, dot or svg.")
    return jsonify({"text": text, "mime": mime, "filename": f"{_slug(m.name)}.{ext}"})


@app.post("/api/report")
def report_route():
    d = _body()
    m = _machine(d.get("machine"))
    inputs = [str(x) for x in d.get("inputs", [])][:20]
    return jsonify({"html": report.build_report(m, inputs), "filename": f"{_slug(m.name)}_report.html"})


def _slug(name: str) -> str:
    s = "".join(c if c.isalnum() else "_" for c in name).strip("_")
    return (s or "machine")[:60]


# --------------------------------------------------------------- FA toolkit
def _fa(d: Any) -> fa.FA:
    if not isinstance(d, dict):
        raise MachineError("'fa' must be an object.")
    f = fa.FA.from_dict(d)
    if len(f.states) > MAX_STATES:
        raise MachineError(f"Too many states (limit {MAX_STATES}).")
    if f.start not in f.states:
        raise MachineError("Start state is not a declared state.")
    return f


@app.post("/api/fa/regex")
def fa_regex():
    d = _body()
    regex = str(d.get("regex", ""))
    if len(regex) > 200:
        raise MachineError("Regular expression too long (limit 200 characters).")
    p = fa.pipeline(regex)
    tests = []
    for w in [str(x) for x in d.get("words", [])][:30]:
        w2 = "" if w in ("ε", "") else w
        try:
            tests.append({"word": w or "ε", "accepted": fa.accepts(p["min"], w2)["accepted"],
                          "nfa_accepted": fa.accepts(p["nfa"], w2)["accepted"]})
        except MachineError as exc:
            tests.append({"word": w or "ε", "error": str(exc)})
    return jsonify({"nfa": p["nfa"].to_dict(), "dfa": p["dfa"].to_dict(), "min": p["min"].to_dict(),
                    "table": p["table"], "rounds": p["rounds"], "tests": tests})


@app.post("/api/fa/nfa2dfa")
def fa_nfa2dfa():
    f = _fa(_body().get("fa"))
    r = fa.nfa_to_dfa(f)
    return jsonify({"dfa": r["dfa"].to_dict(), "table": r["table"]})


@app.post("/api/fa/minimize")
def fa_minimize():
    f = _fa(_body().get("fa"))
    r = fa.minimize_dfa(f)
    return jsonify({"dfa": r["dfa"].to_dict(), "rounds": r["rounds"], "removed": r["removed"]})


@app.post("/api/fa/accepts")
def fa_accepts():
    d = _body()
    f = _fa(d.get("fa"))
    word = str(d.get("word", ""))
    return jsonify(fa.accepts(f, "" if word == "ε" else word))


# --------------------------------------------------------------------- quiz
@app.post("/api/quiz/new")
def quiz_new():
    d = _body()
    kind = str(d.get("type", "trace"))
    diff = str(d.get("difficulty", "easy"))
    seed = d.get("seed")
    q = quiz.make_question(kind, diff, int(seed) if isinstance(seed, int) else None)
    return jsonify({"question": q})


@app.post("/api/quiz/check")
def quiz_check():
    d = _body()
    q = d.get("question")
    if not isinstance(q, dict) or "machine" not in q or q.get("type") not in quiz.KINDS:
        raise MachineError("Invalid question.")
    _machine(q["machine"])
    return jsonify(quiz.check_answer(q, str(d.get("answer", ""))))


# ------------------------------------------------------------ static (local)
@app.get("/")
def index():
    return send_from_directory(PUBLIC, "index.html")


@app.get("/<path:path>")
def static_files(path: str):
    if path.startswith("api/"):
        return jsonify({"error": "Unknown endpoint or wrong HTTP method."}), 404
    full = os.path.normpath(os.path.join(PUBLIC, path))
    if not full.startswith(PUBLIC) or not os.path.isfile(full):
        return send_from_directory(PUBLIC, "index.html")
    return send_from_directory(PUBLIC, path)


@app.after_request
def _headers(resp: Response):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


if __name__ == "__main__":  # pragma: no cover
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), debug=False)
