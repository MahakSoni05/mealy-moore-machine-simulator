"""Structural analysis: reachability, completeness, SCCs, statistics."""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Set, Tuple

from .models import Machine


def reachable_states(m: Machine) -> Set[str]:
    """States reachable from the start state (BFS over *declared* states only)."""
    if m.start not in m.states:
        return set()
    seen = {m.start}
    queue = deque([m.start])
    declared = set(m.states)
    while queue:
        q = queue.popleft()
        for a in m.input_alphabet:
            p = m.delta.get((q, a))
            if p is not None and p in declared and p not in seen:
                seen.add(p)
                queue.append(p)
    return seen


def reachability(m: Machine) -> dict:
    """Detailed reachability report.

    For every reachable state: BFS distance from the start state and a
    *shortest input word* that reaches it (the witness).  Unreachable states are
    listed separately – they never influence any output and can be removed.
    """
    info: Dict[str, dict] = {}
    if m.start in m.states:
        info[m.start] = {"distance": 0, "word": [], "via": None}
        queue = deque([m.start])
        declared = set(m.states)
        while queue:
            q = queue.popleft()
            for a in m.input_alphabet:
                p = m.delta.get((q, a))
                if p is not None and p in declared and p not in info:
                    info[p] = {"distance": info[q]["distance"] + 1, "word": info[q]["word"] + [a], "via": q}
                    queue.append(p)
    reachable = [s for s in m.states if s in info]
    unreachable = [s for s in m.states if s not in info]
    rows = [{
        "state": s,
        "reachable": s in info,
        "distance": info[s]["distance"] if s in info else None,
        "word": "".join(info[s]["word"]) if s in info and all(len(a) == 1 for a in info[s]["word"])
        else " ".join(info[s]["word"]) if s in info else None,
    } for s in m.states]
    # edges whose source is unreachable (dead transitions)
    dead_edges = [{"from": s, "input": a, "to": p} for (s, a), p in m.delta.items() if s in unreachable]
    return {
        "reachable": reachable,
        "unreachable": unreachable,
        "rows": rows,
        "dead_transitions": dead_edges,
        "reachable_ratio": (len(reachable) / len(m.states)) if m.states else 0.0,
    }


def missing_transitions(m: Machine) -> List[dict]:
    """All ``(state, symbol)`` pairs with no transition (for declared states/symbols)."""
    return [{"state": s, "symbol": a} for s in m.states for a in m.input_alphabet if (s, a) not in m.delta]


def completeness(m: Machine) -> dict:
    total = len(m.states) * len(m.input_alphabet)
    missing = missing_transitions(m)
    return {
        "complete": not missing and total > 0,
        "defined": total - len(missing),
        "total": total,
        "ratio": ((total - len(missing)) / total) if total else 0.0,
        "missing": missing,
    }


def strongly_connected_components(m: Machine) -> List[List[str]]:
    """Tarjan's algorithm (iterative) over the declared states."""
    declared = set(m.states)
    adj: Dict[str, List[str]] = {s: [] for s in m.states}
    for (s, a), p in m.delta.items():
        if s in declared and p in declared and p not in adj[s]:
            adj[s].append(p)
    index: Dict[str, int] = {}
    low: Dict[str, int] = {}
    on: Set[str] = set()
    stack: List[str] = []
    out: List[List[str]] = []
    counter = 0
    for root in m.states:
        if root in index:
            continue
        work = [(root, 0)]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on.add(root)
        while work:
            v, i = work[-1]
            if i < len(adj[v]):
                work[-1] = (v, i + 1)
                w = adj[v][i]
                if w not in index:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, 0))
                elif w in on:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    u = work[-1][0]
                    low[u] = min(low[u], low[v])
                if low[v] == index[v]:
                    comp: List[str] = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp.append(w)
                        if w == v:
                            break
                    out.append([s for s in m.states if s in comp])
    return out


def absorbing_states(m: Machine) -> List[str]:
    """States whose every defined transition is a self-loop (the machine can never leave)."""
    res = []
    for s in m.states:
        outs = [m.delta[(s, a)] for a in m.input_alphabet if (s, a) in m.delta]
        if outs and all(p == s for p in outs):
            res.append(s)
    return res


def statistics(m: Machine) -> dict:
    """Numbers shown on the dashboard."""
    comp = completeness(m)
    reach = reachability(m)
    return {
        "kind": m.kind,
        "states": len(m.states),
        "inputs": len(m.input_alphabet),
        "outputs": len(m.output_alphabet),
        "transitions": len(m.delta),
        "completeness": comp["ratio"],
        "complete": comp["complete"],
        "reachable": len(reach["reachable"]),
        "unreachable": len(reach["unreachable"]),
        "unreachable_states": reach["unreachable"],
        "reachable_ratio": reach["reachable_ratio"],
        "sccs": len(strongly_connected_components(m)),
        "absorbing": absorbing_states(m),
        "per_state_degree": {s: sum(1 for a in m.input_alphabet if (s, a) in m.delta) for s in m.states},
    }


def analyse(m: Machine) -> dict:
    """Everything the Analysis page needs in one call."""
    return {
        "reachability": reachability(m),
        "completeness": completeness(m),
        "sccs": strongly_connected_components(m),
        "absorbing": absorbing_states(m),
        "statistics": statistics(m),
    }


def compare_machines(a: Machine, b: Machine) -> dict:
    """Side-by-side structural comparison (behavioural comparison lives in equivalence.py)."""
    from .minimize import minimize

    def row(m: Machine) -> dict:
        s = statistics(m)
        try:
            minimal = minimize(m)["after"]
        except Exception:  # invalid machine: no minimal form
            minimal = None
        return {
            "name": m.name, "kind": m.kind, "states": s["states"], "inputs": s["inputs"],
            "outputs": s["outputs"], "transitions": s["transitions"],
            "completeness": round(s["completeness"] * 100, 1), "unreachable": s["unreachable"],
            "minimal_states": minimal,
        }

    ra, rb = row(a), row(b)
    keys = ["kind", "states", "inputs", "outputs", "transitions", "completeness", "unreachable", "minimal_states"]
    return {"a": ra, "b": rb, "differences": [k for k in keys if ra[k] != rb[k]]}
