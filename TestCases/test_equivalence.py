"""T28–T34: machine equivalence checker (product-automaton BFS)."""
from itertools import product

from automata.convert import mealy_to_moore, moore_to_mealy
from automata.equivalence import check_equivalence
from automata.examples import EXAMPLES, get_example
from automata.generators import sequence_detector
from automata.simulate import simulate
from conftest import all_words, mealy_view


def test_t28_machine_equals_itself():
    for key in EXAMPLES:
        r = check_equivalence(get_example(key), get_example(key))
        assert r["equivalent"] and r["counterexample"] is None


def test_t29_mealy_equals_its_moore_conversion():
    m = get_example("mealy-vending")
    assert check_equivalence(m, mealy_to_moore(m))["equivalent"]


def test_t30_overlapping_vs_nonoverlapping_detector_differ_with_shortest_counterexample():
    a = sequence_detector("101", True, "mealy")
    b = sequence_detector("101", False, "mealy")
    r = check_equivalence(a, b)
    assert not r["equivalent"]
    cex = r["counterexample"]
    assert cex["input_string"] == "10101"                        # first place they disagree
    ra, rb = simulate(a, cex["input"]).outputs, simulate(b, cex["input"]).outputs
    assert ra != rb and ra[:-1] == rb[:-1]
    # no shorter input distinguishes them
    for w in all_words("01", len(cex["input"]) - 1):
        assert simulate(a, w).outputs == simulate(b, w).outputs


def test_t31_mealy_and_moore_detectors_of_same_pattern_are_equivalent():
    assert check_equivalence(sequence_detector("1011", True, "mealy"), sequence_detector("1011", True, "moore"))["equivalent"]
    assert check_equivalence(sequence_detector("110", False, "mealy"), sequence_detector("110", False, "moore"))["equivalent"]


def test_t32_checker_agrees_with_brute_force_on_random_pairs(random_machines):
    pairs = list(zip(random_machines, random_machines[1:] + random_machines[:1]))
    for a, b in pairs:
        if a.input_alphabet != b.input_alphabet:
            continue
        r = check_equivalence(a, b)
        brute = all(mealy_view(a, w) == mealy_view(b, w) for w in all_words(a.input_alphabet, 8))
        assert r["equivalent"] == brute
        if not r["equivalent"]:
            w = r["counterexample"]["input"]
            if w:
                assert mealy_view(a, w) != mealy_view(b, w)


def test_t33_moore_initial_output_difference_detected():
    a = get_example("moore-turnstile")
    b = get_example("moore-turnstile")
    b.moore_out["LOCKED"] = "PASS"
    r = check_equivalence(a, get_example("moore-turnstile"))
    assert r["equivalent"]
    c = get_example("moore-mod3-counter")
    d = get_example("moore-mod3-counter")
    d.moore_out["C0"] = "9"
    d.output_alphabet.append("9")
    rr = check_equivalence(c, d)
    assert not rr["equivalent"]


def test_t34_undefined_vs_defined_transition_is_a_difference():
    from test_simulation import _incomplete
    a = _incomplete()
    b = _incomplete()
    b.delta[("B", "1")] = "A"
    b.mealy_out[("B", "1")] = "y"
    r = check_equivalence(a, b)
    assert not r["equivalent"] and "undefined" in r["reason"]
