"""T13–T20: Mealy ⇄ Moore conversion (correctness proven by exhaustive and random testing)."""
import pytest

from automata.convert import conversion_table, mealy_to_moore, moore_to_mealy
from automata.equivalence import check_equivalence
from automata.examples import EXAMPLES, get_example
from automata.models import MachineError
from automata.simulate import simulate
from conftest import all_words, mealy_view


def test_t13_mealy_to_moore_state_count_for_detector():
    moore = mealy_to_moore(get_example("mealy-seq101"))
    assert moore.is_moore and len(moore.states) == 4          # S0[0], S1[0], S2[0], S1[1]
    assert moore.start == "S0[0]"


def test_t14_moore_output_is_initial_output_plus_mealy_output():
    mealy = get_example("mealy-vending")
    moore = mealy_to_moore(mealy, "N")
    for w in all_words(mealy.input_alphabet, 6):
        a = simulate(mealy, w).outputs
        b = simulate(moore, w).outputs
        assert b == ["N"] + a, w


def test_t15_moore_to_mealy_drops_initial_output():
    moore = get_example("moore-traffic-light")
    mealy = moore_to_mealy(moore)
    for w in all_words(moore.input_alphabet, 6):
        assert simulate(mealy, w).outputs == simulate(moore, w).outputs[1:]


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_t16_round_trip_every_example(key):
    m = get_example(key)
    if m.is_mealy:
        there = mealy_to_moore(m)
        back = moore_to_mealy(there)
    else:
        there = moore_to_mealy(m)
        back = mealy_to_moore(there, m.moore_out[m.start])
    assert check_equivalence(m, there)["equivalent"]
    assert check_equivalence(m, back)["equivalent"]


def test_t17_random_machines_conversion_preserves_behaviour(random_machines):
    for m in random_machines:
        other = mealy_to_moore(m) if m.is_mealy else moore_to_mealy(m)
        for w in all_words(m.input_alphabet, 5):
            assert mealy_view(m, w) == mealy_view(other, w)


def test_t18_initial_output_choice_changes_only_first_symbol():
    m = get_example("mealy-parity")
    a, b = mealy_to_moore(m, "0"), mealy_to_moore(m, "1")
    ra, rb = simulate(a, "1101").outputs, simulate(b, "1101").outputs
    assert ra[0] == "0" and rb[0] == "1" and ra[1:] == rb[1:]


def test_t19_conversion_keeps_missing_transitions_missing():
    from test_simulation import _incomplete
    moore = mealy_to_moore(_incomplete())
    assert not any(a == "1" for (_, a) in moore.delta)


def test_t20_wrong_kind_rejected_and_table_explains():
    with pytest.raises(MachineError):
        mealy_to_moore(get_example("moore-turnstile"))
    with pytest.raises(MachineError):
        moore_to_mealy(get_example("mealy-seq101"))
    m = get_example("mealy-seq101")
    rows = conversion_table(m, mealy_to_moore(m))
    assert {r["source"]: len(r["result"]) for r in rows} == {"S0": 1, "S1": 2, "S2": 1}
