"""T01–T12: simulation behaviour, output conventions, input validation, ε input."""
import pytest

from automata.examples import get_example
from automata.models import Machine, MachineError, tokenize_input
from automata.simulate import run_batch, simulate


# ---- T01/T02: accepted-style and rejected-style runs (Mealy detector)
def test_t01_mealy_detector_finds_all_overlapping_matches():
    r = simulate(get_example("mealy-seq101"), "1010101")
    assert r.output_string == "0010101"
    assert r.final_state == "S1" and r.completed


def test_t02_mealy_detector_no_match():
    assert simulate(get_example("mealy-seq101"), "1100").output_string == "0000"


# ---- T03: output-length convention (n for Mealy, n+1 for Moore)
@pytest.mark.parametrize("word", ["", "1", "1011", "101101101"])
def test_t03_output_length_convention(word):
    mealy, moore = get_example("mealy-seq101"), get_example("moore-seq1011")
    assert len(simulate(mealy, word).outputs) == len(word)
    assert len(simulate(moore, word).outputs) == len(word) + 1


# ---- T04: ε (empty) input
def test_t04_empty_input_mealy_has_no_output():
    r = simulate(get_example("mealy-seq101"), "")
    assert r.outputs == [] and r.final_state == "S0" and r.completed


@pytest.mark.parametrize("text", ["", "ε", "eps", "epsilon", "  "])
def test_t04b_epsilon_aliases(text):
    assert tokenize_input(get_example("mealy-seq101"), text) == []


def test_t04c_empty_input_moore_emits_initial_output():
    r = simulate(get_example("moore-traffic-light"), "")
    assert r.outputs == ["RED"] and r.steps[0].index == 0


# ---- T05: unknown symbol is always an error (alphabet validation)
@pytest.mark.parametrize("policy", ["strict", "trap"])
def test_t05_unknown_symbol(policy):
    r = simulate(get_example("mealy-seq101"), "10x1", policy)
    assert not r.completed and r.error["type"] == "unknown_symbol"
    assert r.error["step"] == 3 and r.error["symbol"] == "x"
    assert [s.output for s in r.steps] == ["0", "0"]          # partial trace kept


# ---- T06/T07: missing transitions – strict vs trap policy
def _incomplete():
    m = Machine.from_dict({
        "kind": "mealy", "states": ["A", "B"], "input_alphabet": ["0", "1"], "output_alphabet": ["x", "y"],
        "start": "A", "transitions": [{"from": "A", "input": "0", "to": "B", "output": "x"},
                                       {"from": "B", "input": "0", "to": "A", "output": "y"}]})
    return m


def test_t06_missing_transition_strict_reports_error():
    r = simulate(_incomplete(), "01")
    assert not r.completed and r.error["type"] == "missing_transition"
    assert r.error["state"] == "B" and r.error["symbol"] == "1"
    assert r.outputs == ["x"]


def test_t07_missing_transition_trap_policy_absorbs():
    r = simulate(_incomplete(), "0110", "trap")
    assert r.completed and r.final_state == "⊥"
    assert r.outputs == ["x", "⊥", "⊥", "⊥"]


def test_t07b_no_silent_trap_in_strict_mode():
    assert simulate(_incomplete(), "1").error is not None


# ---- T08: multi-character symbols
def test_t08_multichar_tokens():
    m = get_example("mealy-serial-adder")
    assert tokenize_input(m, "11 10,01  00") == ["11", "10", "01", "00"]
    r = simulate(m, "11 10 01 00")             # 3 + 5 = 8, LSB first → 0001
    assert r.output_string == "0001"


def test_t08b_serial_adder_exhaustive_against_integers():
    m = get_example("mealy-serial-adder")
    for x in range(16):
        for y in range(16):
            toks = [f"{(x >> i) & 1}{(y >> i) & 1}" for i in range(5)]   # 5 bits so the carry fits
            out = simulate(m, toks).outputs
            assert sum(int(b) << i for i, b in enumerate(out)) == x + y


# ---- T09: other example machines behave as specified
def test_t09_complementers_and_parity():
    assert simulate(get_example("mealy-ones-complement"), "101100").output_string == "010011"
    assert simulate(get_example("mealy-twos-complement"), "01100").output_string == "01011"   # 6 -> 26 (5 bits, LSB first)
    m = get_example("mealy-twos-complement")
    for x in range(32):                       # independent check against integer arithmetic
        bits = [str((x >> i) & 1) for i in range(5)]
        got = sum(int(b) << i for i, b in enumerate(simulate(m, bits).outputs))
        assert got == (-x) % 32
    assert simulate(get_example("mealy-parity"), "1101").output_string == "1001"
    for n in range(64):                       # running parity = popcount(prefix) mod 2
        w = format(n, "06b")
        want = "".join(str(w[:i + 1].count("1") % 2) for i in range(6))
        assert simulate(get_example("mealy-parity"), w).output_string == want


def test_t09b_vending_machine():
    r = simulate(get_example("mealy-vending"), "5 5 10 10 5")
    assert r.outputs == ["N", "N", "DC", "N", "D"]      # 5+5+10 = 20 -> item + 5 change
    assert simulate(get_example("mealy-vending"), "10 10").outputs == ["N", "DC"]


def test_t09c_moore_machines():
    assert simulate(get_example("moore-traffic-light"), "t t t e t").outputs == ["RED", "GREEN", "YELLOW", "RED", "FLASH", "RED"]
    assert simulate(get_example("moore-mod3-counter"), "i i i i r i").outputs == ["0", "1", "2", "0", "1", "0", "1"]
    assert simulate(get_example("moore-digital-lock"), "1 2 3").outputs[-1] == "OPEN"
    assert simulate(get_example("moore-digital-lock"), "1 2 1 3").outputs[-1] == "LOCKED"


# ---- T10: definition errors raise, input errors are reported
def test_t10_bad_policy_and_start():
    m = get_example("mealy-seq101")
    with pytest.raises(MachineError):
        simulate(m, "1", "guess")
    m.start = "nope"
    with pytest.raises(MachineError):
        simulate(m, "1")


def test_t10b_moore_missing_output_reported():
    m = get_example("moore-turnstile")
    del m.moore_out["UNLOCKED"]
    r = simulate(m, "coin")
    assert r.error["type"] == "missing_output"


# ---- T11: batch runner
def test_t11_batch_runner():
    cases = [{"input": "101", "expected": "001"}, {"input": "1x", "expected": "ERROR"},
             {"input": "11", "expected": "01"}, {"input": "", "expected": ""}]
    res = run_batch(get_example("mealy-seq101"), cases)
    assert [r["status"] for r in res] == ["Pass", "Pass", "Fail", "Pass"]
    assert res[0]["id"] == "T01" and res[3]["input"] == "ε"


# ---- T12: simulation never mutates the machine
def test_t12_simulation_is_pure():
    m = get_example("mealy-vending")
    before = m.to_json()
    simulate(m, "5 10 5", "trap")
    assert m.to_json() == before
