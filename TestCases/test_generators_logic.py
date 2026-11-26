"""T49–T58: sequence-detector generator and digital-logic synthesis."""
import itertools
import random

import pytest

from automata.examples import EXAMPLES, get_example
from automata.generators import count_matches, sequence_detector
from automata.logic import quine_mccluskey, synthesize, verify_equations
from automata.models import MachineError
from automata.simulate import simulate


@pytest.mark.parametrize("pattern", ["1", "101", "1011", "110", "0110", "11", "10101"])
@pytest.mark.parametrize("overlap", [True, False])
@pytest.mark.parametrize("kind", ["mealy", "moore"])
def test_t49_detectors_match_reference_counter(pattern, overlap, kind):
    m = sequence_detector(pattern, overlap, kind)
    rng = random.Random(7)
    for _ in range(60):
        text = "".join(rng.choice("01") for _ in range(rng.randint(0, 25)))
        outs = simulate(m, text).outputs
        if kind == "moore":
            outs = outs[1:]
        assert outs.count("1") == count_matches(text, pattern, overlap), (text, pattern, overlap)


def test_t50_exhaustive_for_one_pattern():
    m = sequence_detector("1011", True, "mealy")
    for bits in itertools.product("01", repeat=10):
        text = "".join(bits)
        assert simulate(m, text).outputs.count("1") == count_matches(text, "1011", True)


def test_t51_state_counts_and_errors():
    assert len(sequence_detector("1011", True, "mealy").states) == 4
    assert len(sequence_detector("1011", True, "moore").states) == 5
    with pytest.raises(MachineError):
        sequence_detector("")
    with pytest.raises(MachineError):
        sequence_detector("10a1", alphabet="01")          # symbol outside the explicit alphabet
    with pytest.raises(MachineError):
        sequence_detector("101", kind="turing")


def test_t52_non_binary_alphabet():
    m = sequence_detector("abca", True, "mealy", "abc")
    assert simulate(m, "abcabca").outputs.count("1") == 2


def test_t53_quine_mccluskey_known_function():
    # f(a,b,c) = Σm(0,1,2,5,6,7) -> classic cyclic function, 3 terms needed
    cover = quine_mccluskey({0, 1, 2, 5, 6, 7}, set(), 3)
    covered = {m for m in range(8) if any(all(c == "-" or c == b for c, b in zip(imp, format(m, "03b"))) for imp in cover)}
    assert covered == {0, 1, 2, 5, 6, 7} and len(cover) == 3


def test_t54_quine_mccluskey_dont_cares_and_constants():
    assert quine_mccluskey(set(), {1}, 2) == []
    assert quine_mccluskey({0, 1}, {2, 3}, 2) == ["--"]
    assert quine_mccluskey({1, 3}, {0}, 2) == ["-1"]          # f = b


@pytest.mark.parametrize("key", list(EXAMPLES))
@pytest.mark.parametrize("enc", ["binary", "gray"])
def test_t55_equations_reproduce_the_state_table(key, enc):
    m = get_example(key)
    s = synthesize(m, enc)
    assert verify_equations(m, s) == []


def test_t56_known_equations_for_detector():
    s = synthesize(get_example("mealy-seq101"))
    assert s["equations"]["D0"]["expr"] == "X0"
    assert s["state_codes"] == {"S0": "00", "S1": "01", "S2": "10"}
    assert s["flip_flops"] == 2


def test_t57_gray_codes_are_unique_and_adjacent():
    s = synthesize(get_example("moore-seq1011"), "gray")
    codes = list(s["state_codes"].values())
    assert len(set(codes)) == len(codes)
    ints = [int(c, 2) for c in codes]
    assert all(bin(a ^ b).count("1") == 1 for a, b in zip(ints, ints[1:]))


def test_t58_logic_rejects_bad_input():
    with pytest.raises(MachineError):
        synthesize(get_example("mealy-seq101"), "hex")
    m = get_example("mealy-seq101")
    m.delta[("S0", "0")] = "GHOST"
    with pytest.raises(MachineError):
        synthesize(m)
