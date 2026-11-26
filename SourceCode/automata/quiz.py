"""Practice & quiz mode: generates questions and checks answers.

Questions are *stateless*: the question payload contains everything needed to
check an answer, and the correct answer is recomputed by the real engine at
check time, so the quiz can never disagree with the simulator.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional

from .convert import mealy_to_moore, moore_to_mealy
from .examples import EXAMPLES, get_example
from .minimize import minimize
from .models import MEALY, MOORE, Machine
from .simulate import simulate

KINDS = ["trace", "next_state", "kind", "moore_states", "minimal_states", "output_length"]


def random_machine(rng: random.Random, kind: str, n_states: int = 3, alphabet: str = "01",
                   outputs: str = "01") -> Machine:
    """A random *complete* machine (states S0..S{n-1}), every state reachable from S0 not guaranteed."""
    states = [f"S{i}" for i in range(n_states)]
    m = Machine(kind=kind, name=f"Random {kind} machine", states=states, input_alphabet=list(alphabet),
                output_alphabet=list(outputs), start="S0")
    for s in states:
        if kind == MOORE:
            m.moore_out[s] = rng.choice(outputs)
        for a in alphabet:
            m.delta[(s, a)] = rng.choice(states)
            if kind == MEALY:
                m.mealy_out[(s, a)] = rng.choice(outputs)
    return m


def _rand_input(rng: random.Random, alphabet: List[str], lo: int, hi: int) -> List[str]:
    return [rng.choice(alphabet) for _ in range(rng.randint(lo, hi))]


def make_question(kind: str, difficulty: str = "easy", seed: Optional[int] = None) -> dict:
    """Create one question.  ``difficulty`` is ``easy`` | ``medium`` | ``hard``."""
    rng = random.Random(seed)
    n_states = {"easy": 3, "medium": 4, "hard": 5}.get(difficulty, 3)
    length = {"easy": (3, 4), "medium": (4, 6), "hard": (6, 8)}.get(difficulty, (3, 4))
    if kind not in KINDS:
        kind = "trace"
    mk = rng.choice([MEALY, MOORE])
    m = random_machine(rng, mk, n_states)
    word = _rand_input(rng, m.input_alphabet, *length)
    q = {"id": f"q{rng.randrange(10**9)}", "type": kind, "difficulty": difficulty, "machine": m.to_dict(),
         "input": "".join(word), "seed": seed}
    if kind == "trace":
        q["prompt"] = f"What output string does this {mk.title()} machine produce for the input {q['input']}?"
        q["answer_format"] = "a string of 0/1 outputs" + (" (include the initial output of the start state)" if mk == MOORE else "")
    elif kind == "next_state":
        q["prompt"] = f"Starting in {m.start}, which state is the machine in after reading {q['input']}?"
        q["answer_format"] = "a state name such as S2"
    elif kind == "kind":
        q["prompt"] = "Is this machine a Mealy machine or a Moore machine?"
        q["answer_format"] = "mealy or moore"
        q["input"] = ""
    elif kind == "moore_states":
        mm = random_machine(rng, MEALY, n_states)
        q["machine"] = mm.to_dict()
        q["prompt"] = "How many states does the (reachable) Moore machine obtained from this Mealy machine have? (initial output 0)"
        q["answer_format"] = "an integer"
        q["input"] = ""
    elif kind == "minimal_states":
        q["prompt"] = "How many states does the minimal equivalent machine have (after removing unreachable states)?"
        q["answer_format"] = "an integer"
        q["input"] = ""
    elif kind == "output_length":
        q["prompt"] = f"The input has length {len(word)}. How many output symbols does this {mk.title()} machine emit?"
        q["answer_format"] = "an integer"
    return q


def correct_answer(q: dict) -> str:
    """Recompute the right answer with the real engine."""
    m = Machine.from_dict(q["machine"])
    t = q["type"]
    if t == "trace":
        return simulate(m, q["input"]).output_string
    if t == "next_state":
        return simulate(m, q["input"]).final_state or ""
    if t == "kind":
        return m.kind
    if t == "moore_states":
        return str(len(mealy_to_moore(m, "0").states))
    if t == "minimal_states":
        return str(minimize(m)["after"])
    if t == "output_length":
        return str(len(simulate(m, q["input"]).outputs))
    raise ValueError(t)


def check_answer(q: dict, answer: str) -> dict:
    expected = correct_answer(q)
    got = "".join(str(answer).split()).lower()
    ok = got == "".join(expected.split()).lower()
    m = Machine.from_dict(q["machine"])
    explanation = ""
    if q["type"] in ("trace", "next_state", "output_length"):
        r = simulate(m, q["input"])
        rows = [f"{s.state_before or '·'} —{s.symbol or 'init'}→ {s.state_after} [{s.output}]" for s in r.steps]
        explanation = "Trace: " + "; ".join(rows)
    elif q["type"] == "kind":
        explanation = "Outputs on transitions ⇒ Mealy; outputs on states ⇒ Moore."
    elif q["type"] == "moore_states":
        explanation = "Each Mealy state splits into one Moore state per distinct incoming output (plus the start pair)."
    elif q["type"] == "minimal_states":
        res = minimize(m)
        explanation = f"Unreachable removed: {res['removed'] or 'none'}; merged groups: {res['groups'] or 'none'}."
    return {"correct": ok, "expected": expected, "explanation": explanation}
