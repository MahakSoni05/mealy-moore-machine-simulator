"""Automatic machine validation.

Every problem has a stable ``code`` (documented in the README / report), a
``level`` (``error`` | ``warning`` | ``info``) and a human message.

Errors make the machine unusable for simulation/conversion; warnings flag things
that are legal but probably unintended; info items are observations.
"""
from __future__ import annotations

from typing import List

from .analysis import completeness, reachability
from .models import EPSILON_ALIASES, Machine


def _issue(level: str, code: str, message: str, **where) -> dict:
    return {"level": level, "code": code, "message": message, "where": where}


def validate(m: Machine) -> List[dict]:
    """Return a list of issues (empty list ⇒ perfect)."""
    issues: List[dict] = list(m.parse_issues)
    states = set(m.states)
    sigma = set(m.input_alphabet)
    delta_out = set(m.output_alphabet)

    # ---- declarations
    if not m.states:
        issues.append(_issue("error", "E_NO_STATES", "The machine has no states."))
    if not m.input_alphabet:
        issues.append(_issue("error", "E_NO_INPUTS", "The input alphabet is empty."))
    if not m.output_alphabet:
        issues.append(_issue("warning", "W_NO_OUTPUTS", "The output alphabet is empty."))
    for a in m.input_alphabet:
        if a.lower() in {x.lower() for x in EPSILON_ALIASES if x}:
            issues.append(_issue("error", "E_EPSILON_SYMBOL",
                                 f"'{a}' cannot be an input symbol: it is reserved for the empty string.", symbol=a))
    if m.states and m.start not in states:
        issues.append(_issue("error", "E_BAD_START",
                             f"Start state '{m.start or '(none)'}' is not one of the declared states.", state=m.start))

    # ---- transitions
    for (s, a), p in m.delta.items():
        if s not in states:
            issues.append(_issue("error", "E_UNKNOWN_STATE", f"Transition from undeclared state '{s}'.", state=s, symbol=a))
        if p not in states:
            issues.append(_issue("error", "E_UNKNOWN_STATE", f"Transition ({s}, {a}) goes to undeclared state '{p}'.", state=s, symbol=a))
        if a not in sigma:
            issues.append(_issue("error", "E_UNKNOWN_SYMBOL", f"Transition from '{s}' uses symbol '{a}' which is not in the input alphabet.", state=s, symbol=a))
        if m.is_mealy:
            o = m.mealy_out.get((s, a))
            if o is None or o == "":
                issues.append(_issue("error", "E_MISSING_OUTPUT", f"Mealy transition ({s}, {a}) has no output.", state=s, symbol=a))
            elif o not in delta_out:
                issues.append(_issue("error", "E_UNKNOWN_OUTPUT", f"Output '{o}' of transition ({s}, {a}) is not in the output alphabet.", state=s, symbol=a))

    # ---- Moore state outputs
    if m.is_moore:
        for s in m.states:
            o = m.moore_out.get(s)
            if o is None or o == "":
                issues.append(_issue("error", "E_MISSING_OUTPUT", f"Moore state '{s}' has no output.", state=s))
            elif o not in delta_out:
                issues.append(_issue("error", "E_UNKNOWN_OUTPUT", f"Output '{o}' of state '{s}' is not in the output alphabet.", state=s))
        for s in m.moore_out:
            if s not in states:
                issues.append(_issue("warning", "W_OUTPUT_FOR_UNKNOWN_STATE", f"Output given for undeclared state '{s}'.", state=s))

    structural_ok = not any(i["level"] == "error" for i in issues)

    # ---- warnings / info (only meaningful when the structure is sound)
    if m.states and m.input_alphabet:
        comp = completeness(m)
        if comp["missing"]:
            sample = ", ".join(f"({x['state']},{x['symbol']})" for x in comp["missing"][:6])
            more = "" if len(comp["missing"]) <= 6 else f" … and {len(comp['missing']) - 6} more"
            issues.append(_issue("warning", "W_INCOMPLETE",
                                 f"{len(comp['missing'])} transition(s) undefined: {sample}{more}. "
                                 f"Simulation uses the chosen missing-transition policy (strict by default).",
                                 missing=comp["missing"]))
        if m.start in states:
            reach = reachability(m)
            if reach["unreachable"]:
                issues.append(_issue("warning", "W_UNREACHABLE",
                                     f"Unreachable state(s): {', '.join(reach['unreachable'])}. They can never affect an output.",
                                     states=reach["unreachable"]))
        used_inputs = {a for (_, a) in m.delta}
        for a in m.input_alphabet:
            if a not in used_inputs:
                issues.append(_issue("warning", "W_UNUSED_SYMBOL", f"Input symbol '{a}' is never used in a transition.", symbol=a))
        used_outputs = set(m.mealy_out.values()) if m.is_mealy else set(m.moore_out.values())
        for o in m.output_alphabet:
            if o not in used_outputs:
                issues.append(_issue("info", "I_UNUSED_OUTPUT", f"Output symbol '{o}' is never produced.", symbol=o))

    if structural_ok and m.states and m.start in states:
        try:
            from .minimize import minimize
            res = minimize(m)
            if res["groups"]:
                issues.append(_issue("info", "I_MINIMIZABLE",
                                     f"Not minimal: {res['before']} → {res['after']} states "
                                     f"(equivalent groups: {'; '.join('{' + ', '.join(g) + '}' for g in res['groups'])}).",
                                     groups=res["groups"]))
        except Exception:
            pass

    if not issues:
        issues.append(_issue("info", "I_OK", "No problems found."))
    return issues


def is_valid(m: Machine) -> bool:
    """``True`` when there are no *error*-level issues."""
    return not any(i["level"] == "error" for i in validate(m))


def summarize(issues: List[dict]) -> dict:
    return {
        "errors": sum(1 for i in issues if i["level"] == "error"),
        "warnings": sum(1 for i in issues if i["level"] == "warning"),
        "info": sum(1 for i in issues if i["level"] == "info"),
        "valid": not any(i["level"] == "error" for i in issues),
    }
