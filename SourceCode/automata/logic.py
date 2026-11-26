"""Digital-logic view: state table, state assignment and minimised Boolean equations.

Given a *complete or partial* machine, this module

1. assigns binary (or Gray) codes to the states,
2. encodes input and output symbols in binary,
3. builds the truth table of the next-state functions ``D_i`` and the output
   functions ``Z_j`` (Moore: depend on state bits only; Mealy: state + input),
4. minimises every function with the **Quine–McCluskey** method, using the
   unused codes and undefined transitions as *don't-care* conditions.

``verify_equations`` re-evaluates the returned equations against the table; the
tests use it as an independent correctness check.
"""
from __future__ import annotations

from itertools import combinations
from typing import Dict, List, Optional, Set, Tuple

from .models import Machine, MachineError


def _bits_needed(n: int) -> int:
    return max(1, (max(n, 1) - 1).bit_length())


def _gray(i: int) -> int:
    return i ^ (i >> 1)


# ------------------------------------------------------------ Quine–McCluskey
def _combine(a: str, b: str) -> Optional[str]:
    diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    if len(diff) != 1 or "-" in (a[diff[0]], b[diff[0]]):
        return None
    return a[:diff[0]] + "-" + a[diff[0] + 1:]


def _covers(imp: str, minterm: int, n: int) -> bool:
    bits = format(minterm, f"0{n}b")
    return all(c == "-" or c == b for c, b in zip(imp, bits))


def quine_mccluskey(minterms: Set[int], dontcares: Set[int], n: int) -> List[str]:
    """Return a minimal-ish cover as implicant strings over ``{0,1,-}`` (MSB first).

    Prime implicants are generated exactly; the cover uses all essential primes
    and then an exact branch-and-bound search for the smallest cover of the
    remaining minterms (greedy fallback if the search budget is exhausted).
    """
    if not minterms:
        return []
    ones = minterms | dontcares
    if len(ones) == 2 ** n:
        return ["-" * n]
    groups = {format(m, f"0{n}b") for m in ones}
    primes: Set[str] = set()
    while groups:
        nxt: Set[str] = set()
        used: Set[str] = set()
        gl = sorted(groups)
        for a, b in combinations(gl, 2):
            c = _combine(a, b)
            if c:
                nxt.add(c)
                used.add(a)
                used.add(b)
        primes |= groups - used
        groups = nxt
    primes_l = sorted(primes)
    cover: List[str] = []
    remaining = set(minterms)
    # 1) essential prime implicants
    for m in sorted(minterms):
        cands = [p for p in primes_l if _covers(p, m, n)]
        if len(cands) == 1 and cands[0] not in cover:
            cover.append(cands[0])
    for p in cover:
        remaining -= {m for m in remaining if _covers(p, m, n)}
    # 2) exact minimum cover of what is left (branch & bound; falls back to greedy if the search is huge)
    if remaining:
        cover += _min_cover(sorted(remaining), primes_l, n)
    return cover


def _min_cover(minterms: List[int], primes: List[str], n: int) -> List[str]:
    """Smallest set of primes covering *minterms* (ties: fewest literals)."""
    covers = {p: frozenset(m for m in minterms if _covers(p, m, n)) for p in primes}
    useful = [p for p in primes if covers[p]]
    cost = lambda sel: (len(sel), sum(len(x) - x.count("-") for x in sel))
    best: List[Optional[List[str]]] = [None]
    budget = [200_000]

    def greedy() -> List[str]:
        rem, sel = set(minterms), []
        while rem:
            b = max(useful, key=lambda p: (len(covers[p] & rem), p.count("-")))
            sel.append(b)
            rem -= covers[b]
        return sel

    best[0] = greedy()

    def search(rem: frozenset, chosen: List[str]) -> None:
        budget[0] -= 1
        if budget[0] < 0:
            return
        if best[0] is not None and len(chosen) >= len(best[0]) and rem:
            return
        if not rem:
            if cost(chosen) < cost(best[0]):
                best[0] = list(chosen)
            return
        # branch on the uncovered minterm with the fewest candidate primes
        m = min(rem, key=lambda x: sum(1 for p in useful if x in covers[p]))
        for p in sorted((p for p in useful if m in covers[p]), key=lambda p: -len(covers[p] & rem)):
            chosen.append(p)
            search(rem - covers[p], chosen)
            chosen.pop()

    search(frozenset(minterms), [])
    return best[0] or []


def _term(imp: str, names: List[str]) -> str:
    lits = []
    for c, nm in zip(imp, names):
        if c == "1":
            lits.append(nm)
        elif c == "0":
            lits.append(nm + "'")
    return "·".join(lits) if lits else "1"


def _expr(cover: List[str], names: List[str]) -> str:
    if not cover:
        return "0"
    return " + ".join(_term(c, names) for c in cover)


# ---------------------------------------------------------------- main entry
def synthesize(m: Machine, encoding: str = "binary") -> dict:
    """Build the state table and minimised equations of *m*.

    Args:
        m: a machine with all declared states/symbols valid.
        encoding: ``"binary"`` (default) or ``"gray"`` state assignment.

    Raises:
        MachineError: when the machine is structurally invalid or has too many
            variables for exact minimisation (more than 10 Boolean inputs).
    """
    if encoding not in ("binary", "gray"):
        raise MachineError("encoding must be 'binary' or 'gray'.")
    if not m.states or not m.input_alphabet:
        raise MachineError("The machine needs states and input symbols.")
    ns = _bits_needed(len(m.states))
    ni = _bits_needed(len(m.input_alphabet))
    no = _bits_needed(len(m.output_alphabet))
    if ns + ni > 10:
        raise MachineError("Too many state/input bits (> 10) for exact minimisation.")

    codes = {s: (_gray(i) if encoding == "gray" else i) for i, s in enumerate(m.states)}
    if len(set(codes.values())) != len(codes):
        raise MachineError("State codes are not unique.")
    in_codes = {a: i for i, a in enumerate(m.input_alphabet)}
    out_codes = {o: i for i, o in enumerate(m.output_alphabet)}
    inv_state = {c: s for s, c in codes.items()}
    inv_in = {c: a for a, c in in_codes.items()}

    q_names = [f"Q{i}" for i in reversed(range(ns))]
    x_names = [f"X{i}" for i in reversed(range(ni))]
    d_names = [f"D{i}" for i in reversed(range(ns))]
    z_names = [f"Z{i}" for i in reversed(range(no))]

    # truth table rows ------------------------------------------------
    rows = []
    nv = ns + ni
    # for each (state-code, input-code) combination
    func_on: Dict[str, Set[int]] = {n: set() for n in d_names + z_names}
    func_dc: Dict[str, Set[int]] = {n: set() for n in d_names + z_names}
    for sc in range(2 ** ns):
        for xc in range(2 ** ni):
            idx = (sc << ni) | xc
            s = inv_state.get(sc)
            a = inv_in.get(xc)
            if s is None or a is None or (s, a) not in m.delta:
                for n in d_names + z_names:
                    func_dc[n].add(idx)
                if a is None or s is None:
                    continue
                rows.append({"state": s, "input": a, "q": format(sc, f"0{ns}b"), "x": format(xc, f"0{ni}b"),
                             "next": None, "d": None, "output": None, "z": None, "defined": False})
                continue
            nxt = m.delta[(s, a)]
            out = m.mealy_out.get((s, a)) if m.is_mealy else m.moore_out.get(s)
            if out is None or nxt not in codes or out not in out_codes:
                raise MachineError("Machine has undeclared states/outputs; fix validation errors first.")
            dcode, zcode = codes[nxt], out_codes[out]
            for i, n in enumerate(reversed(d_names)):
                if (dcode >> i) & 1:
                    func_on[n].add(idx)
            for i, n in enumerate(reversed(z_names)):
                if (zcode >> i) & 1:
                    func_on[n].add(idx)
            rows.append({"state": s, "input": a, "q": format(sc, f"0{ns}b"), "x": format(xc, f"0{ni}b"),
                         "next": nxt, "d": format(dcode, f"0{ns}b"), "output": out,
                         "z": format(zcode, f"0{no}b"), "defined": True})

    equations: Dict[str, dict] = {}
    for n in d_names:
        cover = quine_mccluskey(func_on[n], func_dc[n] - func_on[n], nv)
        equations[n] = {"expr": _expr(cover, q_names + x_names), "cover": cover, "vars": q_names + x_names}
    if m.is_mealy:
        for n in z_names:
            cover = quine_mccluskey(func_on[n], func_dc[n] - func_on[n], nv)
            equations[n] = {"expr": _expr(cover, q_names + x_names), "cover": cover, "vars": q_names + x_names}
    else:
        # Moore outputs depend on the state only: build the function over state bits
        for n in z_names:
            on: Set[int] = set()
            dc: Set[int] = set()
            bit = list(reversed(z_names)).index(n)
            for sc in range(2 ** ns):
                s = inv_state.get(sc)
                if s is None:
                    dc.add(sc)
                    continue
                o = m.moore_out.get(s)
                if o in out_codes and (out_codes[o] >> bit) & 1:
                    on.add(sc)
            cover = quine_mccluskey(on, dc - on, ns)
            equations[n] = {"expr": _expr(cover, q_names), "cover": cover, "vars": q_names}

    return {
        "encoding": encoding,
        "bits": {"state": ns, "input": ni, "output": no},
        "state_codes": {s: format(c, f"0{ns}b") for s, c in codes.items()},
        "input_codes": {a: format(c, f"0{ni}b") for a, c in in_codes.items()},
        "output_codes": {o: format(c, f"0{no}b") for o, c in out_codes.items()},
        "variables": {"state": q_names, "input": x_names, "next": d_names, "output": z_names},
        "table": rows,
        "equations": {k: {"expr": v["expr"]} for k, v in equations.items()},
        "_internal": equations,
        "flip_flops": ns,
        "note": "Unused state/input codes and undefined transitions are treated as don't-cares.",
    }


def verify_equations(m: Machine, synth: dict) -> List[str]:
    """Return a list of mismatches between the equations and the machine (empty = verified)."""
    eq = synth["_internal"]
    bad: List[str] = []
    ns = synth["bits"]["state"]
    ni = synth["bits"]["input"]
    names_q = synth["variables"]["state"]

    def ev(cover: List[str], bits: str) -> int:
        return int(any(all(c == "-" or c == b for c, b in zip(imp, bits)) for imp in cover))

    for r in synth["table"]:
        if not r["defined"]:
            continue
        bits = r["q"] + r["x"]
        for i, n in enumerate(synth["variables"]["next"]):
            got = ev(eq[n]["cover"], bits)
            if got != int(r["d"][i]):
                bad.append(f"{n} wrong at {r['state']},{r['input']}")
        for i, n in enumerate(synth["variables"]["output"]):
            vars_ = eq[n]["vars"]
            b = r["q"] if len(vars_) == len(names_q) else bits
            got = ev(eq[n]["cover"], b)
            if got != int(r["z"][i]):
                bad.append(f"{n} wrong at {r['state']},{r['input']}")
    return bad


def public(synth: dict) -> dict:
    """Strip internal fields before sending to the client."""
    return {k: v for k, v in synth.items() if not k.startswith("_")}
