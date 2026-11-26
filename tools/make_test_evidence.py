"""Generate the test-evidence tables used in the report (Expected vs Actual, live from the engine).

Writes  TestCases/test_evidence.csv  and  TestCases/test_evidence.md ,
and runs the full pytest suite to record the totals.

Usage:  python tools/make_test_evidence.py
"""
import csv
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "SourceCode"))

from automata.convert import mealy_to_moore, moore_to_mealy  # noqa: E402
from automata.equivalence import check_equivalence  # noqa: E402
from automata.examples import get_example  # noqa: E402
from automata.fa import accepts, pipeline  # noqa: E402
from automata.generators import sequence_detector  # noqa: E402
from automata.logic import synthesize, verify_equations  # noqa: E402
from automata.minimize import minimize  # noqa: E402
from automata.models import Machine  # noqa: E402
from automata.simulate import simulate  # noqa: E402
from automata.validate import validate  # noqa: E402


def out_of(m, text, policy="strict"):
    r = simulate(m, text, policy)
    return ("ERROR:" + r.error["type"]) if r.error else (r.output_string or "ε")


def incomplete():
    return Machine.from_dict({"kind": "mealy", "states": ["A", "B"], "input_alphabet": ["0", "1"], "output_alphabet": ["x", "y"],
                              "start": "A", "transitions": [{"from": "A", "input": "0", "to": "B", "output": "x"},
                                                             {"from": "B", "input": "0", "to": "A", "output": "y"}]})


seq = get_example("mealy-seq101")
cases = []  # (id, feature, machine/input description, expected, actual)


def add(feature, desc, expected, actual):
    cases.append((f"T{len(cases) + 1:02d}", feature, desc, str(expected), str(actual)))


add("Mealy simulation", "101-detector, input 1010101", "0010101", out_of(seq, "1010101"))
add("Mealy simulation", "101-detector, input 1100 (no match)", "0000", out_of(seq, "1100"))
add("Mealy simulation (ε)", "101-detector, empty input", "ε", out_of(seq, ""))
add("Moore simulation (ε)", "Traffic light, empty input (start output only)", "RED", out_of(get_example("moore-traffic-light"), ""))
add("Moore simulation", "Traffic light, input t t t e t", "RED GREEN YELLOW RED FLASH RED", out_of(get_example("moore-traffic-light"), "t t t e t"))
add("Output length", "Mealy, n = 4 inputs → outputs", 4, len(simulate(seq, "1011").outputs))
add("Output length", "Moore, n = 4 inputs → outputs", 5, len(simulate(get_example("moore-seq1011"), "1011").outputs))
add("Alphabet validation", "101-detector, input 10x1", "ERROR:unknown_symbol", out_of(seq, "10x1"))
add("Missing transition (strict)", "Incomplete machine, input 01", "ERROR:missing_transition", out_of(incomplete(), "01"))
add("Missing transition (trap)", "Incomplete machine, input 0110, trap policy", "x ⊥ ⊥ ⊥", " ".join(simulate(incomplete(), "0110", "trap").outputs))
add("Multi-symbol input", "Serial adder 3+5=8 (LSB first: 11 10 01 00)", "0001", out_of(get_example("mealy-serial-adder"), "11 10 01 00"))
add("Vending machine", "5 5 10 10 5 (price 15)", "N N DC N D", " ".join(simulate(get_example("mealy-vending"), "5 5 10 10 5").outputs))
mo = mealy_to_moore(seq)
add("Mealy → Moore", "101-detector: reachable Moore states", 4, len(mo.states))
add("Mealy → Moore", "Moore output = initial output + Mealy output (1010101)", "0" + out_of(seq, "1010101"), out_of(mo, "1010101"))
add("Moore → Mealy", "Traffic light t t t e t: Mealy output = Moore output minus first symbol", "GREEN YELLOW RED FLASH RED",
    " ".join(simulate(moore_to_mealy(get_example("moore-traffic-light")), "t t t e t").outputs))
add("Equivalence", "Mealy vending ≡ its Moore conversion", "equivalent", "equivalent" if check_equivalence(get_example("mealy-vending"), mealy_to_moore(get_example("mealy-vending")))["equivalent"] else "different")
cex = check_equivalence(sequence_detector("101", True, "mealy"), sequence_detector("101", False, "mealy"))["counterexample"]
add("Equivalence (counterexample)", "overlapping vs non-overlapping 101 detector: shortest distinguishing input", "10101", cex["input_string"])
red = get_example("mealy-redundant")
res = minimize(red)
add("Minimisation", "Redundant demo (5 states, q1≡q2, q4 unreachable) → states", 3, res["after"])
add("Minimisation", "Minimal machine equivalent to original", "equivalent", "equivalent" if check_equivalence(red, res["machine"])["equivalent"] else "different")
add("Validation", "Redundant demo: warnings raised", "W_UNREACHABLE, I_MINIMIZABLE", ", ".join(i["code"] for i in validate(red)))
add("Validation", "Duplicate transition (nondeterminism)", "E_NONDETERMINISTIC", [i["code"] for i in validate(Machine.from_dict({"kind": "mealy", "states": ["A"], "input_alphabet": ["0"], "output_alphabet": ["x", "y"], "start": "A", "transitions": [{"from": "A", "input": "0", "to": "A", "output": "x"}, {"from": "A", "input": "0", "to": "A", "output": "y"}]})) if i["level"] == "error"][0])
s = synthesize(seq)
add("Digital logic", "101-detector: equations reproduce the state table", "verified", "verified" if not verify_equations(seq, s) else "MISMATCH")
add("Digital logic", "101-detector: D0 equation", "X0", s["equations"]["D0"]["expr"])
p = pipeline("(a|b)*abb")
add("Regex → DFA", "(a|b)*abb: DFA states / minimal DFA states", "5 / 4", f"{len(p['dfa'].states)} / {len(p['min'].states)}")
add("Regex acceptance", "(a|b)*abb accepts aabb, rejects abab", "accept, reject", ", ".join("accept" if accepts(p["min"], w)["accepted"] else "reject" for w in ("aabb", "abab")))
add("Sequence detector", "1011 (Moore, overlapping): matches in 1011011", 2, simulate(sequence_detector("1011", True, "moore"), "1011011").outputs[1:].count("1"))


def pytest_totals():
    r = subprocess.run([sys.executable, "-m", "pytest", os.path.join(ROOT, "TestCases"), "-q", "-p", "no:cacheprovider"],
                       capture_output=True, text=True, cwd=ROOT)
    m = re.search(r"(\d+) passed", r.stdout)
    f = re.search(r"(\d+) failed", r.stdout)
    return int(m.group(1)) if m else 0, int(f.group(1)) if f else 0


if __name__ == "__main__":
    rows = [(i, f, d, e, a, "Pass" if e == a else "Fail") for i, f, d, e, a in cases]
    passed, failed = pytest_totals()
    with open(os.path.join(ROOT, "TestCases", "test_evidence.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Test ID", "Feature", "Machine / input", "Expected", "Actual", "Status"])
        w.writerows(rows)
    with open(os.path.join(ROOT, "TestCases", "test_evidence.md"), "w", encoding="utf-8") as fh:
        fh.write("# Test evidence (generated by tools/make_test_evidence.py)\n\n")
        fh.write(f"Automated suite: **{passed} passed, {failed} failed** (`pytest TestCases`).\n\n")
        fh.write("| Test ID | Feature | Machine / input | Expected | Actual | Status |\n|---|---|---|---|---|---|\n")
        for r in rows:
            fh.write("| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |\n")
    json.dump({"passed": passed, "failed": failed, "cases": [list(r) for r in rows]},
              open(os.path.join(ROOT, "TestCases", "test_evidence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bad = [r for r in rows if r[-1] != "Pass"]
    print(f"{len(rows)} scenario checks, {len(bad)} failing; pytest: {passed} passed, {failed} failed")
    for r in bad:
        print("FAIL", r)
