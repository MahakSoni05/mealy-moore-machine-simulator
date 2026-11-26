"""Core data model for Mealy and Moore machines.

Formal definitions (see report, Section III):

* Mealy machine  M = (Q, Σ, Δ, δ, λ, q0) with  δ : Q × Σ → Q  and  λ : Q × Σ → Δ
  (the output is attached to the *transition*).
* Moore machine  M = (Q, Σ, Δ, δ, λ, q0) with  δ : Q × Σ → Q  and  λ : Q → Δ
  (the output is attached to the *state*).

The transition functions are *partial* on purpose: the simulator never invents
a transition silently.  What happens on a missing transition is decided by an
explicit, documented policy (see :mod:`automata.simulate`).

Symbols (states, input symbols, output symbols) are arbitrary non-empty strings
without surrounding whitespace.  The empty input string is written ``ε``.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

MEALY = "mealy"
MOORE = "moore"
EPSILON = "ε"
EPSILON_ALIASES = {"", "ε", "eps", "epsilon", "λ"}


class MachineError(ValueError):
    """Raised for structurally unusable machine definitions or inputs."""


@dataclass
class Machine:
    """A Mealy or Moore machine.

    Attributes:
        kind: ``"mealy"`` or ``"moore"``.
        name: human readable name.
        states: ordered list of state names (order is preserved everywhere).
        input_alphabet: ordered list of input symbols (Σ).
        output_alphabet: ordered list of output symbols (Δ).
        start: name of the initial state q0.
        delta: transition function, ``(state, symbol) -> next_state``.
        mealy_out: Mealy output function, ``(state, symbol) -> output`` (Mealy only).
        moore_out: Moore output function, ``state -> output`` (Moore only).
        parse_issues: problems found while reading the definition (for example
            two conflicting transitions for the same ``(state, symbol)``).
    """

    kind: str
    name: str = "Untitled machine"
    states: List[str] = field(default_factory=list)
    input_alphabet: List[str] = field(default_factory=list)
    output_alphabet: List[str] = field(default_factory=list)
    start: str = ""
    delta: Dict[Tuple[str, str], str] = field(default_factory=dict)
    mealy_out: Dict[Tuple[str, str], str] = field(default_factory=dict)
    moore_out: Dict[str, str] = field(default_factory=dict)
    parse_issues: List[dict] = field(default_factory=list, compare=False)

    # ------------------------------------------------------------------ basic
    @property
    def is_mealy(self) -> bool:
        return self.kind == MEALY

    @property
    def is_moore(self) -> bool:
        return self.kind == MOORE

    def next_state(self, state: str, symbol: str) -> Optional[str]:
        """Return δ(state, symbol) or ``None`` when undefined."""
        return self.delta.get((state, symbol))

    def output_of(self, state: str, symbol: Optional[str] = None) -> Optional[str]:
        """Return the output for a Moore state, or for a Mealy transition."""
        if self.is_moore:
            return self.moore_out.get(state)
        if symbol is None:
            return None
        return self.mealy_out.get((state, symbol))

    def transition_count(self) -> int:
        return len(self.delta)

    def copy(self) -> "Machine":
        return Machine(
            kind=self.kind,
            name=self.name,
            states=list(self.states),
            input_alphabet=list(self.input_alphabet),
            output_alphabet=list(self.output_alphabet),
            start=self.start,
            delta=dict(self.delta),
            mealy_out=dict(self.mealy_out),
            moore_out=dict(self.moore_out),
            parse_issues=[dict(i) for i in self.parse_issues],
        )

    # ---------------------------------------------------------- serialisation
    def to_dict(self) -> dict:
        """JSON-friendly representation (the file format used by Save/Load)."""
        transitions = []
        for s in self.states:
            for a in self.input_alphabet:
                if (s, a) in self.delta:
                    t = {"from": s, "input": a, "to": self.delta[(s, a)]}
                    if self.is_mealy:
                        t["output"] = self.mealy_out.get((s, a), "")
                    transitions.append(t)
        # transitions that mention states/symbols not declared (kept so the
        # validator can report them instead of silently dropping them)
        seen = {(t["from"], t["input"]) for t in transitions}
        for (s, a), q in self.delta.items():
            if (s, a) not in seen:
                t = {"from": s, "input": a, "to": q}
                if self.is_mealy:
                    t["output"] = self.mealy_out.get((s, a), "")
                transitions.append(t)
        d = {
            "format": "mealy-moore-simulator/1",
            "kind": self.kind,
            "name": self.name,
            "states": list(self.states),
            "input_alphabet": list(self.input_alphabet),
            "output_alphabet": list(self.output_alphabet),
            "start": self.start,
            "transitions": transitions,
        }
        if self.is_moore:
            d["state_outputs"] = {s: self.moore_out[s] for s in self.states if s in self.moore_out}
            for s, o in self.moore_out.items():
                if s not in d["state_outputs"]:
                    d["state_outputs"][s] = o
        return d

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Machine":
        """Build a machine from its dict/JSON form.

        The reader is deliberately permissive about *semantic* problems (unknown
        states, missing outputs ...) so the editor can hold half-finished
        machines; use :func:`automata.validate.validate` to list them.  It is
        strict about the *shape* of the document.
        """
        if not isinstance(data, dict):
            raise MachineError("Machine definition must be a JSON object.")
        kind = str(data.get("kind", "")).strip().lower()
        if kind not in (MEALY, MOORE):
            raise MachineError("'kind' must be either 'mealy' or 'moore'.")

        def _names(key: str) -> List[str]:
            raw = data.get(key, [])
            if not isinstance(raw, list):
                raise MachineError(f"'{key}' must be a list.")
            out: List[str] = []
            for item in raw:
                s = str(item).strip()
                if s and s not in out:
                    out.append(s)
            return out

        m = cls(
            kind=kind,
            name=str(data.get("name", "Untitled machine")).strip() or "Untitled machine",
            states=_names("states"),
            input_alphabet=_names("input_alphabet"),
            output_alphabet=_names("output_alphabet"),
            start=str(data.get("start", "")).strip(),
        )
        trans = data.get("transitions", [])
        if not isinstance(trans, list):
            raise MachineError("'transitions' must be a list.")
        for i, t in enumerate(trans):
            if not isinstance(t, dict):
                raise MachineError(f"transition #{i + 1} must be an object.")
            try:
                s = str(t["from"]).strip()
                a = str(t["input"]).strip()
                q = str(t["to"]).strip()
            except KeyError as exc:
                raise MachineError(f"transition #{i + 1} is missing key {exc}.") from exc
            out = str(t.get("output", "")).strip() if kind == MEALY else None
            if (s, a) in m.delta:
                same = m.delta[(s, a)] == q and (kind == MOORE or m.mealy_out.get((s, a)) == out)
                m.parse_issues.append({
                    "code": "E_NONDETERMINISTIC",
                    "level": "error",
                    "message": (
                        f"Duplicate transition for ({s}, {a}); a Mealy/Moore machine must be "
                        f"deterministic. The first definition is kept."
                        + (" (identical duplicate)" if same else "")
                    ),
                    "where": {"state": s, "symbol": a},
                })
                continue
            m.delta[(s, a)] = q
            if kind == MEALY:
                m.mealy_out[(s, a)] = out or ""
        if kind == MOORE:
            so = data.get("state_outputs", {})
            if not isinstance(so, dict):
                raise MachineError("'state_outputs' must be an object {state: output}.")
            for s, o in so.items():
                m.moore_out[str(s).strip()] = str(o).strip()
        return m

    @classmethod
    def from_json(cls, text: str) -> "Machine":
        try:
            return cls.from_dict(json.loads(text))
        except json.JSONDecodeError as exc:
            raise MachineError(f"Invalid JSON: {exc}") from exc


# ----------------------------------------------------------------- input text
def tokenize_input(machine: Machine, text: str) -> List[str]:
    """Split an input string into input symbols.

    * ``""``, ``ε``, ``eps``, ``epsilon`` mean the empty input string.
    * If every input symbol of the machine is a single character, the text is
      read character by character (spaces and commas are ignored).
    * Otherwise symbols are separated by whitespace and/or commas, so
      multi-character symbols such as ``00`` or ``coin`` are possible.
    """
    t = (text or "").strip()
    if t.lower() in {a.lower() for a in EPSILON_ALIASES}:
        return []
    multi = any(len(a) > 1 for a in machine.input_alphabet)
    if multi:
        return [tok for tok in re.split(r"[\s,]+", t) if tok]
    return [c for c in t if not c.isspace() and c != ","]
