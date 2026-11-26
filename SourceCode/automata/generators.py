"""Machine generators: sequence detectors built from the KMP automaton."""
from __future__ import annotations

from typing import Dict, List, Optional

from .models import MEALY, MOORE, Machine, MachineError


def _longest_border(p: str) -> int:
    """Length of the longest proper prefix of *p* that is also a suffix."""
    for k in range(len(p) - 1, 0, -1):
        if p[:k] == p[-k:]:
            return k
    return 0


def _kmp_next(pattern: str, i: int, c: str) -> int:
    """KMP automaton: matched-prefix length after reading *c* in state *i*."""
    s = pattern[:i] + c
    k = min(len(s), len(pattern))
    while k > 0 and not s.endswith(pattern[:k]):
        k -= 1
    return k


def sequence_detector(pattern: str, overlapping: bool = True, kind: str = MEALY,
                      alphabet: Optional[str] = None) -> Machine:
    """Build a machine that outputs ``1`` exactly when *pattern* has just been completed.

    Args:
        pattern: non-empty string over *alphabet* (default alphabet: ``01`` for
            binary patterns, otherwise the distinct characters of the pattern).
        overlapping: whether detections may share symbols (``1011`` inside
            ``1011011`` is found twice when overlapping, once otherwise).
        kind: ``"mealy"`` (n states) or ``"moore"`` (n + 1 states).
        alphabet: explicit input alphabet.

    Raises:
        MachineError: for an empty pattern or symbols outside the alphabet.
    """
    pattern = pattern.strip()
    if not pattern:
        raise MachineError("Pattern must not be empty.")
    if alphabet is None:
        alphabet = "01" if set(pattern) <= set("01") else "".join(sorted(set(pattern)))
    if not set(pattern) <= set(alphabet):
        raise MachineError("Pattern contains symbols outside the alphabet.")
    n = len(pattern)
    border = _longest_border(pattern)
    tag = "overlapping" if overlapping else "non-overlapping"

    if kind == MEALY:
        m = Machine(kind=MEALY, name=f"Mealy detector '{pattern}' ({tag})",
                    states=[f"S{i}" for i in range(n)], input_alphabet=list(alphabet),
                    output_alphabet=["0", "1"], start="S0")
        for i in range(n):
            for c in alphabet:
                k = _kmp_next(pattern, i, c)
                if k == n:
                    out = "1"
                    k = border if overlapping else 0
                else:
                    out = "0"
                m.delta[(f"S{i}", c)] = f"S{k}"
                m.mealy_out[(f"S{i}", c)] = out
        return m

    if kind == MOORE:
        m = Machine(kind=MOORE, name=f"Moore detector '{pattern}' ({tag})",
                    states=[f"S{i}" for i in range(n + 1)], input_alphabet=list(alphabet),
                    output_alphabet=["0", "1"], start="S0")
        for i in range(n + 1):
            m.moore_out[f"S{i}"] = "1" if i == n else "0"
            for c in alphabet:
                if i == n:
                    k = _kmp_next(pattern, border, c) if overlapping else _kmp_next(pattern, 0, c)
                else:
                    k = _kmp_next(pattern, i, c)
                m.delta[(f"S{i}", c)] = f"S{k}"
        return m

    raise MachineError("kind must be 'mealy' or 'moore'.")


def count_matches(text: str, pattern: str, overlapping: bool = True) -> int:
    """Reference implementation used by the tests to cross-check detectors."""
    count, i = 0, 0
    while i <= len(text) - len(pattern):
        if text[i:i + len(pattern)] == pattern:
            count += 1
            i += 1 if overlapping else len(pattern)
        else:
            i += 1
    return count
