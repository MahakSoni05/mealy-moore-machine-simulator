"""Machine report: a self-contained, printable HTML page describing one machine.

(This documents a *machine* – definition, tables, diagram, validation, trace –
it is **not** a replacement for the team's project report.)
"""
from __future__ import annotations

import datetime
from html import escape
from typing import List, Optional

from .analysis import completeness, reachability, statistics
from .models import Machine
from .render import to_svg
from .simulate import simulate
from .validate import summarize, validate


def _table(head: List[str], rows: List[List[str]]) -> str:
    th = "".join(f"<th>{escape(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def build_report(m: Machine, inputs: Optional[List[str]] = None, title: str = "") -> str:
    """Return a complete HTML document (use *Print → Save as PDF* in the browser)."""
    inputs = inputs or []
    stats = statistics(m)
    comp = completeness(m)
    reach = reachability(m)
    issues = validate(m)
    summ = summarize(issues)
    sym = " ".join(m.input_alphabet)
    out = " ".join(m.output_alphabet)
    # transition table
    if m.is_mealy:
        head = ["State"] + [f"{a} → next / out" for a in m.input_alphabet]
        rows = [[s] + [f"{m.delta[(s, a)]} / {m.mealy_out.get((s, a), '?')}" if (s, a) in m.delta else "—" for a in m.input_alphabet] for s in m.states]
    else:
        head = ["State", "Output λ(q)"] + [f"{a} → next" for a in m.input_alphabet]
        rows = [[s, m.moore_out.get(s, "?")] + [m.delta.get((s, a), "—") for a in m.input_alphabet] for s in m.states]
    traces = []
    for raw in inputs:
        r = simulate(m, raw, "trap")
        step_rows = [[s.index, s.state_before or "—", s.symbol or "(start)", s.state_after, s.output] for s in r.steps]
        traces.append(f"<h3>Input: <code>{escape(raw or 'ε')}</code> → output <code>{escape(r.output_string or 'ε')}</code>"
                      f" (final state {escape(str(r.final_state))})</h3>" +
                      (f'<p class="err">{escape(r.error["message"])}</p>' if r.error else "") +
                      _table(["Step", "From", "Read", "To", "Output"], step_rows))
    issue_rows = [[i["level"].upper(), i["code"], i["message"]] for i in issues]
    now = datetime.datetime.now().strftime("%d %B %Y, %H:%M")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{escape(title or m.name)} – machine report</title>
<style>
body{{font-family:Georgia,'Times New Roman',serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#111;line-height:1.5}}
h1,h2,h3{{font-family:Helvetica,Arial,sans-serif}} h1{{border-bottom:3px solid #3b5bdb;padding-bottom:.3rem}}
table{{border-collapse:collapse;margin:.6rem 0;width:100%;font-size:.92rem}} td,th{{border:1px solid #bbb;padding:.3rem .5rem;text-align:left}}
th{{background:#eef2ff}} code{{background:#f1f3f5;padding:0 .3rem}} .meta{{color:#555;font-size:.9rem}}
.err{{color:#b00020}} svg{{max-width:100%;height:auto;border:1px solid #ddd}} .kpi span{{display:inline-block;margin-right:1.4rem}}
@media print{{body{{margin:0}} h2{{break-after:avoid}} table,svg{{break-inside:avoid}}}}
</style></head><body>
<h1>{escape(m.name)}</h1>
<p class="meta">{m.kind.title()} machine · generated {now} · Mealy &amp; Moore Machine Simulator (CSET302, Bennett University)</p>
<h2>1. Formal definition</h2>
<p>M = (Q, Σ, Δ, δ, λ, q<sub>0</sub>) — Q = {{{escape(', '.join(m.states))}}}, Σ = {{{escape(sym)}}}, Δ = {{{escape(out)}}}, q<sub>0</sub> = {escape(m.start)}.
{'λ : Q × Σ → Δ (output on transitions).' if m.is_mealy else 'λ : Q → Δ (output on states).'}</p>
<p class="kpi"><span><b>{stats['states']}</b> states</span><span><b>{stats['transitions']}</b> transitions</span>
<span><b>{comp['ratio'] * 100:.0f}%</b> complete</span><span><b>{len(reach['reachable'])}/{stats['states']}</b> reachable</span></p>
<h2>2. Transition table</h2>{_table(head, rows)}
<h2>3. State diagram</h2>{to_svg(m, 'light')}
<h2>4. Validation</h2><p>{summ['errors']} error(s), {summ['warnings']} warning(s), {summ['info']} note(s).</p>
{_table(['Level', 'Code', 'Message'], issue_rows)}
<h2>5. Reachability</h2>{_table(['State', 'Reachable', 'Distance', 'Shortest word'], [[r['state'], 'yes' if r['reachable'] else 'NO', '' if r['distance'] is None else r['distance'], r['word'] if r['word'] is not None else ''] for r in reach['rows']])}
<h2>6. Execution traces</h2>{''.join(traces) if traces else '<p>No inputs were provided.</p>'}
</body></html>"""
