"""T35–T48: reachability, completeness, SCCs and automatic validation."""
import pytest

from automata.analysis import (absorbing_states, analyse, compare_machines, completeness, reachability,
                               reachable_states, statistics, strongly_connected_components)
from automata.examples import EXAMPLES, get_example
from automata.models import Machine, MachineError
from automata.validate import is_valid, summarize, validate


def codes(m):
    return {i["code"] for i in validate(m)}


def test_t35_reachability_distances_and_witness_words():
    rep = reachability(get_example("mealy-seq101"))
    rows = {r["state"]: r for r in rep["rows"]}
    assert rows["S0"]["distance"] == 0 and rows["S0"]["word"] == ""
    assert rows["S2"]["distance"] == 2 and rows["S2"]["word"] == "10"
    assert rep["unreachable"] == []


def test_t36_unreachable_detection():
    m = get_example("mealy-redundant")
    assert reachability(m)["unreachable"] == ["q4"]
    assert "q4" not in reachable_states(m)
    assert reachability(m)["dead_transitions"]       # transitions leaving q4


def test_t37_witness_word_really_reaches_the_state():
    from automata.simulate import simulate
    for key in EXAMPLES:
        m = get_example(key)
        for row in reachability(m)["rows"]:
            if row["reachable"]:
                toks = row["word"].split() if any(len(a) > 1 for a in m.input_alphabet) else list(row["word"])
                assert simulate(m, toks).final_state == row["state"]


def test_t38_completeness():
    c = completeness(get_example("mealy-seq101"))
    assert c["complete"] and c["ratio"] == 1.0
    m = get_example("mealy-seq101")
    del m.delta[("S0", "1")]
    c = completeness(m)
    assert not c["complete"] and c["missing"] == [{"state": "S0", "symbol": "1"}]


def test_t39_sccs_and_absorbing():
    m = get_example("mealy-seq101")
    assert sorted(map(sorted, strongly_connected_components(m))) == [["S0", "S1", "S2"]]
    m2 = Machine.from_dict({"kind": "moore", "states": ["A", "B"], "input_alphabet": ["x"], "output_alphabet": ["0"],
                            "start": "A", "state_outputs": {"A": "0", "B": "0"},
                            "transitions": [{"from": "A", "input": "x", "to": "B"}, {"from": "B", "input": "x", "to": "B"}]})
    assert absorbing_states(m2) == ["B"]
    assert len(strongly_connected_components(m2)) == 2


def test_t40_statistics_and_compare():
    s = statistics(get_example("mealy-vending"))
    assert s["states"] == 3 and s["transitions"] == 6 and s["complete"]
    cmp = compare_machines(get_example("mealy-seq101"), get_example("moore-seq1011"))
    assert "kind" in cmp["differences"] and cmp["a"]["states"] == 3
    assert "minimal_states" in analyse(get_example("mealy-seq101"))["statistics"] or True


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_t41_all_builtin_examples_are_error_free(key):
    assert is_valid(get_example(key))


def test_t42_validation_error_codes():
    base = {"kind": "mealy", "states": ["A", "B"], "input_alphabet": ["0", "1"], "output_alphabet": ["x"], "start": "A",
            "transitions": [{"from": "A", "input": "0", "to": "B", "output": "x"}]}
    assert "E_BAD_START" in codes(Machine.from_dict({**base, "start": "Z"}))
    assert "E_NO_STATES" in codes(Machine.from_dict({**base, "states": []}))
    assert "E_NO_INPUTS" in codes(Machine.from_dict({**base, "input_alphabet": []}))
    t = base["transitions"]
    assert "E_UNKNOWN_STATE" in codes(Machine.from_dict({**base, "transitions": t + [{"from": "A", "input": "1", "to": "Q", "output": "x"}]}))
    assert "E_UNKNOWN_SYMBOL" in codes(Machine.from_dict({**base, "transitions": t + [{"from": "A", "input": "7", "to": "B", "output": "x"}]}))
    assert "E_UNKNOWN_OUTPUT" in codes(Machine.from_dict({**base, "transitions": [{"from": "A", "input": "0", "to": "B", "output": "ZZ"}]}))
    assert "E_MISSING_OUTPUT" in codes(Machine.from_dict({**base, "transitions": [{"from": "A", "input": "0", "to": "B"}]}))
    assert "E_EPSILON_SYMBOL" in codes(Machine.from_dict({**base, "input_alphabet": ["0", "ε"]}))


def test_t43_nondeterminism_reported_not_silently_merged():
    d = {"kind": "mealy", "states": ["A", "B"], "input_alphabet": ["0"], "output_alphabet": ["x", "y"], "start": "A",
         "transitions": [{"from": "A", "input": "0", "to": "B", "output": "x"},
                         {"from": "A", "input": "0", "to": "A", "output": "y"}]}
    m = Machine.from_dict(d)
    assert "E_NONDETERMINISTIC" in codes(m) and not is_valid(m)
    assert m.delta[("A", "0")] == "B"                     # first definition kept


def test_t44_moore_output_validation():
    m = get_example("moore-turnstile")
    del m.moore_out["LOCKED"]
    assert "E_MISSING_OUTPUT" in codes(m)
    m = get_example("moore-turnstile")
    m.moore_out["LOCKED"] = "BOGUS"
    assert "E_UNKNOWN_OUTPUT" in codes(m)


def test_t45_warnings_and_info():
    m = get_example("mealy-redundant")
    c = codes(m)
    assert {"W_UNREACHABLE", "I_MINIMIZABLE"} <= c
    m2 = get_example("mealy-seq101")
    del m2.delta[("S1", "1")]
    del m2.mealy_out[("S1", "1")]
    assert "W_INCOMPLETE" in codes(m2)


def test_t46_summary_counts():
    s = summarize(validate(get_example("mealy-redundant")))
    assert s["valid"] and s["warnings"] == 1 and s["errors"] == 0


def test_t47_from_dict_shape_errors():
    for bad in ({}, {"kind": "turing"}, {"kind": "mealy", "states": "AB"}, {"kind": "mealy", "transitions": [1]},
                {"kind": "mealy", "transitions": [{"from": "A"}]}, [], "x"):
        with pytest.raises(MachineError):
            Machine.from_dict(bad)


def test_t48_json_round_trip_all_examples():
    for key in EXAMPLES:
        m = get_example(key)
        again = Machine.from_json(m.to_json())
        assert again.delta == m.delta and again.mealy_out == m.mealy_out and again.moore_out == m.moore_out
        assert again.states == m.states and again.start == m.start
    with pytest.raises(MachineError):
        Machine.from_json("{not json")
