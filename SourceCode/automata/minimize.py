"""State minimisation of Mealy and Moore machines by partition refinement.

Algorithm (Moore's / Hopcroft-style table filling, O(|Q|² |Σ|) here):

1. Delete states unreachable from the start state.
2. Initial partition
     * Moore: states with equal output share a block.
     * Mealy: states with equal *output rows* ``(λ(q,a))_{a∈Σ}`` share a block.
   An undefined transition counts as its own "undefined" value, so a machine
   is never changed in a way that would make a defined run undefined.
3. Refine: two states stay together only if, for every input symbol, their
   successors lie in the same block.  Repeat until nothing changes.
4. Each final block becomes one state of the minimal machine.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .analysis import reachable_states
from .models import Machine, MachineError

UNDEFINED = -1


def _signature_initial(m: Machine, q: str):
    if m.is_moore:
        return ("out", m.moore_out.get(q))
    return ("row", tuple(m.mealy_out.get((q, a)) if (q, a) in m.delta else None for a in m.input_alphabet))


def minimize(m: Machine) -> dict:
    """Minimise *m*.

    Returns a dict with:

    ``machine``      the minimal machine (a new :class:`Machine`)
    ``rounds``       list of partitions (each a list of blocks, each a list of
                     state names) – round 0 is the initial partition
    ``removed``      unreachable states that were deleted
    ``groups``       blocks with more than one state (the merged states)
    ``before`` / ``after``   state counts
    ``already_minimal``      ``True`` if nothing could be merged or removed
    """
    if m.start not in m.states:
        raise MachineError(f"Start state '{m.start}' is not a declared state.")
    declared = set(m.states)
    for (s, a), p in m.delta.items():
        if s not in declared or p not in declared:
            raise MachineError(f"Transition ({s}, {a}) -> {p} uses an undeclared state; fix validation errors first.")
    reach = reachable_states(m)
    keep =[s for s in m.states if s in reach]
    removed = [s for s in m.states if s not in reach]

    # block id per state (round 0)
    sigs: Dict[str, tuple] = {q: _signature_initial(m, q) for q in keep}
    ids: Dict[tuple, int] = {}
    block: Dict[str, int] = {}
    for q in keep:
        block[q] = ids.setdefault(sigs[q], len(ids))

    def partition_of(b: Dict[str, int]) -> List[List[str]]:
        groups: Dict[int, List[str]] = {}
        for q in keep:
            groups.setdefault(b[q], []).append(q)
        return list(groups.values())

    rounds = [partition_of(block)]
    while True:
        ids = {}
        new_block: Dict[str, int] = {}
        for q in keep:
            succ = tuple(block[m.delta[(q, a)]] if (q, a) in m.delta else UNDEFINED for a in m.input_alphabet)
            key = (block[q], succ)
            new_block[q] = ids.setdefault(key, len(ids))
        if len(set(new_block.values())) == len(set(block.values())):
            block = new_block
            break
        block = new_block
        rounds.append(partition_of(block))

    final = partition_of(block)
    # name the blocks: singleton keeps its name, merged blocks are "q1+q3"
    block_name: Dict[int, str] = {}
    for grp in final:
        block_name[block[grp[0]]] = grp[0] if len(grp) == 1 else "+".join(grp)

    out = Machine(
        kind=m.kind,
        name=f"{m.name} (minimal)",
        input_alphabet=list(m.input_alphabet),
        output_alphabet=list(m.output_alphabet),
    )
    out.start = block_name[block[m.start]] if m.start in block else ""
    out.states = [block_name[block[grp[0]]] for grp in final]
    for grp in final:
        rep = grp[0]
        nm = block_name[block[rep]]
        if m.is_moore:
            out.moore_out[nm] = m.moore_out[rep]
        for a in m.input_alphabet:
            if (rep, a) in m.delta:
                out.delta[(nm, a)] = block_name[block[m.delta[(rep, a)]]]
                if m.is_mealy:
                    out.mealy_out[(nm, a)] = m.mealy_out[(rep, a)]

    groups = [g for g in final if len(g) > 1]
    return {
        "machine": out,
        "rounds": rounds,
        "removed": removed,
        "groups": groups,
        "before": len(m.states),
        "after": len(out.states),
        "already_minimal": not removed and not groups,
    }


def equivalent_state_pairs(m: Machine) -> List[Tuple[str, str]]:
    """All unordered pairs of (reachable) states that cannot be distinguished."""
    res = minimize(m)
    pairs: List[Tuple[str, str]] = []
    for g in res["groups"]:
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                pairs.append((g[i], g[j]))
    return pairs
