"""T69–T84: HTTP API, import/export (JSON, JFLAP, DOT, SVG), report, quiz, security limits."""
import json

import pytest

from api.index import app
from automata.equivalence import check_equivalence
from automata.examples import EXAMPLES, get_example
from automata.jflap import from_jff, to_jff
from automata.models import Machine, MachineError
from automata.quiz import KINDS, check_answer, correct_answer, make_question
from automata.render import to_dot, to_svg
from automata.report import build_report


@pytest.fixture
def client():
    return app.test_client()


def post(client, path, body):
    r = client.post(path, json=body)
    return r.status_code, r.get_json()


M = get_example("mealy-seq101").to_dict()


def test_t69_health_examples_applications(client):
    assert client.get("/api/health").get_json()["status"] == "ok"
    ex = client.get("/api/examples").get_json()["examples"]
    assert len(ex) == len(EXAMPLES)
    one = client.get("/api/examples/moore-traffic-light").get_json()
    assert one["machine"]["kind"] == "moore" and one["demo_input"]
    assert client.get("/api/examples/nope").status_code == 404
    apps = client.get("/api/applications").get_json()["applications"]
    assert len(apps) >= 8 and all({"story", "why", "machine"} <= set(a) for a in apps)


def test_t70_simulate_endpoint(client):
    code, r = post(client, "/api/simulate", {"machine": M, "input": "1010101"})
    assert code == 200 and r["output_string"] == "0010101" and r["completed"]
    code, r = post(client, "/api/simulate", {"machine": M, "input": "1x"})
    assert code == 200 and r["error"]["type"] == "unknown_symbol"


def test_t71_simulate_compare_shows_n_vs_n_plus_1(client):
    code, r = post(client, "/api/simulate/compare", {"machine": M, "input": "1011"})
    assert code == 200 and len(r["a"]["outputs"]) == 4 and len(r["b"]["outputs"]) == 5


def test_t72_convert_minimize_equivalence_endpoints(client):
    code, r = post(client, "/api/convert", {"machine": M})
    assert code == 200 and r["equivalent"] and r["result"]["kind"] == "moore"
    code, r = post(client, "/api/minimize", {"machine": get_example("mealy-redundant").to_dict()})
    assert r["after"] == 3 and r["verified_equivalent"]
    code, r = post(client, "/api/equivalence", {"a": M, "b": get_example("mealy-parity").to_dict()})
    assert not r["equivalent"] and r["counterexample"]["input_string"]
    code, r = post(client, "/api/compare", {"a": M, "b": M})
    assert r["equivalence"]["equivalent"] and r["structure"]["differences"] == []


def test_t73_analyze_validate_logic_layout(client):
    assert post(client, "/api/analyze", {"machine": M})[1]["completeness"]["complete"]
    code, r = post(client, "/api/validate", {"machine": M})
    assert r["summary"]["valid"]
    code, r = post(client, "/api/logic", {"machine": M})
    assert r["verified"] and "D0" in r["equations"]
    code, r = post(client, "/api/layout", {"machine": M})
    assert set(r["positions"]) == {"S0", "S1", "S2"}


def test_t74_batch_csv(client):
    csv_text = "input,expected\n101,001\n1010101,0010101\n1x,ERROR\n11,99"
    code, r = post(client, "/api/batch", {"machine": M, "csv": csv_text})
    assert (r["passed"], r["total"]) == (3, 4)


def test_t75_detector_generator_endpoint(client):
    code, r = post(client, "/api/generate/detector", {"pattern": "1101", "overlapping": False, "kind": "moore"})
    assert code == 200 and r["machine"]["kind"] == "moore" and len(r["machine"]["states"]) == 5
    assert post(client, "/api/generate/detector", {"pattern": ""})[0] == 400
    assert post(client, "/api/generate/detector", {"pattern": "1" * 50})[0] == 400


def test_t76_fa_endpoints(client):
    code, r = post(client, "/api/fa/regex", {"regex": "(a|b)*abb", "words": ["abb", "ab", "ε"]})
    assert code == 200 and [t["accepted"] for t in r["tests"]] == [True, False, False]
    assert len(r["min"]["states"]) == 4
    assert post(client, "/api/fa/regex", {"regex": "(a"})[0] == 400
    code, r2 = post(client, "/api/fa/nfa2dfa", {"fa": r["nfa"]})
    assert code == 200 and r2["dfa"]["kind"] == "dfa"
    code, r3 = post(client, "/api/fa/minimize", {"fa": r["dfa"]})
    assert len(r3["dfa"]["states"]) == 4
    code, r4 = post(client, "/api/fa/accepts", {"fa": r["min"], "word": "aabb"})
    assert r4["accepted"] is True


def test_t77_quiz_endpoints_always_agree_with_engine(client):
    for kind in KINDS:
        for diff in ("easy", "medium", "hard"):
            code, r = post(client, "/api/quiz/new", {"type": kind, "difficulty": diff, "seed": 5})
            q = r["question"]
            right = correct_answer(q)
            assert post(client, "/api/quiz/check", {"question": q, "answer": right})[1]["correct"]
            assert not post(client, "/api/quiz/check", {"question": q, "answer": right + "9"})[1]["correct"]
    assert post(client, "/api/quiz/check", {"question": {"type": "x"}, "answer": "1"})[0] == 400


def test_t78_export_formats(client):
    for fmt, needle in (("json", '"kind"'), ("jff", "<structure>"), ("dot", "digraph"), ("svg", "<svg")):
        code, r = post(client, "/api/export", {"machine": M, "format": fmt})
        assert code == 200 and needle in r["text"] and r["filename"].endswith(fmt)
    assert post(client, "/api/export", {"machine": M, "format": "exe"})[0] == 400


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_t79_jflap_round_trip(key):
    m = get_example(key)
    back = from_jff(to_jff(m))
    assert back.kind == m.kind and back.start == m.start and set(back.states) == set(m.states)
    assert check_equivalence(m, back)["equivalent"]


def test_t80_jflap_rejects_bad_files():
    for bad in ("not xml", "<structure><type>fa</type><automaton/></structure>", "<structure><type>mealy</type></structure>",
                '<!DOCTYPE x [<!ENTITY a "b">]><structure/>'):
        with pytest.raises(MachineError):
            from_jff(bad)


def test_t81_svg_and_dot_for_all_examples():
    for key in EXAMPLES:
        m = get_example(key)
        svg = to_svg(m)
        assert svg.startswith("<svg") and svg.count("<circle") == len(m.states) and "</svg>" in svg
        assert to_svg(m, "dark", highlight_state=m.start).count("<circle") == len(m.states)
        assert to_dot(m).count("->") >= len(m.states)


def test_t82_machine_report_is_complete_html():
    html = build_report(get_example("moore-traffic-light"), ["t t e", "x"])
    for needle in ("Formal definition", "Transition table", "State diagram", "Validation", "Reachability", "Execution traces", "<svg"):
        assert needle in html
    assert "not in the input alphabet" in html                # the invalid trace is explained, not crashed
    assert "<script" not in html


def test_t83_report_escapes_html_in_names():
    m = get_example("mealy-seq101")
    m.name = "<script>alert(1)</script>"
    html = build_report(m)
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html


def test_t84_api_limits_and_errors(client):
    assert post(client, "/api/simulate", {"machine": "nope", "input": "1"})[0] == 400
    assert client.post("/api/simulate", data="not json", content_type="application/json").status_code == 400
    big = Machine.from_dict(M).to_dict()
    big["states"] = [f"s{i}" for i in range(61)]
    assert post(client, "/api/validate", {"machine": big})[0] == 400
    assert client.post("/api/simulate", data="x" * (1024 * 1024 + 10), content_type="application/json").status_code == 413
    assert client.get("/api/nope").status_code == 404
    assert client.get("/api/simulate").status_code in (404, 405)   # POST-only endpoint
    code, r = post(client, "/api/minimize", {"machine": {**M, "start": "ZZ"}})
    assert code == 400 and "error" in r
    code, r = post(client, "/api/simulate", {"machine": M, "input": "1" * 9000})
    assert code == 400
    h = client.get("/api/health").headers
    assert h["X-Content-Type-Options"] == "nosniff" and h["Cache-Control"] == "no-store"
