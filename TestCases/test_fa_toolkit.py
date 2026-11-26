"""T59–T68: regex → NFA → DFA → minimal DFA (supporting toolkit)."""
import itertools
import re

import pytest

from automata.fa import (FA, accepts, complete_dfa, dfa_equivalent, minimize_dfa, nfa_to_dfa, pipeline, regex_to_nfa)
from automata.models import MachineError

REGEXES = ["(a|b)*abb", "a*b*", "(ab)+", "a?b", "(a|b)*", "a(b|c)*d", "(aa|b)*", "ε", "(a|ε)b"]


def words(alpha, n):
    for k in range(n + 1):
        for w in itertools.product(alpha, repeat=k):
            yield "".join(w)


def to_py(rx):
    return rx.replace("ε", "")


@pytest.mark.parametrize("rx", REGEXES)
def test_t59_pipeline_agrees_with_python_re(rx):
    p = pipeline(rx)
    alpha = sorted(set(c for c in rx if c.isalpha() and c != "ε") | {"a"})
    pyre = re.compile(to_py(rx))
    for w in words(alpha, 6):
        if any(c not in p["nfa"].alphabet for c in w):          # outside the machine's alphabet: tested in T67
            continue
        want = bool(pyre.fullmatch(w))
        assert accepts(p["nfa"], w)["accepted"] == want, (rx, w, "nfa")
        assert accepts(p["dfa"], w)["accepted"] == want, (rx, w, "dfa")
        assert accepts(p["min"], w)["accepted"] == want, (rx, w, "min")


def test_t60_known_state_counts():
    p = pipeline("(a|b)*abb")
    assert len(p["dfa"].states) == 5 and len(p["min"].states) == 4        # textbook result


def test_t61_dfa_has_no_epsilon_and_is_deterministic():
    p = pipeline("(a|b)*abb")
    assert all(sym != "ε" for (_, sym) in p["dfa"].trans)
    assert all(len(v) == 1 for v in p["dfa"].trans.values())


def test_t62_minimal_is_not_larger_and_equivalent():
    for rx in REGEXES:
        p = pipeline(rx)
        assert len(p["min"].states) <= len(complete_dfa(p["dfa"]).states)
        assert dfa_equivalent(p["dfa"], p["min"])["equivalent"]


def test_t63_dfa_equivalence_counterexample():
    r = dfa_equivalent(pipeline("a*b")["min"], pipeline("a+b")["min"])
    assert not r["equivalent"] and r["word"] == "b"
    assert dfa_equivalent(pipeline("(a|b)*")["min"], pipeline("(a*b*)*")["min"])["equivalent"]


def test_t64_handwritten_nfa_to_dfa():
    nfa = FA("nfa", "ends in 01", ["p", "q", "r"], ["0", "1"], "p", ["r"])
    for s, a, t in [("p", "0", "p"), ("p", "1", "p"), ("p", "0", "q"), ("q", "1", "r")]:
        nfa.add(s, a, t)
    res = nfa_to_dfa(nfa)
    for w in words("01", 7):
        assert accepts(res["dfa"], w)["accepted"] == w.endswith("01")
    assert len(res["table"]) == len(res["dfa"].states)


def test_t65_epsilon_closure_chain():
    nfa = FA("enfa", "chain", ["a", "b", "c"], ["x"], "a", ["c"])
    nfa.add("a", "ε", "b"); nfa.add("b", "ε", "c")
    assert accepts(nfa, "")["accepted"]


def test_t66_malformed_regex_rejected():
    for bad in ["", "(", ")", "*a", "a**b)", "a||", "a|*", "(a", "a$b"]:
        if bad in ("a||",):          # empty branches are legal (a|ε|ε)
            regex_to_nfa(bad)
            continue
        with pytest.raises(MachineError):
            regex_to_nfa(bad)


def test_t67_symbol_outside_alphabet_is_an_error():
    with pytest.raises(MachineError):
        accepts(pipeline("ab")["min"], "abz")


def test_t68_minimise_dfa_with_unreachable_state():
    d = FA("dfa", "x", ["s", "t", "u"], ["a"], "s", ["t"])
    d.add("s", "a", "t"); d.add("t", "a", "t"); d.add("u", "a", "s")
    r = minimize_dfa(d)
    assert r["removed"] == ["u"] and len(r["dfa"].states) == 2
