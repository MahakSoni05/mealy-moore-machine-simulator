/* views_verify.js — Convert, Minimise, Equivalence & Compare, Analysis, Digital logic */
(function () {
  'use strict';
  const { S, html, raw, mount, $, $$, esc, api } = App;

  const errBox = (root, e, hint) => mount(root, html`<div class="banner bad"><span class="big">⚠</span><div><b>${e.message}</b>${hint ? html`<div style="font-weight:500">${hint}</div>` : ''}<div style="margin-top:6px"><a href="#/editor">Open the editor to fix it →</a></div></div></div>`);
  const small = (M) => `${App.plural(M.states.length, 'state')} · ${App.plural(M.transitions.length, 'transition')}`;

  /* ================================================================ CONVERT */
  App.route({
    id: 'convert', title: 'Mealy ⇄ Moore Conversion', icon: '⇄', group: 'Transform', label: 'Convert Mealy ⇄ Moore',
    async render(root) {
      const self = this; const M = S.M; self.ds = [];
      const toKind = M.kind === 'mealy' ? 'Moore' : 'Mealy';
      mount(root, html`
        ${App.pageHead(`${M.kind === 'mealy' ? 'Mealy → Moore' : 'Moore → Mealy'} conversion`, M.kind === 'mealy'
          ? 'Each Mealy state q is split into one Moore state (q, o) per distinct output o on the transitions entering it. The start state gets a free initial output.'
          : 'Same states and transitions; the output of every state moves onto each transition entering that state.',
          html`<span class="muted small">Current machine: <b>${M.name}</b></span>`)}
        ${M.kind === 'mealy' ? html`<div class="card" style="margin-bottom:16px"><div class="row"><label class="field" style="width:230px">Initial output of the Moore start state<select class="select" id="cInit">${M.output_alphabet.map((o) => html`<option>${o}</option>`)}</select></label>
          <button class="btn primary" id="cRun" style="margin-top:18px">Convert</button><span class="hint" style="margin-top:18px">The Moore machine emits this symbol once before reading any input (a Mealy machine has no counterpart for it).</span></div></div>` : ''}
        ${App.exampleBar('convert')}<div id="cOut"></div>`);
      const run = async () => {
        const out = $('#cOut', root); mount(out, html`<span class="spin"></span>`);
        self.ds.forEach((d) => d.destroy()); self.ds = [];
        try {
          const init = M.kind === 'mealy' ? $('#cInit', root).value : undefined;
          const r = await api('/convert', { machine: M, initial_output: init });
          const R = r.result;
          mount(out, html`
            <div class="banner ${r.equivalent ? 'ok' : 'bad'}"><span class="big">${r.equivalent ? '✓' : '✗'}</span><div>${r.equivalent ? `Verified: the ${toKind} machine is behaviourally equivalent to the original.` : 'The result is NOT equivalent (this should never happen — please report).'}<div style="font-weight:500" class="small">Checked with the product-automaton equivalence algorithm (${r.pairs_explored} state pairs explored). The Moore initial output is excluded from the comparison.</div></div></div>
            <div class="grid g2" style="margin-top:16px">
              <div class="card"><h3><span>Original ${App.kindBadge(M.kind)}</span><small>${small(M)}</small></h3><div class="canvas-wrap"><div class="canvas short" id="cSrc"></div></div></div>
              <div class="card"><h3><span>Converted ${App.kindBadge(R.kind)}</span><small>${small(R)}</small></h3><div class="canvas-wrap"><div class="canvas short" id="cDst"></div></div></div>
            </div>
            <div class="grid g2" style="margin-top:16px">
              <div class="card"><h3>How the states map</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>Original</th><th>Result</th><th>Explanation</th></tr></thead><tbody>
                ${r.table.map((t) => html`<tr><td class="mono"><b>${t.source}</b></td><td>${t.result.length ? t.result.map((x) => html`<span class="chip">${x}</span>`) : html`<span class="faint">—</span>`}</td><td class="small muted">${t.note}</td></tr>`)}</tbody></table></div>
                <p class="hint" style="margin-top:10px">${M.kind === 'mealy' ? 'Naming: “q[o]” means “in state q, having just output o”.' : 'Every transition now carries the output of its destination state.'}</p></div>
              <div class="card"><h3>Result transition table</h3>${App.transitionTable(Object.assign(App.blankMachine(), R, { state_outputs: R.state_outputs || {} }))}</div>
            </div>
            <div class="row" style="margin-top:16px"><button class="btn primary" id="cUse">Use the ${toKind} machine as the current machine</button><button class="btn" id="cSim">Simulate both side by side</button></div>`);
          self.result = R;
          self.ds.push(await App.drawMachine($('#cSrc', root), M, { positions: S.positions }));
          self.ds.push(await App.drawMachine($('#cDst', root), R, {}));
          $('#cUse', root).onclick = () => { App.setMachine(R); App.toast(`${toKind} machine is now the current machine`, 'ok'); App.go('editor'); };
          $('#cSim', root).onclick = () => App.go('simulate', { run: '1' });
        } catch (e) { errBox(out, e, 'Conversion needs a machine without validation errors.'); }
      };
      if ($('#cRun', root)) $('#cRun', root).onclick = run;
      this.offs = [App.on('change', (e) => { if (e.detail.kind !== 'move') App.render(); })];
      await run();
    },
    destroy() { (this.offs || []).forEach((f) => f()); (this.ds || []).forEach((d) => d.destroy()); this.ds = []; },
  });

  /* =============================================================== MINIMISE */
  App.route({
    id: 'minimize', title: 'State Minimisation', icon: '⇲', group: 'Transform', label: 'Minimise',
    async render(root) {
      const self = this; const M = S.M; self.ds = [];
      mount(root, html`${App.pageHead('State minimisation', 'Partition refinement: remove unreachable states, then merge states that no input sequence can tell apart.')}${App.exampleBar('minimize')}<div id="mOut"><span class="spin"></span></div>`);
      const out = $('#mOut', root);
      try {
        const r = await api('/minimize', { machine: M });
        const R = r.result;
        const blocks = (round) => html`<div class="row">${round.map((b) => html`<span class="chip ${b.length > 1 ? 'on' : ''}">{ ${b.join(', ')} }</span>`)}</div>`;
        mount(out, html`
          <div class="kpis" style="grid-template-columns:repeat(4,minmax(0,1fr))">
            <div class="kpi" style="--kc:var(--muted)"><div class="v">${r.before}</div><div class="l">States before</div></div>
            <div class="kpi" style="--kc:var(--accent-2)"><div class="v">${r.after}</div><div class="l">States after</div></div>
            <div class="kpi" style="--kc:var(--bad)"><div class="v">${r.removed.length}</div><div class="l">Unreachable removed</div><div class="s">${r.removed.join(', ') || '—'}</div></div>
            <div class="kpi" style="--kc:var(--warn)"><div class="v">${r.groups.length}</div><div class="l">Merged groups</div><div class="s">${r.groups.map((g) => g.join('≡')).join('; ') || '—'}</div></div>
          </div>
          <div class="banner ${r.already_minimal ? 'warn' : 'ok'}"><span class="big">${r.already_minimal ? '●' : '✓'}</span><div>${r.already_minimal ? 'This machine is already minimal: no unreachable states and no equivalent pair of states.' : `Reduced from ${r.before} to ${r.after} states.`}
            ${r.verified_equivalent ? html`<div class="small" style="font-weight:500">Verified equivalent to the original by the equivalence checker.</div>` : html`<div class="small" style="font-weight:500;color:var(--bad)">Equivalence check FAILED.</div>`}</div></div>
          <div class="grid g2" style="margin-top:16px">
            <div class="card"><h3><span>Before ${App.kindBadge(M.kind)}</span><small>${small(M)}</small></h3><div class="canvas-wrap"><div class="canvas short" id="mBefore"></div></div></div>
            <div class="card"><h3><span>Minimal machine</span><small>${small(R)}</small></h3><div class="canvas-wrap"><div class="canvas short" id="mAfter"></div></div></div>
          </div>
          <div class="card" style="margin-top:16px"><h3><span>Partition refinement rounds</span><small>blocks highlighted in amber contain several equivalent states</small></h3>
            <div class="stack">${r.rounds.map((rd, i) => html`<div><div class="hint" style="font-weight:700;margin-bottom:4px">${i === 0 ? (M.kind === 'moore' ? 'Round 0 — grouped by state output' : 'Round 0 — grouped by output row') : `Round ${i} — split by successor blocks`}</div>${blocks(rd)}</div>`)}
              <div><div class="hint" style="font-weight:700;margin-bottom:4px">Fixed point reached — final blocks become the states of the minimal machine</div></div></div></div>
          <div class="row" style="margin-top:16px"><button class="btn primary" id="mUse" ${r.already_minimal ? 'disabled' : ''}>Use the minimal machine</button><button class="btn" id="mEq">Compare original ↔ minimal</button></div>`);
        self.ds.push(await App.drawMachine($('#mBefore', root), M, { positions: S.positions }));
        const dB = self.ds[0]; const un = (S.stats && S.stats.unreachable_states) || r.removed; dB.markDead(un);
        self.ds.push(await App.drawMachine($('#mAfter', root), R, {}));
        $('#mUse', root).onclick = () => { App.setMachine(R); App.toast('Minimal machine loaded', 'ok'); };
        $('#mEq', root).onclick = () => { S.compareB = R; App.go('equivalence', { b: 'stash' }); };
      } catch (e) { errBox(out, e); }
      this.offs = [App.on('change', (e) => { if (e.detail.kind !== 'move') App.render(); })];
    },
    destroy() { (this.offs || []).forEach((f) => f()); (this.ds || []).forEach((d) => d.destroy()); this.ds = []; },
  });

  /* ======================================================= EQUIVALENCE + COMPARE */
  App.route({
    id: 'equivalence', title: 'Equivalence Checker', icon: '≡', group: 'Verify', label: 'Equivalence & Compare',
    async render(root, params) {
      const self = this; const A = S.M; self.ds = []; self.B = null;
      mount(root, html`
        ${App.pageHead('Machine equivalence checker', 'Two machines are equivalent when every input word produces the same output word. The checker explores the product automaton (BFS) and returns the shortest counterexample, or a bisimulation proof.')}
        ${App.exampleBar('equivalence')}
        <div class="card" style="margin-bottom:16px"><div class="row" style="align-items:end">
          <div><div class="hint" style="font-weight:700;margin-bottom:6px">Machine A</div><span class="chip">${A.name}</span> ${App.kindBadge(A.kind)} <small class="muted">(current machine)</small></div>
          <label class="field" style="min-width:230px">Machine B is …<select class="select" id="eSrc">
            <option value="converted">the converted ${A.kind === 'mealy' ? 'Moore' : 'Mealy'} version of A</option>
            <option value="minimal">the minimised version of A</option>
            <option value="example">a built-in example</option>
            <option value="json">pasted JSON / uploaded file</option></select></label>
          <label class="field" id="eExWrap" style="min-width:260px;display:none">Example<select class="select" id="eEx">${S.examples.map((e) => html`<option value="${e.id}">${e.name}</option>`)}</select></label>
          <button class="btn primary" id="eRun">Check equivalence</button></div>
          <div id="eJsonWrap" style="display:none;margin-top:12px"><textarea class="input" id="eJson" rows="7" placeholder="Paste a machine JSON (same format as Save)…" spellcheck="false"></textarea>
            <div class="row" style="margin-top:6px"><button class="btn small" id="eFile">Upload JSON file…</button><input type="file" id="eFileIn" accept=".json,application/json" hidden></div></div></div>
        <div id="eOut"></div>`);
      const syncSrc = () => { const v = $('#eSrc', root).value; $('#eExWrap', root).style.display = v === 'example' ? '' : 'none'; $('#eJsonWrap', root).style.display = v === 'json' ? '' : 'none'; };
      $('#eSrc', root).onchange = syncSrc;
      $('#eFile', root).onclick = () => $('#eFileIn', root).click();
      $('#eFileIn', root).onchange = async (e) => { const f = e.target.files[0]; if (f) $('#eJson', root).value = await f.text(); };
      if (params.b === 'stash' && S.compareB) { self.B = S.compareB; S.compareB = null; }
      if (params.bex) { $('#eSrc', root).value = 'example'; $('#eEx', root).value = params.bex; syncSrc(); }
      if (params.bsrc) { $('#eSrc', root).value = params.bsrc; syncSrc(); }

      const getB = async () => {
        if (self.B) { const b = self.B; self.B = null; return b; }
        const v = $('#eSrc', root).value;
        if (v === 'converted') return (await api('/convert', { machine: A })).result;
        if (v === 'minimal') return (await api('/minimize', { machine: A })).result;
        if (v === 'example') return (await api('/examples/' + $('#eEx', root).value)).machine;
        let j; try { j = JSON.parse($('#eJson', root).value); } catch (e) { throw new Error('Machine B: invalid JSON.'); }
        return j;
      };

      const run = async () => {
        const out = $('#eOut', root); mount(out, html`<span class="spin"></span>`);
        self.ds.forEach((d) => d.destroy()); self.ds = [];
        try {
          const B = await getB();
          const r = await api('/compare', { a: A, b: B });
          const eq = r.equivalence, st = r.structure, cex = eq.counterexample;
          const alignRows = () => {
            if (!cex) return '';
            const w = cex.input, ta = cex.trace_a, tb = cex.trace_b;
            return html`<div class="tbl-wrap"><table class="tbl"><thead><tr><th>#</th><th>Input</th><th>A: state → state</th><th>A output</th><th>B: state → state</th><th>B output</th></tr></thead><tbody>
              ${w.map((sym, i) => { const last = i === w.length - 1; return html`<tr class="${last ? 'cur' : ''}"><td class="num">${i + 1}</td><td class="mono">${sym}</td>
                <td class="mono">${ta[i] ?? '?'} → ${ta[i + 1] ?? '?'}</td><td class="mono"><b>${cex.output_a[i] ?? '—'}</b></td>
                <td class="mono">${tb[i] ?? '?'} → ${tb[i + 1] ?? '?'}</td><td class="mono"><b>${cex.output_b[i] ?? '—'}</b></td></tr>`; })}
              ${w.length ? '' : html`<tr><td colspan="6" class="muted">Empty input: the initial outputs differ.</td></tr>`}</tbody></table></div>`;
          };
          const rows = [['Type', 'kind'], ['States', 'states'], ['Input symbols', 'inputs'], ['Output symbols', 'outputs'], ['Transitions', 'transitions'], ['Completeness %', 'completeness'], ['Unreachable states', 'unreachable'], ['States after minimisation', 'minimal_states']];
          mount(out, html`
            <div class="banner ${eq.equivalent ? 'ok' : 'bad'}"><span class="big">${eq.equivalent ? '≡' : '≢'}</span><div><b>${eq.equivalent ? 'The machines are EQUIVALENT.' : 'The machines are NOT equivalent.'}</b><div style="font-weight:500">${eq.reason}</div>
              <div class="small" style="font-weight:500">${eq.pairs_explored} reachable state pair(s) explored.</div></div></div>
            ${cex ? html`<div class="card" style="margin-top:16px"><h3><span>Shortest counterexample</span><span class="chip bad">input: ${cex.input_string || 'ε'}</span></h3>
              <p style="margin:0 0 10px">${cex.difference}</p>${alignRows()}
              <div class="row" style="margin-top:12px"><button class="btn" id="eTry">Open this input in the simulator</button></div></div>` : html`<div class="card" style="margin-top:16px"><h3>Proof</h3><p class="muted" style="margin:0 0 8px">Every reachable pair of states was visited and in each pair both machines emit the same output on every input. These pairs form a bisimulation:</p>
              <div class="row">${eq.relation.slice(0, 60).map(([a, b]) => html`<span class="chip">(${a}, ${b})</span>`)}${eq.relation.length > 60 ? html`<span class="muted small">… and ${eq.relation.length - 60} more</span>` : ''}</div></div>`}
            <div class="grid g2" style="margin-top:16px">
              <div class="card"><h3><span>Machine A ${App.kindBadge(A.kind)}</span><small>${A.name}</small></h3><div class="canvas-wrap"><div class="canvas short" id="eA"></div></div></div>
              <div class="card"><h3><span>Machine B ${App.kindBadge(B.kind)}</span><small>${B.name}</small></h3><div class="canvas-wrap"><div class="canvas short" id="eB"></div></div></div></div>
            <div class="card" style="margin-top:16px"><h3>Structural comparison</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>Property</th><th>A</th><th>B</th><th></th></tr></thead><tbody>
              ${rows.map(([l, k]) => html`<tr><td>${l}</td><td class="mono">${st.a[k] ?? '—'}</td><td class="mono">${st.b[k] ?? '—'}</td><td>${st.differences.includes(k) ? html`<span class="badge warn">differs</span>` : html`<span class="badge ok">same</span>`}</td></tr>`)}</tbody></table></div>
              <p class="hint" style="margin-top:8px">Structurally different machines can still be equivalent (for example a Mealy machine and its Moore conversion), and structurally identical machines can differ in a single output.</p></div>`);
          self.ds.push(await App.drawMachine($('#eA', root), A, { positions: S.positions }));
          self.ds.push(await App.drawMachine($('#eB', root), B, {}));
          if ($('#eTry', root)) $('#eTry', root).onclick = () => App.go('simulate', { input: cex.input_string === 'ε' ? '' : cex.input_string });
        } catch (e) { errBox(out, e); }
      };
      $('#eRun', root).onclick = run;
      if (params.b === 'stash' || params.auto || params.bex || params.bsrc) await run();
    },
    destroy() { (this.ds || []).forEach((d) => d.destroy()); this.ds = []; },
  });

  /* ================================================================ ANALYSIS */
  App.route({
    id: 'analysis', title: 'Analysis & Validation', icon: '◎', group: 'Verify', label: 'Analysis & Validation',
    async render(root) {
      const self = this; const M = S.M;
      mount(root, html`${App.pageHead('Reachability analysis & automatic validation', 'Which states can ever be entered, which transitions are missing, and everything the validator found.')}${App.exampleBar('analysis')}<div id="aOut"><span class="spin"></span></div>`);
      const out = $('#aOut', root);
      try {
        const [a, v] = await Promise.all([api('/analyze', { machine: M }), api('/validate', { machine: M })]);
        S.issues = v.issues; S.summary = v.summary; S.stats = v.statistics; App.bus.dispatchEvent(new CustomEvent('validated'));
        const R = a.reachability, C = a.completeness;
        mount(out, html`
          <div class="grid g2">
            <div class="card"><h3><span>State diagram</span><small>dashed grey = unreachable</small></h3><div class="canvas-wrap"><div class="canvas" id="aCanvas"></div></div></div>
            <div class="stack">
              <div class="card"><h3><span>Reachability</span><span class="pill ${R.unreachable.length ? 'bad' : 'ok'}">${R.reachable.length} / ${M.states.length} reachable</span></h3>
                <div class="tbl-wrap" style="max-height:260px"><table class="tbl"><thead><tr><th>State</th><th>Reachable</th><th>Distance</th><th>Shortest word</th></tr></thead><tbody>
                  ${R.rows.map((r) => html`<tr><td class="mono"><b>${r.state}</b></td><td>${r.reachable ? html`<span class="badge ok">yes</span>` : html`<span class="badge bad">no</span>`}</td><td class="num">${r.distance ?? '—'}</td><td class="mono">${r.reachable ? (r.word || 'ε') : '—'}</td></tr>`)}</tbody></table></div>
                ${R.unreachable.length ? html`<p class="hint" style="margin-top:8px;color:var(--bad)">Unreachable state(s) ${R.unreachable.join(', ')} can never influence an output. Minimisation removes them.</p>` : ''}</div>
              <div class="card"><h3><span>Structure</span></h3><div class="row"><span class="muted">Strongly-connected components:</span>${a.sccs.map((c) => html`<span class="chip">{ ${c.join(', ')} }</span>`)}</div>
                <div class="row" style="margin-top:6px"><span class="muted">Absorbing states:</span>${a.absorbing.length ? a.absorbing.map((s) => html`<span class="chip bad">${s}</span>`) : html`<span class="faint">none</span>`}</div></div>
            </div>
          </div>
          <div class="grid g2" style="margin-top:16px">
            <div class="card"><h3><span>Completeness map</span><span class="pill ${C.complete ? 'ok' : 'warn'}">${C.defined} / ${C.total} defined</span></h3>
              ${M.states.length && M.input_alphabet.length ? html`<div class="matrix" style="grid-template-columns:90px repeat(${M.input_alphabet.length},minmax(0,1fr))">
                <div class="hd"></div>${M.input_alphabet.map((x) => html`<div class="hd">${x}</div>`)}
                ${M.states.map((s) => html`<div class="hd" style="text-align:left">${s}</div>${M.input_alphabet.map((x) => { const t = M.transitions.find((q) => q.from === s && q.input === x); return t ? html`<div class="cell" title="${s} —${x}→ ${t.to}">${t.to}${M.kind === 'mealy' ? '/' + t.output : ''}</div>` : html`<div class="cell miss" title="missing transition">missing</div>`; })}`)}</div>`
                : html`<div class="empty">Nothing to show yet.</div>`}
              <p class="hint" style="margin-top:10px">${C.complete ? 'Every (state, symbol) pair has a transition.' : 'Red cells are missing. The simulator never assumes a trap state silently: strict mode stops with an error, trap mode uses an explicit ⊥ state.'}</p></div>
            <div class="card"><h3><span>Validation report</span><span class="pill ${v.summary.errors ? 'bad' : v.summary.warnings ? 'warn' : 'ok'}">${v.summary.errors} error · ${v.summary.warnings} warning · ${v.summary.info} info</span></h3>${App.issuesHtml(v.issues)}</div>
          </div>`);
        self.d = await App.drawMachine($('#aCanvas', root), M, { positions: S.positions });
        self.d.markDead(R.unreachable);
      } catch (e) { errBox(out, e); }
      this.offs = [App.on('change', (e) => { if (e.detail.kind !== 'move') App.render(); })];
    },
    destroy() { (this.offs || []).forEach((f) => f()); if (this.d) this.d.destroy(); this.d = null; },
  });

  /* =================================================================== LOGIC */
  App.route({
    id: 'logic', title: 'Digital-Logic View', icon: '⚡', group: 'Verify', label: 'Digital-Logic View',
    async render(root) {
      const self = this; const M = S.M; self.enc = self.enc || 'binary';
      mount(root, html`${App.pageHead('From state machine to logic gates', 'State assignment, the state table in binary, and minimised next-state / output equations (Quine–McCluskey, don’t-cares for unused codes).',
        html`<div class="seg" id="lEnc"><button data-e="binary" class="${self.enc === 'binary' ? 'on' : ''}">Binary</button><button data-e="gray" class="${self.enc === 'gray' ? 'on' : ''}">Gray</button></div>`)}${App.exampleBar('logic')}<div id="lOut"><span class="spin"></span></div>`);
      $$('#lEnc button', root).forEach((b) => (b.onclick = () => { self.enc = b.dataset.e; App.render(); }));
      const out = $('#lOut', root);
      try {
        const r = await api('/logic', { machine: M, encoding: self.enc });
        const v = r.variables;
        mount(out, html`
          <div class="banner ${r.verified ? 'ok' : 'bad'}"><span class="big">${r.verified ? '✓' : '✗'}</span><div>${r.verified ? 'Equations verified: they reproduce every defined row of the state table.' : 'Verification FAILED: ' + r.mismatches.join('; ')}
            <div class="small" style="font-weight:500">${r.flip_flops} D flip-flop(s) · ${r.bits.input} input bit(s) · ${r.bits.output} output bit(s) · ${r.encoding} state assignment</div></div></div>
          <div class="grid g3" style="margin-top:16px">
            <div class="card"><h3>State codes (${v.state.join('')})</h3><table class="tbl"><tbody>${Object.entries(r.state_codes).map(([s, c]) => html`<tr><td class="mono"><b>${s}</b></td><td class="mono">${c}</td></tr>`)}</tbody></table></div>
            <div class="card"><h3>Input codes (${v.input.join('')})</h3><table class="tbl"><tbody>${Object.entries(r.input_codes).map(([s, c]) => html`<tr><td class="mono"><b>${s}</b></td><td class="mono">${c}</td></tr>`)}</tbody></table></div>
            <div class="card"><h3>Output codes (${v.output.join('')})</h3><table class="tbl"><tbody>${Object.entries(r.output_codes).map(([s, c]) => html`<tr><td class="mono"><b>${s}</b></td><td class="mono">${c}</td></tr>`)}</tbody></table></div>
          </div>
          <div class="grid g2" style="margin-top:16px">
            <div class="card"><h3>Minimised equations</h3><div class="stack">
              ${[...v.next, ...v.output].map((k) => html`<div class="eq"><b>${k}</b><span>=</span><span>${r.equations[k].expr}</span></div>`)}</div>
              <p class="hint" style="margin-top:10px">${v.next.map((k, i) => html`<code>${k}</code> is the input of flip-flop <code>${v.state[i]}</code>. `)} ${M.kind === 'moore' ? 'Moore outputs depend on the state bits only.' : 'Mealy outputs depend on state and input bits.'} ' = complement, · = AND, + = OR.</p></div>
            <div class="card"><h3>State table (binary)</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>State</th><th>Input</th><th>${v.state.join('')}</th><th>${v.input.join('')}</th><th>Next</th><th>${v.next.join('')}</th><th>Out</th><th>${v.output.join('')}</th></tr></thead><tbody>
              ${r.table.map((t) => t.defined ? html`<tr><td class="mono">${t.state}</td><td class="mono">${t.input}</td><td class="mono">${t.q}</td><td class="mono">${t.x}</td><td class="mono">${t.next}</td><td class="mono">${t.d}</td><td class="mono">${t.output}</td><td class="mono">${t.z}</td></tr>` : html`<tr><td class="mono">${t.state}</td><td class="mono">${t.input}</td><td class="mono">${t.q}</td><td class="mono">${t.x}</td><td colspan="4" class="faint">undefined → don’t care</td></tr>`)}</tbody></table></div></div>
          </div>`);
      } catch (e) { errBox(out, e); }
      this.offs = [App.on('change', (e) => { if (e.detail.kind !== 'move') App.render(); })];
    },
    destroy() { (this.offs || []).forEach((f) => f()); },
  });
})();
