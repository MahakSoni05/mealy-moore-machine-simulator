"""Built-in example machines and the Real-World FSM Applications catalogue."""
from __future__ import annotations

from typing import Callable, Dict, List

from .generators import sequence_detector
from .models import MEALY, MOORE, Machine


def _mk(kind, name, states, sigma, delta_, start, outs=None, moore=None, alphabet_out=None) -> Machine:
    """Tiny helper: *delta_* maps ``(state, symbol) -> next`` or ``-> (next, output)`` for Mealy."""
    m = Machine(kind=kind, name=name, states=list(states), input_alphabet=list(sigma), start=start)
    for (s, a), v in delta_.items():
        if kind == MEALY:
            m.delta[(s, a)], m.mealy_out[(s, a)] = v
        else:
            m.delta[(s, a)] = v
    if kind == MOORE:
        m.moore_out = dict(moore)
    seen: List[str] = []
    vals = list(m.mealy_out.values()) if kind == MEALY else [m.moore_out[s] for s in states]
    for o in (alphabet_out or []) + vals:
        if o not in seen:
            seen.append(o)
    m.output_alphabet = seen
    return m


# ------------------------------------------------------------------ Mealy
def seq101() -> Machine:
    m = sequence_detector("101", overlapping=True, kind=MEALY)
    m.name = "Mealy sequence detector 101 (overlapping)"
    return m


def serial_adder() -> Machine:
    # input symbol = "xy" (one bit of each addend, LSB first); output = sum bit; state = carry
    d = {}
    for c in (0, 1):
        for x in (0, 1):
            for y in (0, 1):
                total = x + y + c
                d[(f"C{c}", f"{x}{y}")] = (f"C{total // 2}", str(total % 2))
    return _mk(MEALY, "Mealy serial binary adder (LSB first)", ["C0", "C1"], ["00", "01", "10", "11"], d, "C0")


def ones_complement() -> Machine:
    d = {("A", "0"): ("A", "1"), ("A", "1"): ("A", "0")}
    return _mk(MEALY, "Mealy 1's complementer", ["A"], ["0", "1"], d, "A")


def twos_complement() -> Machine:
    d = {("A", "0"): ("A", "0"), ("A", "1"): ("B", "1"),
         ("B", "0"): ("B", "1"), ("B", "1"): ("B", "0")}
    return _mk(MEALY, "Mealy 2's complementer (LSB first)", ["A", "B"], ["0", "1"], d, "A")


def parity_mealy() -> Machine:
    d = {("EVEN", "0"): ("EVEN", "0"), ("EVEN", "1"): ("ODD", "1"),
         ("ODD", "0"): ("ODD", "1"), ("ODD", "1"): ("EVEN", "0")}
    return _mk(MEALY, "Mealy running-parity checker", ["EVEN", "ODD"], ["0", "1"], d, "EVEN")


def vending() -> Machine:
    d = {("S0", "5"): ("S5", "N"), ("S0", "10"): ("S10", "N"),
         ("S5", "5"): ("S10", "N"), ("S5", "10"): ("S0", "D"),
         ("S10", "5"): ("S0", "D"), ("S10", "10"): ("S0", "DC")}
    return _mk(MEALY, "Mealy vending machine (price 15)", ["S0", "S5", "S10"], ["5", "10"], d, "S0",
               alphabet_out=["N", "D", "DC"])


def redundant_mealy() -> Machine:
    """Deliberately non-minimal machine (q1 ≡ q2, q4 unreachable) for the minimiser demo."""
    d = {("q0", "0"): ("q1", "0"), ("q0", "1"): ("q2", "0"),
         ("q1", "0"): ("q3", "1"), ("q1", "1"): ("q0", "0"),
         ("q2", "0"): ("q3", "1"), ("q2", "1"): ("q0", "0"),
         ("q3", "0"): ("q3", "0"), ("q3", "1"): ("q0", "1"),
         ("q4", "0"): ("q0", "0"), ("q4", "1"): ("q3", "1")}
    return _mk(MEALY, "Mealy redundant demo (minimisation)", ["q0", "q1", "q2", "q3", "q4"], ["0", "1"], d, "q0")


# ------------------------------------------------------------------ Moore
def seq1011_moore() -> Machine:
    m = sequence_detector("1011", overlapping=True, kind=MOORE)
    m.name = "Moore sequence detector 1011 (overlapping)"
    return m


def traffic_light() -> Machine:
    d = {("R", "t"): "G", ("G", "t"): "Y", ("Y", "t"): "R",
         ("R", "e"): "F", ("G", "e"): "F", ("Y", "e"): "F",
         ("F", "t"): "R", ("F", "e"): "F"}
    return _mk(MOORE, "Moore traffic-light controller", ["R", "G", "Y", "F"], ["t", "e"], d, "R",
               moore={"R": "RED", "G": "GREEN", "Y": "YELLOW", "F": "FLASH"},
               alphabet_out=["RED", "GREEN", "YELLOW", "FLASH"])


def mod3_counter() -> Machine:
    d = {("C0", "i"): "C1", ("C1", "i"): "C2", ("C2", "i"): "C0",
         ("C0", "r"): "C0", ("C1", "r"): "C0", ("C2", "r"): "C0"}
    return _mk(MOORE, "Moore modulo-3 counter", ["C0", "C1", "C2"], ["i", "r"], d, "C0",
               moore={"C0": "0", "C1": "1", "C2": "2"})


def turnstile() -> Machine:
    d = {("LOCKED", "coin"): "UNLOCKED", ("LOCKED", "push"): "LOCKED",
         ("UNLOCKED", "coin"): "UNLOCKED", ("UNLOCKED", "push"): "LOCKED"}
    return _mk(MOORE, "Moore turnstile", ["LOCKED", "UNLOCKED"], ["coin", "push"], d, "LOCKED",
               moore={"LOCKED": "BLOCK", "UNLOCKED": "PASS"})


def elevator() -> Machine:
    d = {("F1", "up"): "F2", ("F1", "down"): "F1", ("F2", "up"): "F3", ("F2", "down"): "F1",
         ("F3", "up"): "F3", ("F3", "down"): "F2"}
    return _mk(MOORE, "Moore 3-floor elevator display", ["F1", "F2", "F3"], ["up", "down"], d, "F1",
               moore={"F1": "1", "F2": "2", "F3": "3"})


def digital_lock() -> Machine:
    """Opens only after the code 1-2-3 (resets on any wrong key)."""
    d = {}
    for s, good in (("L0", "1"), ("L1", "2"), ("L2", "3")):
        for k in ("1", "2", "3"):
            d[(s, k)] = {"L0": "L1", "L1": "L2", "L2": "L3"}[s] if k == good else ("L1" if k == "1" else "L0")
    for k in ("1", "2", "3"):
        d[("L3", k)] = "L1" if k == "1" else "L0"
    return _mk(MOORE, "Moore digital code lock (1-2-3)", ["L0", "L1", "L2", "L3"], ["1", "2", "3"], d, "L0",
               moore={"L0": "LOCKED", "L1": "LOCKED", "L2": "LOCKED", "L3": "OPEN"},
               alphabet_out=["LOCKED", "OPEN"])


EXAMPLES: Dict[str, Callable[[], Machine]] = {
    "mealy-seq101": seq101,
    "mealy-serial-adder": serial_adder,
    "mealy-ones-complement": ones_complement,
    "mealy-twos-complement": twos_complement,
    "mealy-parity": parity_mealy,
    "mealy-vending": vending,
    "mealy-redundant": redundant_mealy,
    "moore-seq1011": seq1011_moore,
    "moore-traffic-light": traffic_light,
    "moore-mod3-counter": mod3_counter,
    "moore-turnstile": turnstile,
    "moore-elevator": elevator,
    "moore-digital-lock": digital_lock,
}

# suggested demo input for each example (used by the UI "Load" buttons and the docs)
DEMO_INPUT: Dict[str, str] = {
    "mealy-seq101": "1010101",
    "mealy-serial-adder": "11 10 01 00",
    "mealy-ones-complement": "101100",
    "mealy-twos-complement": "01100",
    "mealy-parity": "1101",
    "mealy-vending": "5 5 10 10 5",
    "mealy-redundant": "0010110",
    "moore-seq1011": "1011011",
    "moore-traffic-light": "t t t e t",
    "moore-mod3-counter": "i i i i r i",
    "moore-turnstile": "push coin push coin coin",
    "moore-elevator": "up up up down",
    "moore-digital-lock": "1 2 3 1",
}


def list_examples() -> List[dict]:
    out = []
    for key, fn in EXAMPLES.items():
        m = fn()
        out.append({"id": key, "name": m.name, "kind": m.kind, "states": len(m.states),
                    "transitions": len(m.delta), "demo_input": DEMO_INPUT.get(key, "")})
    return out


def get_example(key: str) -> Machine:
    if key not in EXAMPLES:
        raise KeyError(key)
    return EXAMPLES[key]()


# ------------------------------------------------- Real-world applications
APPLICATIONS: List[dict] = [
    {
        "id": "moore-traffic-light", "title": "Traffic-light controller", "domain": "Transport / embedded control",
        "kind": MOORE,
        "story": "A junction controller cycles RED → GREEN → YELLOW on every timer tick, and drops to a flashing state when an emergency signal arrives.",
        "inputs": "t = timer tick, e = emergency/fault signal", "outputs": "Lamp command shown on the signal head",
        "why": "The lamp shown depends only on the current phase, not on which event moved us there – a textbook Moore machine. Outputs are glitch-free because they change only with the state.",
    },
    {
        "id": "mealy-vending", "title": "Vending machine", "domain": "Consumer electronics",
        "kind": MEALY,
        "story": "Accepts 5 and 10 coins for a 15-unit item. The reaction (nothing / dispense / dispense + change) depends on the coin inserted and the money already stored.",
        "inputs": "5 or 10 = coin inserted", "outputs": "N = nothing, D = dispense, DC = dispense and return change",
        "why": "The output depends on state AND the current input, so the Mealy form needs only 3 states – a Moore version of the same behaviour needs more states.",
    },
    {
        "id": "moore-turnstile", "title": "Metro turnstile", "domain": "Access control",
        "kind": MOORE,
        "story": "A turnstile is LOCKED until a coin/token is inserted; after one push it locks again.",
        "inputs": "coin, push", "outputs": "BLOCK or PASS (the gate actuator)",
        "why": "The gate actuator is a pure function of the state, which is how many real controllers are implemented in hardware.",
    },
    {
        "id": "mealy-seq101", "title": "Pattern / preamble detection", "domain": "Digital communication",
        "kind": MEALY,
        "story": "Receivers watch a bit stream for a synchronisation pattern (here 101, overlapping) and raise a pulse the instant it completes.",
        "inputs": "serial bit stream", "outputs": "1 when the pattern has just been completed",
        "why": "A Mealy detector reacts in the same clock cycle the last bit arrives; the Moore version responds one cycle later and needs one more state.",
    },
    {
        "id": "mealy-serial-adder", "title": "Serial binary adder", "domain": "Computer arithmetic",
        "kind": MEALY,
        "story": "Adds two binary numbers one bit at a time (LSB first); the single memory element is the carry.",
        "inputs": "xy = one bit of each addend", "outputs": "sum bit", "why": "Only 2 states are needed because the sum bit depends on the current input pair and the carry – the carry is the machine's whole memory.",
    },
    {
        "id": "moore-elevator", "title": "Elevator floor controller", "domain": "Building automation",
        "kind": MOORE,
        "story": "Tracks the current floor on up/down requests and shows it on the display; it saturates at the top and bottom floors.",
        "inputs": "up, down", "outputs": "floor number on the display", "why": "A display must show a steady value between events, so the output is attached to the state (Moore).",
    },
    {
        "id": "moore-digital-lock", "title": "Digital code lock", "domain": "Security",
        "kind": MOORE,
        "story": "The lock opens only after the key sequence 1-2-3 is entered consecutively; any wrong key (or a key after opening) restarts the code.",
        "inputs": "keypad digits 1, 2, 3", "outputs": "LOCKED or OPEN", "why": "A prefix-matching FSM: each state remembers how much of the code has been entered correctly.",
    },
    {
        "id": "mealy-parity", "title": "Parity / error detection", "domain": "Networking",
        "kind": MEALY,
        "story": "Computes the running parity of a bit stream so a receiver can detect single-bit errors.",
        "inputs": "serial bits", "outputs": "current parity of the bits seen so far", "why": "Two states (even/odd) are enough because parity is a modulo-2 counter of ones.",
    },
    {
        "id": "moore-mod3-counter", "title": "Modulo-3 counter with reset", "domain": "Digital design",
        "kind": MOORE,
        "story": "A counter that rolls over after 2 and can be reset – the building block of clock dividers.",
        "inputs": "i = increment, r = reset", "outputs": "the count (0, 1, 2)", "why": "A counter's value is the state itself, so a Moore description is natural.",
    },
]


def applications() -> List[dict]:
    return [dict(a, machine=get_example(a["id"]).to_dict(), demo_input=DEMO_INPUT.get(a["id"], "")) for a in APPLICATIONS]
