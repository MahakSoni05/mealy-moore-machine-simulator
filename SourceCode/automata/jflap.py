"""JFLAP ``.jff`` import / export for Mealy and Moore machines (best effort).

The guide recommends cross-checking results with JFLAP.  The structure used here
follows JFLAP's file format:

* ``<type>mealy</type>``  – transitions carry ``<read>`` and ``<transout>``.
* ``<type>moore</type>``  – states carry ``<output>``, transitions carry ``<read>``.

The XML is parsed with :mod:`xml.etree.ElementTree` (no external entities are
resolved), and only the elements above are read.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Dict
from xml.sax.saxutils import escape

from .models import MEALY, MOORE, Machine, MachineError
from .render import layout


def to_jff(m: Machine) -> str:
    """Serialise *m* into JFLAP XML text."""
    pos = layout(m)
    ids = {s: i for i, s in enumerate(m.states)}
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>', "<structure>",
           f"\t<type>{m.kind}</type>", "\t<automaton>"]
    for s in m.states:
        x, y = pos[s]
        out.append(f'\t\t<state id="{ids[s]}" name="{escape(s)}">')
        out.append(f"\t\t\t<x>{x:.1f}</x>")
        out.append(f"\t\t\t<y>{y:.1f}</y>")
        if s == m.start:
            out.append("\t\t\t<initial/>")
        if m.is_moore:
            out.append(f"\t\t\t<output>{escape(m.moore_out.get(s, ''))}</output>")
        out.append("\t\t</state>")
    for (s, a), p in m.delta.items():
        if s not in ids or p not in ids:
            continue
        out.append("\t\t<transition>")
        out.append(f"\t\t\t<from>{ids[s]}</from>")
        out.append(f"\t\t\t<to>{ids[p]}</to>")
        out.append(f"\t\t\t<read>{escape(a)}</read>")
        if m.is_mealy:
            out.append(f"\t\t\t<transout>{escape(m.mealy_out.get((s, a), ''))}</transout>")
        out.append("\t\t</transition>")
    out += ["\t</automaton>", "</structure>"]
    return "\n".join(out) + "\n"


def from_jff(text: str) -> Machine:
    """Parse JFLAP XML text into a :class:`Machine`.

    Raises:
        MachineError: if the file is not a Mealy/Moore JFLAP structure.
    """
    if "<!DOCTYPE" in text.upper() and "<!ENTITY" in text.upper():
        raise MachineError("XML entity declarations are not allowed.")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise MachineError(f"Not valid XML: {exc}") from exc
    kind = (root.findtext("type") or "").strip().lower()
    if kind not in (MEALY, MOORE):
        raise MachineError(f"Unsupported JFLAP type '{kind}'. Only 'mealy' and 'moore' are supported.")
    auto = root.find("automaton")
    if auto is None:
        raise MachineError("JFLAP file has no <automaton> element.")
    m = Machine(kind=kind, name="Imported from JFLAP")
    names: Dict[str, str] = {}
    for st in auto.findall("state"):
        sid = st.get("id", "")
        name = (st.get("name") or f"q{sid}").strip()
        names[sid] = name
        m.states.append(name)
        if st.find("initial") is not None:
            m.start = name
        if kind == MOORE:
            m.moore_out[name] = (st.findtext("output") or "").strip()
    for tr in auto.findall("transition"):
        f, t = names.get((tr.findtext("from") or "").strip()), names.get((tr.findtext("to") or "").strip())
        a = (tr.findtext("read") or "").strip()
        if f is None or t is None:
            raise MachineError("A transition refers to an unknown state id.")
        if (f, a) in m.delta:
            m.parse_issues.append({"level": "error", "code": "E_NONDETERMINISTIC",
                                   "message": f"Duplicate transition for ({f}, {a}) in the JFLAP file.", "where": {}})
            continue
        m.delta[(f, a)] = t
        if kind == MEALY:
            m.mealy_out[(f, a)] = (tr.findtext("transout") or "").strip()
        if a and a not in m.input_alphabet:
            m.input_alphabet.append(a)
    outs = list(m.mealy_out.values()) if kind == MEALY else list(m.moore_out.values())
    for o in outs:
        if o not in m.output_alphabet:
            m.output_alphabet.append(o)
    if not m.start and m.states:
        m.start = m.states[0]
    return m
