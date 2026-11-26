"""Mealy ⇄ Moore conversion.

Moore → Mealy
    Same states and δ.  The output of a transition is the output of the state it
    *enters*:  λ_Mealy(q, a) = λ_Moore(δ(q, a)).
    Behaviour: the Mealy output string equals the Moore output string without its
    first symbol (the Moore initial output has no Mealy counterpart).

Mealy → Moore  (state splitting)
    Every Moore state is a pair ``(q, o)`` meaning "in state q, having just emitted
    o".  A pair is created for each distinct output that labels a transition
    entering q.  The start state is ``(q0, o0)`` where ``o0`` is the *initial
    output* (a free choice; textbook default: the first output symbol).
    Behaviour: Moore output = ``o0`` followed by the Mealy output string.

Only pairs reachable from the start are created, so the result has no
unreachable states.  Missing transitions stay missing (the conversion never
fills them in).
"""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Tuple

from .models import MEALY, MOORE, Machine, MachineError


def moore_to_mealy(m: Machine) -> Machine:
    """Convert a Moore machine into an equivalent Mealy machine."""
    if not m.is_moore:
        raise MachineError("moore_to_mealy expects a Moore machine.")
    out = Machine(
        kind=MEALY,
        name=f"{m.name} (Mealy)",
        states=list(m.states),
        input_alphabet=list(m.input_alphabet),
        output_alphabet=list(m.output_alphabet),
        start=m.start,
        delta=dict(m.delta),
    )
    for (q, a), p in m.delta.items():
        o = m.moore_out.get(p)
        if o is None:
            raise MachineError(f"Moore state '{p}' has no output; cannot convert.")
        out.mealy_out[(q, a)] = o
    return out


def mealy_to_moore(m: Machine, initial_output: Optional[str] = None) -> Machine:
    """Convert a Mealy machine into an equivalent Moore machine.

    Args:
        m: Mealy machine (every transition must have an output).
        initial_output: output emitted by the Moore start state before any input
            is read.  Defaults to the first symbol of the output alphabet.

    Returns:
        A Moore machine whose states are named ``"q[o]"``.
    """
    if not m.is_mealy:
        raise MachineError("mealy_to_moore expects a Mealy machine.")
    if m.start not in m.states:
        raise MachineError("Start state is not a declared state.")
    if initial_output is None:
        initial_output = m.output_alphabet[0] if m.output_alphabet else "0"

    def name(q: str, o: str) -> str:
        return f"{q}[{o}]"

    start_pair = (m.start, initial_output)
    order: List[Tuple[str, str]] = [start_pair]
    seen = {start_pair}
    queue = deque([start_pair])
    moore = Machine(
        kind=MOORE,
        name=f"{m.name} (Moore)",
        input_alphabet=list(m.input_alphabet),
        start=name(*start_pair),
    )
    while queue:
        q, o = queue.popleft()
        for a in m.input_alphabet:
            if (q, a) not in m.delta:
                continue
            p = m.delta[(q, a)]
            if (q, a) not in m.mealy_out:
                raise MachineError(f"Mealy transition ({q}, {a}) has no output; cannot convert.")
            o2 = m.mealy_out[(q, a)]
            nxt = (p, o2)
            moore.delta[(name(q, o), a)] = name(*nxt)
            if nxt not in seen:
                seen.add(nxt)
                order.append(nxt)
                queue.append(nxt)
    moore.states = [name(*p) for p in order]
    moore.moore_out = {name(q, o): o for q, o in order}
    outs: List[str] = []
    for _, o in order:
        if o not in outs:
            outs.append(o)
    for o in m.output_alphabet:           # keep the declared alphabet, in order
        if o not in outs:
            outs.append(o)
    moore.output_alphabet = outs
    return moore


def conversion_table(src: Machine, dst: Machine) -> List[dict]:
    """Explain the state mapping for the UI (how each source state split / carried over)."""
    rows: List[dict] = []
    if src.is_mealy and dst.is_moore:
        for q in src.states:
            parts = [s for s in dst.states if s.startswith(f"{q}[") and s.endswith("]")]
            rows.append({
                "source": q,
                "result": parts,
                "note": ("not reachable – dropped" if not parts else
                         ("kept as one state" if len(parts) == 1 else f"split into {len(parts)} states (one per incoming output)")),
            })
    elif src.is_moore and dst.is_mealy:
        for q in src.states:
            rows.append({"source": q, "result": [q],
                         "note": f"state kept; its output '{src.moore_out.get(q, '?')}' moves onto every incoming transition"})
    return rows
