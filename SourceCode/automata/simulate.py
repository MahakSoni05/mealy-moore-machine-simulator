"""Step-by-step simulation of Mealy and Moore machines.

Output conventions (these are the textbook ones and are enforced by the tests):

* A **Mealy** machine emits one output *per input symbol*  → ``n`` outputs for an
  input of length ``n`` (none for the empty string).
* A **Moore** machine emits the output of the *current state*, including the
  start state before any input is read → ``n + 1`` outputs.

Missing transitions
-------------------
Two explicit policies exist; nothing is ever assumed silently.

``strict`` (default)
    Simulation stops at the first undefined ``δ(state, symbol)`` and reports a
    structured error together with the partial trace.
``trap``
    The machine moves to an implicit absorbing *trap state* ``⊥`` which emits the
    marker output ``⊥`` for every further symbol (and, for a Moore machine,
    as the state output).

An input symbol that is not in the input alphabet is **always** an error,
independent of the policy (alphabet validation).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from .models import Machine, MachineError, tokenize_input

TRAP = "⊥"
POLICIES = ("strict", "trap")


@dataclass
class Step:
    index: int                      # 0 for the Moore "initial output" row, 1..n otherwise
    state_before: Optional[str]
    symbol: Optional[str]
    state_after: str
    output: Optional[str]
    note: str = ""

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "state_before": self.state_before,
            "symbol": self.symbol,
            "state_after": self.state_after,
            "output": self.output,
            "note": self.note,
        }


@dataclass
class SimulationResult:
    machine_name: str
    kind: str
    input_symbols: List[str]
    policy: str
    steps: List[Step] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    final_state: Optional[str] = None
    completed: bool = True
    error: Optional[dict] = None

    @property
    def output_string(self) -> str:
        return "".join(self.outputs) if all(len(o) <= 1 for o in self.outputs) else " ".join(self.outputs)

    @property
    def state_path(self) -> List[str]:
        path: List[str] = []
        for s in self.steps:
            if s.index == 0:
                path.append(s.state_after)
            else:
                if not path:
                    path.append(s.state_before or "")
                path.append(s.state_after)
        return path

    def to_dict(self) -> dict:
        return {
            "machine": self.machine_name,
            "kind": self.kind,
            "input": self.input_symbols,
            "policy": self.policy,
            "steps": [s.to_dict() for s in self.steps],
            "outputs": self.outputs,
            "output_string": self.output_string,
            "state_path": self.state_path,
            "final_state": self.final_state,
            "completed": self.completed,
            "error": self.error,
        }


def simulate(machine: Machine, symbols: Sequence[str] | str, policy: str = "strict") -> SimulationResult:
    """Run *machine* on *symbols* and return the full trace.

    Args:
        machine: the machine to run.
        symbols: either a list of input symbols or a raw input string (which is
            tokenised with :func:`automata.models.tokenize_input`).
        policy: ``"strict"`` or ``"trap"`` – see the module docstring.

    Returns:
        A :class:`SimulationResult`.  Errors that depend on the *input*
        (unknown symbol, missing transition under ``strict``) are reported in
        ``result.error`` with ``result.completed = False`` and the partial
        trace, rather than raised, so a UI can show exactly where it stopped.

    Raises:
        MachineError: if the machine has no valid start state, or the policy is
            unknown (these are *definition* errors, not input errors).
    """
    if policy not in POLICIES:
        raise MachineError(f"Unknown policy '{policy}'. Use one of {POLICIES}.")
    if machine.start not in machine.states:
        raise MachineError(f"Start state '{machine.start}' is not a declared state.")
    tokens = tokenize_input(machine, symbols) if isinstance(symbols, str) else list(symbols)

    res = SimulationResult(machine.name, machine.kind, tokens, policy)
    current = machine.start

    if machine.is_moore:
        out0 = machine.moore_out.get(current)
        if out0 is None:
            res.completed = False
            res.error = {"step": 0, "type": "missing_output",
                         "message": f"Moore state '{current}' has no output defined."}
            res.final_state = current
            return res
        res.steps.append(Step(0, None, None, current, out0, "initial output of the start state"))
        res.outputs.append(out0)

    for i, sym in enumerate(tokens, start=1):
        if sym not in machine.input_alphabet:
            res.completed = False
            res.final_state = current
            res.error = {"step": i, "type": "unknown_symbol", "symbol": sym,
                         "message": f"Symbol '{sym}' (position {i}) is not in the input alphabet "
                                    f"{{{', '.join(machine.input_alphabet)}}}."}
            return res

        if current == TRAP:
            res.steps.append(Step(i, TRAP, sym, TRAP, TRAP, "absorbed by trap state"))
            res.outputs.append(TRAP)
            continue

        nxt = machine.delta.get((current, sym))
        if nxt is None:
            if policy == "strict":
                res.completed = False
                res.final_state = current
                res.error = {"step": i, "type": "missing_transition", "state": current, "symbol": sym,
                             "message": f"Missing transition δ({current}, {sym}) at position {i}. "
                                        f"Use the 'trap' policy to continue into an implicit trap state."}
                return res
            res.steps.append(Step(i, current, sym, TRAP, TRAP, f"δ({current},{sym}) undefined → trap"))
            res.outputs.append(TRAP)
            current = TRAP
            continue

        if machine.is_mealy:
            out = machine.mealy_out.get((current, sym))
            if out is None:
                res.completed = False
                res.final_state = current
                res.error = {"step": i, "type": "missing_output", "state": current, "symbol": sym,
                             "message": f"Mealy transition ({current}, {sym}) has no output defined."}
                return res
        else:
            out = machine.moore_out.get(nxt)
            if out is None:
                res.completed = False
                res.final_state = current
                res.error = {"step": i, "type": "missing_output", "state": nxt,
                             "message": f"Moore state '{nxt}' has no output defined."}
                return res
        res.steps.append(Step(i, current, sym, nxt, out))
        res.outputs.append(out)
        current = nxt

    res.final_state = current
    return res


def run_batch(machine: Machine, cases: List[dict], policy: str = "strict") -> List[dict]:
    """Run many ``{"input": ..., "expected": ...}`` cases (used by the test runner).

    ``expected`` is compared with the machine's output string with all
    whitespace removed on both sides; an expected value of ``"ERROR"`` asserts
    that the run must fail.  Returns one result dict per case with
    ``id``, ``input``, ``expected``, ``actual``, ``status`` and ``detail``.
    """
    results: List[dict] = []
    for n, case in enumerate(cases, start=1):
        raw = str(case.get("input", ""))
        expected = str(case.get("expected", "")).strip()
        r = simulate(machine, raw, policy)
        if r.error:
            actual = "ERROR"
            detail = r.error["message"]
        else:
            actual = "".join(r.output_string.split())
            detail = f"final state {r.final_state}"
        ok = actual == "".join(expected.split()) or (expected.upper() == "ERROR" and r.error is not None)
        results.append({
            "id": f"T{n:02d}",
            "input": raw if raw else "ε",
            "expected": expected,
            "actual": actual,
            "status": "Pass" if ok else "Fail",
            "detail": detail,
        })
    return results
