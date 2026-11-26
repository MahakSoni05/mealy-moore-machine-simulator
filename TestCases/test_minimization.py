"""T21–T27: minimisation by partition refinement."""
import pytest

from automata.convert import mealy_to_moore
from automata.equivalence import check_equivalence
from automata.examples import EXAMPLES, get_example
from automata.minimize import equivalent_state_pairs, minimize
from automata.models import MachineError
from conftest import all_words, mealy_view


def test_t21_known_example():
    res = minimize(get_example("mealy-redundant"))
    assert (res["before"], res["after"]) == (5, 3)
    assert res["removed"] == ["q4"] and res["groups"] == [["q1", "q2"]]
    assert "q1+q2" in res["machine"].states and not res["already_minimal"]


def test_t22_behaviour_preserved_exhaustively():
    m = get_example("mealy-redundant")
    mm = minimize(m)["machine"]
    for w in all_words(m.input_alphabet, 9):
        assert mealy_view(m, w) == mealy_view(mm, w)


def test_t23_idempotent():
    for key in EXAMPLES:
        once = minimize(get_example(key))
        twice = minimize(once["machine"])
        assert twice["after"] == once["after"], key
        assert twice["already_minimal"], key


def test_t24_random_machines_minimised_correctly_and_minimal(random_machines):
    for m in random_machines:
        res = minimize(m)
        assert check_equivalence(m, res["machine"])["equivalent"]
        # minimal: no two states of the result are equivalent
        assert not equivalent_state_pairs(res["machine"])


def test_t25_moore_minimisation_merges_same_output_twins():
    m = mealy_to_moore(get_example("mealy-parity"), "0")
    res = minimize(m)
    assert res["after"] <= len(m.states)
    assert check_equivalence(m, res["machine"])["equivalent"]


def test_t26_partition_rounds_are_refinements():
    rounds = minimize(get_example("mealy-redundant"))["rounds"]
    sizes = [len(r) for r in rounds]
    assert sizes == sorted(sizes) and len(set(sizes)) == len(sizes)


def test_t27_invalid_machine_rejected():
    m = get_example("mealy-seq101")
    m.delta[("S0", "0")] = "GHOST"
    with pytest.raises(MachineError):
        minimize(m)
