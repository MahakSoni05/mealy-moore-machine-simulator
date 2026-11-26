"""Machine equivalence checker (Mealy ↔ Mealy, Moore ↔ Moore, Mealy ↔ Moore).

Two machines are *equivalent* when, for **every** input word, they produce the
same output word.  Because the Moore initial output has no Mealy counterpart,
the comparison is made on the *transition behaviour*: after reading each input
symbol, the output emitted is

* Mealy: ``λ(q, a)``
* Moore: ``λ(δ(q, a))``

If both machines are Moore, their initial outputs ``λ(q0)`` are compared too.

Algorithm: breadth-first search over the **product automaton** of reachable
state pairs.  The first pair/symbol whose emitted outputs differ (or where only
one machine has a transition) yields the **shortest counterexample** – BFS
guarantees minimality.  If the search ends without a difference, the explored
pairs form a bisimulation, which proves equivalence (the pair set is returned
as evidence).
"""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Tuple

from .models import Machine, MachineError
from .simulate import simulate


def _step(m: Machine, q: str, a: str) -> Optional[Tuple[str, str]]:
    """(next_state, emitted_output) or None if undefined."""
    p = m.delta.get((q, a))
    if p is None:
        return None
    if m.is_mealy:
        o = m.mealy_out.get((q, a))
    else:
        o = m.moore_out.get(p)
    if o is None:
        return None
    return p, o


def check_equivalence(a: Machine, b: Machine) -> dict:
    """Decide whether *a* and *b* are equivalent.

    Returns a dict:

    ``equivalent``      bool
    ``reason``          short sentence
    ``counterexample``  ``None`` or ``{input, output_a, output_b, trace_a, trace_b, difference}``
    ``pairs_explored``  number of reachable state pairs examined
    ``relation``        the explored pairs (a bisimulation when equivalent)
    ``initial_output``  ``{a, b, match}`` – only meaningful when both are Moore
    """
    for m in (a, b):
        if m.start not in m.states:
            raise MachineError(f"Machine '{m.name}' has no valid start state.")

    sigma: List[str] = list(dict.fromkeys(list(a.input_alphabet) + list(b.input_alphabet)))
    initial = {"a": None, "b": None, "match": None}
    if a.is_moore and b.is_moore:
        initial = {"a": a.moore_out.get(a.start), "b": b.moore_out.get(b.start), "match": None}
        initial["match"] = initial["a"] == initial["b"]

    start = (a.start, b.start)
    parent: Dict[Tuple[str, str], Optional[Tuple[Tuple[str, str], str]]] = {start: None}
    queue = deque([start])
    order: List[Tuple[str, str]] = [start]

    def word_to(pair: Tuple[str, str]) -> List[str]:
        w: List[str] = []
        cur = pair
        while parent[cur] is not None:
            prev, sym = parent[cur]
            w.append(sym)
            cur = prev
        return list(reversed(w))

    def build_counterexample(word: List[str], diff: str) -> dict:
        ra = simulate(a, word, "trap")
        rb = simulate(b, word, "trap")
        oa = list(ra.outputs)
        ob = list(rb.outputs)
        if a.is_moore:
            oa = oa[1:]
        if b.is_moore:
            ob = ob[1:]
        return {
            "input": word,
            "input_string": "".join(word) if all(len(x) == 1 for x in word) else " ".join(word),
            "output_a": oa, "output_b": ob,
            "trace_a": ra.state_path, "trace_b": rb.state_path,
            "difference": diff,
        }

    while queue:
        qa, qb = queue.popleft()
        for sym in sigma:
            sa = _step(a, qa, sym) if sym in a.input_alphabet else None
            sb = _step(b, qb, sym) if sym in b.input_alphabet else None
            if sa is None and sb is None:
                continue
            word = word_to((qa, qb)) + [sym]
            if sa is None or sb is None:
                who = "A" if sa is None else "B"
                diff = (f"Only one machine defines a transition: {who} has no transition on '{sym}' "
                        f"from {qa if who == 'A' else qb}.")
                return _result(False, "Behaviours differ: one machine is undefined where the other is not.",
                               build_counterexample(word, diff), len(order), order, initial)
            if sa[1] != sb[1]:
                diff = f"After the last symbol A outputs '{sa[1]}' but B outputs '{sb[1]}'."
                return _result(False, "Behaviours differ: different output for the same input.",
                               build_counterexample(word, diff), len(order), order, initial)
            nxt = (sa[0], sb[0])
            if nxt not in parent:
                parent[nxt] = ((qa, qb), sym)
                order.append(nxt)
                queue.append(nxt)

    if initial["match"] is False:
        return _result(False, "Transition behaviour is identical but the initial (Moore) outputs differ.",
                       {"input": [], "input_string": "ε", "output_a": [initial["a"]], "output_b": [initial["b"]],
                        "trace_a": [a.start], "trace_b": [b.start],
                        "difference": f"Initial outputs: A emits '{initial['a']}', B emits '{initial['b']}'."},
                       len(order), order, initial)
    return _result(True, "No distinguishing input exists: the explored state pairs form a bisimulation.",
                   None, len(order), order, initial)


def _result(eq: bool, reason: str, cex: Optional[dict], n: int, order, initial) -> dict:
    return {
        "equivalent": eq,
        "reason": reason,
        "counterexample": cex,
        "pairs_explored": n,
        "relation": [list(p) for p in order],
        "initial_output": initial,
    }
