"""Finite-automata toolkit (supporting module).

Covers the classic conversions that complement the Mealy/Moore work:

* regular expression → ε-NFA   (Thompson construction)
* ε-NFA / NFA → DFA            (subset construction with ε-closure)
* DFA minimisation             (partition refinement on the completed DFA)
* acceptance simulation with a state-set trace
* DFA language equivalence     (product construction)

Regular-expression syntax:  literals (letters/digits), ``|`` union,
juxtaposition = concatenation, ``*`` ``+`` ``?`` postfix, ``( )`` grouping,
``ε`` the empty string.  Example: ``(a|b)*abb``.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from itertools import count
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from .models import EPSILON, MachineError

EPS = EPSILON


@dataclass
class FA:
    """DFA / NFA / ε-NFA.  ``trans[(state, symbol)]`` is a *set* of states; ε is ``"ε"``."""

    kind: str                       # "dfa" | "nfa" | "enfa"
    name: str = "FA"
    states: List[str] = field(default_factory=list)
    alphabet: List[str] = field(default_factory=list)
    start: str = ""
    finals: List[str] = field(default_factory=list)
    trans: Dict[Tuple[str, str], Set[str]] = field(default_factory=dict)

    def add(self, s: str, a: str, t: str) -> None:
        self.trans.setdefault((s, a), set()).add(t)

    def to_dict(self) -> dict:
        edges = []
        for (s, a), ts in self.trans.items():
            for t in sorted(ts):
                edges.append({"from": s, "symbol": a, "to": t})
        order = {s: i for i, s in enumerate(self.states)}
        edges.sort(key=lambda e: (order.get(e["from"], 0), e["symbol"], order.get(e["to"], 0)))
        return {"kind": self.kind, "name": self.name, "states": self.states, "alphabet": self.alphabet,
                "start": self.start, "finals": self.finals, "transitions": edges}

    @classmethod
    def from_dict(cls, d: dict) -> "FA":
        fa = cls(kind=d.get("kind", "nfa"), name=d.get("name", "FA"), states=list(d.get("states", [])),
                 alphabet=list(d.get("alphabet", [])), start=d.get("start", ""), finals=list(d.get("finals", [])))
        for e in d.get("transitions", []):
            sym = e["symbol"]
            fa.add(e["from"], EPS if sym in ("", "eps", "epsilon", "ε") else sym, e["to"])
        return fa


# ---------------------------------------------------------------- simulation
def epsilon_closure(fa: FA, states: Set[str]) -> Set[str]:
    closure = set(states)
    stack = list(states)
    while stack:
        q = stack.pop()
        for p in fa.trans.get((q, EPS), ()):
            if p not in closure:
                closure.add(p)
                stack.append(p)
    return closure


def accepts(fa: FA, word: str) -> dict:
    """Run *word* and return ``{accepted, trace}`` where trace is the set of states after each symbol."""
    cur = epsilon_closure(fa, {fa.start})
    trace = [sorted(cur)]
    for ch in word:
        if ch not in fa.alphabet:
            raise MachineError(f"Symbol '{ch}' is not in the alphabet {{{', '.join(fa.alphabet)}}}.")
        nxt: Set[str] = set()
        for q in cur:
            nxt |= fa.trans.get((q, ch), set())
        cur = epsilon_closure(fa, nxt)
        trace.append(sorted(cur))
    return {"accepted": bool(cur & set(fa.finals)), "trace": trace}


# ----------------------------------------------------------- regex → ε-NFA
class _Parser:
    def __init__(self, text: str):
        self.t = text.replace(" ", "")
        self.i = 0
        self.ids = count()

    def peek(self) -> Optional[str]:
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self) -> str:
        c = self.t[self.i]
        self.i += 1
        return c

    def fresh(self) -> str:
        return f"q{next(self.ids)}"

    # grammar:  union := concat ('|' concat)* ; concat := repeat+ ; repeat := atom [*+?]*
    def union(self, fa: FA):
        frag = self.concat(fa)
        while self.peek() == "|":
            self.take()
            rhs = self.concat(fa)
            s, e = self.fresh(), self.fresh()
            fa.states += [s, e]
            fa.add(s, EPS, frag[0]); fa.add(s, EPS, rhs[0])
            fa.add(frag[1], EPS, e); fa.add(rhs[1], EPS, e)
            frag = (s, e)
        return frag

    def concat(self, fa: FA):
        frag = None
        while self.peek() is not None and self.peek() not in "|)":
            nxt = self.repeat(fa)
            if frag is None:
                frag = nxt
            else:
                fa.add(frag[1], EPS, nxt[0])
                frag = (frag[0], nxt[1])
        if frag is None:                      # empty branch, e.g. "(a|)"
            s, e = self.fresh(), self.fresh()
            fa.states += [s, e]
            fa.add(s, EPS, e)
            frag = (s, e)
        return frag

    def repeat(self, fa: FA):
        frag = self.atom(fa)
        while self.peek() in ("*", "+", "?"):
            op = self.take()
            s, e = self.fresh(), self.fresh()
            fa.states += [s, e]
            fa.add(s, EPS, frag[0])
            fa.add(frag[1], EPS, e)
            if op in "*?":
                fa.add(s, EPS, e)
            if op in "*+":
                fa.add(frag[1], EPS, frag[0])
            frag = (s, e)
        return frag

    def atom(self, fa: FA):
        c = self.peek()
        if c is None or c in "|)*+?":
            raise MachineError(f"Unexpected '{c or 'end of expression'}' at position {self.i + 1}.")
        if c == "(":
            self.take()
            frag = self.union(fa)
            if self.peek() != ")":
                raise MachineError("Missing ')' in the regular expression.")
            self.take()
            return frag
        self.take()
        s, e = self.fresh(), self.fresh()
        fa.states += [s, e]
        if c == EPS:
            fa.add(s, EPS, e)
        else:
            if not c.isalnum():
                raise MachineError(f"Illegal symbol '{c}': use letters, digits, ε and ( ) | * + ?")
            if c not in fa.alphabet:
                fa.alphabet.append(c)
            fa.add(s, c, e)
        return (s, e)


def regex_to_nfa(regex: str) -> FA:
    """Thompson construction.  Raises :class:`MachineError` on malformed expressions."""
    if not regex.strip():
        raise MachineError("The regular expression is empty (use ε for the empty string).")
    p = _Parser(regex)
    fa = FA("enfa", name=f"Thompson NFA for {regex}")
    start, end = p.union(fa)
    if p.peek() is not None:
        raise MachineError(f"Unmatched '{p.peek()}' at position {p.i + 1}.")
    fa.start, fa.finals = start, [end]
    fa.alphabet = sorted(fa.alphabet)
    # keep only states that were actually created, in a stable order
    used = {start, end} | {s for (s, _) in fa.trans} | {t for ts in fa.trans.values() for t in ts}
    fa.states = sorted(used, key=lambda s: int(s[1:]))
    return fa


# ---------------------------------------------------------- subset construction
def nfa_to_dfa(nfa: FA) -> dict:
    """Subset construction.

    Returns ``{"dfa": FA, "table": rows}`` – each row documents one DFA state:
    the NFA states it stands for and, per symbol, the move ∪ ε-closure target.
    """
    sigma = [a for a in nfa.alphabet if a != EPS]
    start_set = frozenset(epsilon_closure(nfa, {nfa.start}))

    def label(fs: FrozenSet[str]) -> str:
        return "{" + ",".join(sorted(fs, key=_natural)) + "}" if fs else "∅"

    names: Dict[FrozenSet[str], str] = {}
    order: List[FrozenSet[str]] = []

    def name_of(fs: FrozenSet[str]) -> str:
        if fs not in names:
            names[fs] = f"D{len(names)}"
            order.append(fs)
        return names[fs]

    dfa = FA("dfa", name=f"DFA of {nfa.name}", alphabet=list(sigma))
    name_of(start_set)
    dfa.start = names[start_set]
    rows = []
    queue = deque([start_set])
    done: Set[FrozenSet[str]] = set()
    finals = set(nfa.finals)
    while queue:
        cur = queue.popleft()
        if cur in done:
            continue
        done.add(cur)
        row = {"dfa_state": names[cur], "nfa_states": label(cur), "final": bool(cur & finals), "moves": {}}
        for a in sigma:
            moved: Set[str] = set()
            for q in cur:
                moved |= nfa.trans.get((q, a), set())
            tgt = frozenset(epsilon_closure(nfa, moved))
            n = name_of(tgt)
            dfa.add(names[cur], a, n)
            row["moves"][a] = {"nfa_states": label(tgt), "dfa_state": n}
            if tgt not in done:
                queue.append(tgt)
        rows.append(row)
    dfa.states = [names[fs] for fs in order]
    dfa.finals = [names[fs] for fs in order if fs & finals]
    for r in rows:
        r["label"] = r["nfa_states"]
    return {"dfa": dfa, "table": rows}


def _natural(s: str):
    digits = "".join(ch for ch in s if ch.isdigit())
    return (int(digits) if digits else 0, s)


# ------------------------------------------------------------------ DFA tools
def complete_dfa(dfa: FA, dead: str = "∅") -> FA:
    """Return a copy in which every missing transition goes to an explicit dead state."""
    out = FA("dfa", name=dfa.name, states=list(dfa.states), alphabet=list(dfa.alphabet),
             start=dfa.start, finals=list(dfa.finals), trans={k: set(v) for k, v in dfa.trans.items()})
    needs = any((s, a) not in out.trans for s in out.states for a in out.alphabet)
    if needs:
        d = dead if dead not in out.states else dead + "'"
        out.states.append(d)
        for s in out.states:
            for a in out.alphabet:
                if (s, a) not in out.trans:
                    out.add(s, a, d)
    return out


def minimize_dfa(dfa: FA) -> dict:
    """Minimise a DFA (completing it first).  Returns ``{"dfa", "rounds", "removed"}``."""
    d = complete_dfa(dfa)
    seen = {d.start}
    q = deque([d.start])
    while q:
        s = q.popleft()
        for a in d.alphabet:
            t = next(iter(d.trans[(s, a)]))
            if t not in seen:
                seen.add(t); q.append(t)
    keep = [s for s in d.states if s in seen]
    removed = [s for s in d.states if s not in seen]
    finals = set(d.finals)
    block = {s: (1 if s in finals else 0) for s in keep}
    def part(b):
        g: Dict[int, List[str]] = {}
        for s in keep:
            g.setdefault(b[s], []).append(s)
        return list(g.values())
    rounds = [part(block)]
    while True:
        ids: Dict[tuple, int] = {}
        nb = {}
        for s in keep:
            key = (block[s],) + tuple(block[next(iter(d.trans[(s, a)]))] for a in d.alphabet)
            nb[s] = ids.setdefault(key, len(ids))
        if len(set(nb.values())) == len(set(block.values())):
            block = nb
            break
        block = nb
        rounds.append(part(block))
    groups = part(block)
    nm = {block[g[0]]: ("+".join(g) if len(g) > 1 else g[0]) for g in groups}
    out = FA("dfa", name=f"Minimal {dfa.name}", alphabet=list(d.alphabet))
    out.start = nm[block[d.start]]
    out.states = [nm[block[g[0]]] for g in groups]
    out.finals = [nm[block[g[0]]] for g in groups if g[0] in finals]
    for g in groups:
        for a in d.alphabet:
            out.add(nm[block[g[0]]], a, nm[block[next(iter(d.trans[(g[0], a)]))]])
    return {"dfa": out, "rounds": rounds, "removed": removed}


def dfa_equivalent(a: FA, b: FA) -> dict:
    """Language equivalence of two DFAs by product construction (shortest distinguishing word)."""
    sigma = sorted(set(a.alphabet) | set(b.alphabet))
    A = complete_dfa(FA("dfa", "A", a.states, sigma, a.start, a.finals, {k: set(v) for k, v in a.trans.items()}))
    B = complete_dfa(FA("dfa", "B", b.states, sigma, b.start, b.finals, {k: set(v) for k, v in b.trans.items()}))
    start = (A.start, B.start)
    parent = {start: None}
    q = deque([start])
    fa, fb = set(A.finals), set(B.finals)
    while q:
        x, y = q.popleft()
        if (x in fa) != (y in fb):
            w = []
            cur = (x, y)
            while parent[cur]:
                cur, sym = parent[cur][0], parent[cur][1]
                w.append(sym)
            return {"equivalent": False, "word": "".join(reversed(w)) or "ε"}
        for s in sigma:
            nx = (next(iter(A.trans[(x, s)])), next(iter(B.trans[(y, s)])))
            if nx not in parent:
                parent[nx] = ((x, y), s)
                q.append(nx)
    return {"equivalent": True, "word": None}


def pipeline(regex: str) -> dict:
    """regex → ε-NFA → DFA → minimal DFA, all in one call (used by the UI and the report)."""
    nfa = regex_to_nfa(regex)
    sub = nfa_to_dfa(nfa)
    mn = minimize_dfa(sub["dfa"])
    return {"nfa": nfa, "dfa": sub["dfa"], "table": sub["table"], "min": mn["dfa"], "rounds": mn["rounds"]}
