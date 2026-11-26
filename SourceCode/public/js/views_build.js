/* views_build.js — Dashboard, Editor, Simulation */
(function () {
  'use strict';
  const { S, html, raw, mount, $, $$, esc, api } = App;
  const tokens = (text) => Array.from(new Set(String(text).split(/[\s,]+/).map((x) => x.trim()).filter(Boolean)));

  /* ready-made demos shown on the dashboard (each loads an example machine, then opens a page) */
  const DEMOS = [
    { id: 'mealy-seq101', icon: '▶', label: 'Mealy 101 detector', sub: 'Step-by-step run, timing diagram, compared with its Moore version', route: 'simulate', params: { input: '1010101', compare: '1' } },
    { id: 'moore-traffic-light', icon: '🚦', label: 'Moore traffic light', sub: 'RED → GREEN → YELLOW with an emergency input', route: 'simulate', params: { input: 't t t e t' } },
    { id: 'mealy-redundant', icon: '⇲', label: 'Minimise a machine', sub: '5 states shrink to 3 (unreachable and equivalent states)', route: 'minimize' },
    { id: 'mealy-seq101', icon: '≡', label: 'Equivalence checker', sub: '101 detector vs parity checker: shortest counterexample', route: 'equivalence', params: { bex: 'mealy-parity' } },
  ];

  /* =============================================================== DASHBOARD */
  App.route({
    id: 'dashboard', title: 'Dashboard', icon: '▦', group: 'Overview', label: 'Dashboard',
    async render(root) {
      const self = this;
      const draw = () => {
        const st = S.stats, M = S.M;
        const kpi = (v, l, s, c) => html`<div class="kpi" style="--kc:${c}"><div class="v">${v}</div><div class="l">${l}</div><div class="s">${s}</div></div>`;
        const deg = st ? st.per_state_degree : {};
        const maxDeg = Math.max(1, M.input_alphabet.length);
        mount(root, html`
          ${App.pageHead('Welcome', 'Pick a machine, run it, then convert, minimise or compare it. Everything here is one click.')}
          <div class="card" style="margin-bottom:16px"><h3><span>Start in 3 easy steps</span></h3>
            <div class="grid g3">
              <div class="step-card"><span class="stepno">1</span><b>Pick a machine</b><span class="muted small">Press one of the demo buttons below, or use “Load example…” at the top.</span></div>
              <div class="step-card"><span class="stepno">2</span><b>Run it</b><span class="muted small">Simulate shows every step, the output and a timing diagram.</span><div class="row"><button class="btn small primary" data-go="simulate">▶ Open Simulate</button></div></div>
              <div class="step-card"><span class="stepno">3</span><b>Explore</b><span class="muted small">Convert Mealy ⇄ Moore, minimise, or check two machines are equal.</span><div class="row"><button class="btn small" data-go="convert">Convert</button><button class="btn small" data-go="minimize">Minimise</button><button class="btn small" data-go="equivalence">Compare</button></div></div>
            </div></div>
          <div class="card" style="margin-bottom:16px;border-color:var(--accent)"><h3><span>★ Quick demos</span><small>one click loads a ready-made machine and opens the right page</small></h3>
            <div class="grid g4">${DEMOS.map((d, i) => html`<button class="btn demo-btn" data-demo="${i}" style="flex-direction:column;align-items:flex-start;gap:3px;padding:12px 14px;white-space:normal;text-align:left"><b>${d.icon} ${d.label}</b><span class="muted small" style="font-weight:500">${d.sub}</span></button>`)}</div></div>
          <div class="card"><h3><span>Your current machine: ${M.name} ${App.kindBadge(M.kind)}</span>${S.summary ? html`<span class="pill ${S.summary.errors ? 'bad' : S.summary.warnings ? 'warn' : 'ok'}">${S.summary.errors ? '✗ ' + S.summary.errors + ' error(s)' : S.summary.warnings ? '⚠ ' + S.summary.warnings + ' warning(s)' : '✓ valid'}</span>` : ''}</h3>
            <div class="row" style="margin-bottom:10px"><span class="chip">${App.plural(M.states.length, 'state')}</span><span class="chip">${App.plural(M.transitions.length, 'transition')}</span><span class="chip">start: ${M.start || '—'}</span><button class="btn small" data-go="editor">✎ Edit diagram</button><button class="btn small" data-go="analysis">Check problems</button></div>
            <div class="canvas-wrap"><div class="canvas short" id="dashCanvas"></div></div>
            <div class="legend"><span><i style="border-color:var(--accent-2)"></i>start state</span><span><i style="border-style:dashed;border-color:var(--faint)"></i>unreachable</span><span>${M.kind === 'mealy' ? 'edge label = input / output' : 'state label = name / output'}</span></div></div>
          <details class="card" style="margin-top:16px"><summary style="cursor:pointer;font-weight:700">More details — statistics and validation</summary>
            <div class="kpis" style="margin-top:14px">
              ${kpi(M.states.length, 'States', st ? `${st.sccs} strongly-connected comp.` : '…', 'var(--accent)')}
              ${kpi(M.transitions.length, 'Transitions', `of ${M.states.length * M.input_alphabet.length} possible`, 'var(--accent-2)')}
              ${kpi(M.input_alphabet.length, 'Input symbols', M.input_alphabet.slice(0, 6).join(' ') || '—', 'var(--mealy)')}
              ${kpi(M.output_alphabet.length, 'Output symbols', M.output_alphabet.slice(0, 6).join(' ') || '—', 'var(--moore)')}
              ${kpi(st ? App.pct(st.completeness) : '…', 'Completeness', st && st.complete ? 'every transition defined' : 'missing transitions', st && st.complete ? 'var(--ok)' : 'var(--warn)')}
              ${kpi(st ? App.pct(st.reachable_ratio) : '…', 'Reachable', st ? `${st.unreachable} unreachable state(s)` : '…', st && st.unreachable ? 'var(--bad)' : 'var(--ok)')}
            </div>
            <div class="grid g2">
              <div>${S.issues ? App.issuesHtml(S.issues) : html`<span class="spin"></span>`}</div>
              <div>${M.states.length ? M.states.slice(0, 12).map((s) => html`<div class="row" style="margin-bottom:7px"><span class="mono" style="width:78px;overflow:hidden;text-overflow:ellipsis">${s}</span><div class="bar" style="flex:1"><i style="width:${((deg[s] || 0) / maxDeg) * 100}%"></i></div><span class="mono small">${deg[s] || 0}</span></div>`) : html`<div class="empty">No states yet</div>`}</div>
            </div></details>
          <h2 style="margin:26px 0 12px;font-size:17px">All example machines</h2>
          <div class="grid g4" id="exGrid"></div>`);
        $$('[data-go]', root).forEach((b) => (b.onclick = () => App.go(b.dataset.go)));
        $$('[data-demo]', root).forEach((b) => (b.onclick = async () => {
          const d = DEMOS[+b.dataset.demo];
          try { await App.loadExample(d.id, { quiet: true }); App.toast('Loaded: ' + d.label, 'ok'); App.go(d.route, d.params); } catch (e) { App.fail(e); }
        }));
        const grid = $('#exGrid', root);
        mount(grid, html`${S.examples.map((e) => html`<div class="card ex-card" data-ex="${e.id}" tabindex="0" role="button"><b>${e.name}</b><div class="row">${App.kindBadge(e.kind)}<small>${App.plural(e.states, 'state')} · ${App.plural(e.transitions, 'transition')}</small></div></div>`)}`);
        $$('[data-ex]', grid).forEach((c) => { const go = async () => { await App.loadExample(c.dataset.ex); }; c.onclick = go; c.onkeydown = (e) => { if (e.key === 'Enter') go(); }; });
        if (self.diagram) self.diagram.destroy();
        self.diagram = null;
        const tok = (self.tok = (self.tok || 0) + 1);
        App.drawMachine($('#dashCanvas', root), M, { positions: S.positions }).then((d) => {
          if (tok !== self.tok) { d.destroy(); return; }
          self.diagram = d; if (st) d.markDead(st.unreachable_states || []);
        });
      };
      this.offs = [App.on('change', (e) => { if (e.detail.kind !== 'move') draw(); }), App.on('validated', draw)];
      draw();
      App.refreshValidation();
    },
    destroy() { (this.offs || []).forEach((f) => f()); if (this.diagram) this.diagram.destroy(); this.diagram = null; },
  });

  /* ================================================================== EDITOR */
  App.route({
    id: 'editor', title: 'Diagram Editor', icon: '✎', group: 'Build', label: 'Diagram Editor',
    async render(root) {
      const self = this;
      self.mode = 'select'; self.pending = null; self.tab = self.tab || 'machine';
      mount(root, html`
        ${App.pageHead('Interactive state-diagram editor', 'Build a Mealy or Moore machine visually. Everything is undoable; the machine is validated as you type.')}
        ${App.exampleBar('editor')}
        <div class="split">
          <div>
            <div class="canvas-wrap"><div class="canvas tall" id="edCanvas"></div>
              <div class="canvas-tools" id="edTools">
                <button class="tool on" data-mode="select" title="Select / move (V)">⬚ Select</button>
                <button class="tool" data-mode="state" title="Click empty space to add a state (S)">◯ State</button>
                <button class="tool" data-mode="edge" title="Click a source state, then a target (T)">→ Transition</button>
                <button class="tool" data-mode="delete" title="Click a state or transition to delete (D)">🗑 Delete</button>
                <span class="sep"></span>
                <button class="tool" id="edLayout" title="Auto-layout (L)">⌗ Auto-layout</button>
                <button class="tool" id="edFit" title="Fit to screen (F)">⤢ Fit</button>
                <button class="tool" id="edPng" title="Download PNG">PNG</button>
                <button class="tool" id="edSvg" title="Download SVG">SVG</button>
              </div>
              <div class="canvas-msg" id="edMsg"></div></div>
            <div class="legend"><span><kbd class="kbd">dbl-click</kbd> empty space = new state</span><span><kbd class="kbd">dbl-click</kbd> state = rename</span><span><kbd class="kbd">Del</kbd> removes selection</span><span><kbd class="kbd">scroll</kbd> zoom</span></div>
          </div>
          <div class="card" id="inspector"></div>
        </div>`);

      const msg = (t) => { $('#edMsg', root).textContent = t || ''; };
      const setMode = (m) => {
        self.mode = m; self.pending && self.d.setClass([self.pending], 'picked', false); self.pending = null;
        $$('#edTools [data-mode]', root).forEach((b) => b.classList.toggle('on', b.dataset.mode === m));
        msg({ state: 'Click on empty canvas to place a new state.', edge: 'Click the source state, then the target state.', delete: 'Click a state or transition to delete it.', select: '' }[m]);
        self.d.cy.autoungrabify(m !== 'select' && m !== 'state');
      };
      self.setMode = setMode;

      const askTransition = async (from, to, existing) => {
        const M = S.M;
        if (!M.input_alphabet.length) { App.toast('Add input symbols first (Machine tab).', 'warn'); return; }
        const used = new Set(M.transitions.filter((t) => t.from === from).map((t) => t.input));
        const free = M.input_alphabet.find((a) => !used.has(a)) || M.input_alphabet[0];
        const ex = existing || { from, to, input: free, output: M.output_alphabet[0] || '0' };
        const sel = (id, list, cur) => html`<select class="select" id="${id}">${list.map((x) => html`<option ${x === cur ? 'selected' : ''}>${x}</option>`)}</select>`;
        const r = await App.modal({
          title: existing ? 'Edit transition' : 'New transition',
          body: html`<div class="grid g2"><label class="field">From${sel('mFrom', M.states, ex.from)}</label><label class="field">To${sel('mTo', M.states, ex.to)}</label></div>
            <label class="field">Input symbol${sel('mIn', M.input_alphabet, ex.input)}</label>
            ${M.kind === 'mealy' ? html`<label class="field">Output symbol (Mealy: output on the transition)<input class="input" id="mOut" list="outList" value="${ex.output ?? ''}"><datalist id="outList">${M.output_alphabet.map((o) => html`<option>${o}</option>`)}</datalist></label>` : html`<p class="hint">Moore machine: outputs belong to the <b>states</b> — set them in the States tab or by double-clicking a state.</p>`}
            <p class="hint">A machine is deterministic: an existing transition for the same (state, input) is replaced.</p>`,
          actions: [{ label: 'Cancel', value: null }, { label: 'Save', primary: true, value: 'form' }],
          read: (el) => ({ from: $('#mFrom', el).value, to: $('#mTo', el).value, input: $('#mIn', el).value, output: $('#mOut', el) ? $('#mOut', el).value.trim() : undefined }),
        });
        if (!r) return;
        if (M.kind === 'mealy' && !r.output) { App.toast('Mealy transitions need an output symbol.', 'warn'); return; }
        if (existing && (existing.from !== r.from || existing.input !== r.input)) App.ops.removeTransition(existing.from, existing.input);
        App.ops.setTransition(r.from, r.input, r.to, r.output);
      };

      const doRename = async (id) => {
        const r = await App.modal({ title: 'Edit state', body: html`<label class="field">Name<input class="input" id="rn" value="${id}"></label>
          ${S.M.kind === 'moore' ? html`<label class="field">Output<input class="input" id="ro" list="oList" value="${S.M.state_outputs[id] ?? ''}"><datalist id="oList">${S.M.output_alphabet.map((o) => html`<option>${o}</option>`)}</datalist></label>` : ''}
          <label class="row"><input type="checkbox" id="rs" ${S.M.start === id ? 'checked' : ''}> Start state</label>`,
          actions: [{ label: 'Cancel', value: null }, { label: 'Save', primary: true, value: 'form' }],
          read: (el) => ({ name: $('#rn', el).value, out: $('#ro', el) ? $('#ro', el).value.trim() : null, start: $('#rs', el).checked }) });
        if (!r) return;
        try {
          if (r.out !== null && r.out !== (S.M.state_outputs[id] ?? '')) App.ops.setStateOutput(id, r.out);
          if (r.start && S.M.start !== id) App.ops.setStart(id);
          App.ops.renameState(id, r.name);
        } catch (e) { App.fail(e); }
      };

      const deleteSelected = () => {
        const sel = self.d.cy.$(':selected').filter((x) => !x.hasClass('ghost'));
        if (!sel.length) return;
        sel.forEach((el) => {
          if (el.isNode()) App.ops.removeState(el.id());
          else (el.data('inputs') || []).forEach((a) => App.ops.removeTransition(el.source().id(), a));
        });
      };
      self.deleteSelected = deleteSelected;

      self.d = new App.Diagram($('#edCanvas', root), {
        interactive: true,
        onBgTap: (pos) => { if (self.mode === 'state') { try { App.ops.addState(null, pos); } catch (e) { App.fail(e); } } },
        onBgDblTap: (pos) => { if (self.mode === 'select') { try { App.ops.addState(null, pos); } catch (e) { App.fail(e); } } },
        onNodeTap: (id) => {
          if (self.mode === 'edge') {
            if (!self.pending) { self.pending = id; self.d.setClass([id], 'picked'); msg(`Source: ${id}. Now click the target state (click the same state for a self-loop).`); }
            else { const from = self.pending; self.d.setClass([from], 'picked', false); self.pending = null; msg('Click the source state, then the target state.'); askTransition(from, id); }
          } else if (self.mode === 'delete') App.ops.removeState(id);
        },
        onEdgeTap: (edge) => {
          const from = edge.source().id(), to = edge.target().id();
          if (self.mode === 'delete') (edge.data('inputs') || []).forEach((a) => App.ops.removeTransition(from, a));
          else if (self.mode === 'select' || self.mode === 'edge') {
            const inputs = edge.data('inputs') || [];
            const t = S.M.transitions.find((x) => x.from === from && x.to === to && inputs.includes(x.input));
            if (t && edge.selected()) askTransition(from, to, Object.assign({}, t));
          }
        },
        onMove: (id, p) => App.edit('move', (M, P) => { P[id] = [Math.round(p.x), Math.round(p.y)]; }, { kind: 'move' }),
      });
      self.d.cy.on('dbltap', 'node', (e) => { if (!e.target.hasClass('ghost')) doRename(e.target.id()); });

      const refreshDiagram = async (fit) => {
        const M = S.M; const pos = Object.assign({}, S.positions);
        const missing = M.states.filter((s) => !pos[s]);
        if (missing.length) {
          try {
            const r = await api('/layout', { machine: M });
            const all = missing.length > M.states.length / 2;
            M.states.forEach((s) => { if (all || !pos[s]) pos[s] = r.positions[s]; });
            S.positions = pos;
          } catch (e) { /* ignore */ }
        }
        self.d.load(App.Diagram.machineElements(M, pos), { fit: fit !== false, start: M.start || null });
        setMode(self.mode);
      };

      /* inspector -------------------------------------------------------- */
      const tabs = [['machine', 'Machine'], ['states', 'States'], ['trans', 'Transitions'], ['tools', 'Generate & import']];
      const drawInspector = () => {
        const M = S.M, el = $('#inspector', root);
        let body = '';
        if (self.tab === 'machine') {
          body = html`<div class="stack">
            <label class="field">Name<input class="input" id="iName" value="${M.name}"></label>
            <div><div class="hint" style="margin-bottom:6px;font-weight:700">Machine type</div><div class="seg" id="iKind"><button data-k="mealy" class="${M.kind === 'mealy' ? 'on' : ''}">Mealy</button><button data-k="moore" class="${M.kind === 'moore' ? 'on' : ''}">Moore</button></div>
              <p class="hint" style="margin-top:6px">${M.kind === 'mealy' ? 'Outputs are attached to transitions: λ : Q × Σ → Δ.' : 'Outputs are attached to states: λ : Q → Δ.'} Switching type keeps states and transitions.</p></div>
            <label class="field">Input alphabet Σ (space/comma separated)<input class="input" id="iIn" value="${M.input_alphabet.join(' ')}"></label>
            <label class="field">Output alphabet Δ<input class="input" id="iOut" value="${M.output_alphabet.join(' ')}"></label>
            <label class="field">Start state<select class="select" id="iStart">${M.states.map((s) => html`<option ${s === M.start ? 'selected' : ''}>${s}</option>`)}</select></label>
            <div class="row"><button class="btn" id="iClear">Clear machine</button><button class="btn" id="iCopy">Copy JSON</button></div></div>`;
        } else if (self.tab === 'states') {
          body = html`<div class="tbl-wrap"><table class="tbl"><thead><tr><th>State</th>${M.kind === 'moore' ? html`<th>Output</th>` : ''}<th>Start</th><th></th></tr></thead><tbody>
            ${M.states.map((s) => html`<tr><td><input data-rn="${s}" value="${s}" aria-label="State name"></td>
              ${M.kind === 'moore' ? html`<td><input data-so="${s}" list="oListI" value="${M.state_outputs[s] ?? ''}" aria-label="Output of ${s}"></td>` : ''}
              <td><input type="radio" name="st" data-st="${s}" ${s === M.start ? 'checked' : ''} aria-label="${s} is start"></td>
              <td><button class="btn small danger" data-del="${s}" aria-label="Delete ${s}">✕</button></td></tr>`)}</tbody></table></div>
            <datalist id="oListI">${M.output_alphabet.map((o) => html`<option>${o}</option>`)}</datalist>
            <div class="row" style="margin-top:10px"><button class="btn primary" id="iAddState">+ Add state</button></div>`;
        } else if (self.tab === 'trans') {
          const sel = (cls, list, cur, attrs) => html`<select ${raw(attrs)} class="${cls}">${list.map((x) => html`<option ${x === cur ? 'selected' : ''}>${x}</option>`)}</select>`;
          body = html`<div class="tbl-wrap"><table class="tbl"><thead><tr><th>From</th><th>Input</th><th>To</th>${M.kind === 'mealy' ? html`<th>Out</th>` : ''}<th></th></tr></thead><tbody>
            ${M.transitions.map((t, i) => html`<tr>
              <td>${sel('', M.states, t.from, `data-ti="${i}" data-f="from"`)}</td><td>${sel('', M.input_alphabet.includes(t.input) ? M.input_alphabet : [t.input, ...M.input_alphabet], t.input, `data-ti="${i}" data-f="input"`)}</td>
              <td>${sel('', M.states, t.to, `data-ti="${i}" data-f="to"`)}</td>${M.kind === 'mealy' ? html`<td><input data-ti="${i}" data-f="output" value="${t.output ?? ''}" style="width:64px"></td>` : ''}
              <td><button class="btn small danger" data-td="${i}" aria-label="Delete transition">✕</button></td></tr>`)}</tbody></table></div>
            <div class="row" style="margin-top:10px"><button class="btn primary" id="iAddTrans">+ Add transition</button><button class="btn" id="iTrap" title="Explicitly add a trap state for every missing transition">Complete with trap state</button></div>
            <p class="hint">Missing transitions are never assumed silently. Either leave them (strict mode reports an error when reached), choose the “trap” policy while simulating, or create an explicit trap state here.</p>`;
        } else {
          body = html`<div class="stack">
            <div class="card" style="background:var(--surface-2)"><h3>Sequence-detector generator</h3>
              <div class="grid g2"><label class="field">Pattern<input class="input" id="gPat" value="1011"></label>
                <label class="field">Type<select class="select" id="gKind"><option value="mealy">Mealy</option><option value="moore">Moore</option></select></label></div>
              <label class="row" style="margin:8px 0"><input type="checkbox" id="gOv" checked> Overlapping detections</label>
              <button class="btn primary" id="gGo">Generate &amp; load</button></div>
            <div class="card" style="background:var(--surface-2)"><h3>Import / export</h3>
              <div class="row"><button class="btn" id="tLoad">Open file (.json / JFLAP .jff)</button><button class="btn" id="tJff">Export JFLAP</button><button class="btn" id="tDot">Export DOT</button></div></div>
            <div class="card" style="background:var(--surface-2)"><h3>Raw JSON</h3><textarea class="input" id="rawJson" rows="9" spellcheck="false">${JSON.stringify(Object.assign({}, M), null, 1)}</textarea>
              <div class="row" style="margin-top:8px"><button class="btn" id="rawApply">Apply JSON</button></div></div></div>`;
        }
        mount(el, html`<div class="tabs" role="tablist">${tabs.map(([k, l]) => html`<button role="tab" data-tab="${k}" class="${self.tab === k ? 'on' : ''}">${l}</button>`)}</div>${body}`);
        wireInspector(el);
      };

      const guard = (fn) => (...a) => { try { return fn(...a); } catch (e) { App.fail(e); drawInspector(); } };
      const wireInspector = (el) => {
        $$('[data-tab]', el).forEach((b) => (b.onclick = () => { self.tab = b.dataset.tab; drawInspector(); }));
        const on = (sel, ev, fn) => $$(sel, el).forEach((n) => n.addEventListener(ev, guard(fn)));
        on('#iName', 'change', (e) => App.ops.rename(e.target.value.trim()));
        on('#iKind button', 'click', (e) => App.ops.setKind(e.target.dataset.k));
        on('#iIn', 'change', (e) => App.ops.setAlphabet('in', tokens(e.target.value)));
        on('#iOut', 'change', (e) => App.ops.setAlphabet('out', tokens(e.target.value)));
        on('#iStart', 'change', (e) => App.ops.setStart(e.target.value));
        on('#iClear', 'click', async () => { if (await App.confirm('Clear machine?', 'All states and transitions will be removed (you can undo).', 'Clear')) App.setMachine(Object.assign(App.blankMachine(), { kind: S.M.kind, name: S.M.name })); });
        on('#iCopy', 'click', async () => { try { await navigator.clipboard.writeText(JSON.stringify(S.M, null, 2)); App.toast('JSON copied', 'ok'); } catch (e) { App.toast('Clipboard blocked — use Save instead', 'warn'); } });
        on('[data-rn]', 'change', (e) => App.ops.renameState(e.target.dataset.rn, e.target.value));
        on('[data-so]', 'change', (e) => App.ops.setStateOutput(e.target.dataset.so, e.target.value.trim()));
        on('[data-st]', 'change', (e) => App.ops.setStart(e.target.dataset.st));
        on('[data-del]', 'click', (e) => App.ops.removeState(e.target.dataset.del));
        on('#iAddState', 'click', () => App.ops.addState());
        on('[data-ti]', 'change', (e) => { const i = +e.target.dataset.ti, f = e.target.dataset.f; App.edit('edit transition', (M) => { const t = M.transitions[i]; t[f] = e.target.value.trim(); if (f === 'output' && t.output && !M.output_alphabet.includes(t.output)) M.output_alphabet.push(t.output); }); });
        on('[data-td]', 'click', (e) => App.edit('delete transition', (M) => { M.transitions.splice(+e.target.dataset.td, 1); }));
        on('#iAddTrans', 'click', () => { if (S.M.states.length) askTransition(S.M.states[0], S.M.states[0]); else App.toast('Add a state first', 'warn'); });
        on('#iTrap', 'click', async () => {
          const M = S.M; const missing = [];
          M.states.forEach((s) => M.input_alphabet.forEach((a) => { if (!M.transitions.some((t) => t.from === s && t.input === a)) missing.push([s, a]); }));
          if (!missing.length) return App.toast('The machine is already complete.', 'ok');
          if (!(await App.confirm('Add explicit trap state?', `This adds a state “TRAP” (output ⊥) and routes ${missing.length} missing transition(s) to it.`, 'Add trap'))) return;
          App.edit('complete with trap', (m, P) => {
            const trap = m.states.includes('TRAP') ? 'TRAP' : (m.states.push('TRAP'), 'TRAP');
            if (!m.output_alphabet.includes('⊥')) m.output_alphabet.push('⊥');
            if (m.kind === 'moore') m.state_outputs[trap] = '⊥';
            const add = (s, a) => m.transitions.push(m.kind === 'mealy' ? { from: s, input: a, to: trap, output: '⊥' } : { from: s, input: a, to: trap });
            missing.forEach(([s, a]) => add(s, a));
            m.input_alphabet.forEach((a) => { if (!m.transitions.some((t) => t.from === trap && t.input === a)) add(trap, a); });
          });
        });
        on('#gGo', 'click', async () => {
          const r = await api('/generate/detector', { pattern: $('#gPat', el).value.trim(), kind: $('#gKind', el).value, overlapping: $('#gOv', el).checked });
          App.setMachine(r.machine); App.toast('Detector generated', 'ok');
        });
        on('#tLoad', 'click', () => $('#fileInput').click());
        on('#tJff', 'click', async () => { const r = await api('/export', { machine: S.M, format: 'jff' }); App.download(r.filename, r.text, r.mime); });
        on('#tDot', 'click', async () => { const r = await api('/export', { machine: S.M, format: 'dot' }); App.download(r.filename, r.text, r.mime); });
        on('#rawApply', 'click', () => {
          let j; try { j = JSON.parse($('#rawJson', el).value); } catch (e) { throw new Error('Invalid JSON: ' + e.message); }
          if (!j || !['mealy', 'moore'].includes(j.kind)) throw new Error('JSON needs "kind": "mealy" or "moore".');
          App.setMachine(j, S.positions); App.toast('JSON applied', 'ok');
        });
      };

      /* toolbar */
      $$('#edTools [data-mode]', root).forEach((b) => (b.onclick = () => setMode(b.dataset.mode)));
      $('#edLayout', root).onclick = async () => { App.edit('auto-layout', (M, P) => { Object.keys(P).forEach((k) => delete P[k]); }); };
      $('#edFit', root).onclick = () => self.d.fit();
      $('#edPng', root).onclick = () => App.downloadUrl(App.slug(S.M.name) + '.png', self.d.png());
      $('#edSvg', root).onclick = async () => { try { const r = await api('/export', { machine: S.M, format: 'svg', theme: document.documentElement.dataset.theme }); App.download(r.filename, r.text, r.mime); } catch (e) { App.fail(e); } };

      self.key = (e) => {
        if (/input|textarea|select/i.test(e.target.tagName)) return;
        const k = e.key.toLowerCase();
        if (k === 'delete' || k === 'backspace') { deleteSelected(); e.preventDefault(); }
        else if (!e.metaKey && !e.ctrlKey) {
          const m = { v: 'select', s: 'state', t: 'edge', d: 'delete' }[k];
          if (m) setMode(m); else if (k === 'f') self.d.fit(); else if (k === 'l') $('#edLayout', root).click(); else if (k === 'escape') setMode('select');
        }
      };
      document.addEventListener('keydown', self.key);

      self.offs = [App.on('change', async (e) => { if (e.detail.kind === 'move') return; await refreshDiagram(false); drawInspector(); })];
      drawInspector();
      await refreshDiagram(true);
    },
    destroy() { (this.offs || []).forEach((f) => f()); document.removeEventListener('keydown', this.key); if (this.d) this.d.destroy(); this.d = null; },
  });

  /* =============================================================== SIMULATE */
  const timingSvg = (res, M, cursor) => {
    const n = res.input.length, moore = M.kind === 'moore';
    const cols = n + 1, cw = 64, lx = 78, rowH = 40, W = lx + cols * cw + 14, H = 4 * rowH + 28;
    const states = res.state_path; // length n+1 (or fewer on error)
    const outs = {}; res.steps.forEach((s) => { outs[s.index] = s.output; });
    const binary = Object.values(outs).every((o) => o === '0' || o === '1') && Object.keys(outs).length;
    const col = getComputedStyle(document.documentElement);
    const c = (v) => col.getPropertyValue(v).trim();
    const rows = ['clk', 'input', 'state', 'output'];
    let g = `<rect width="${W}" height="${H}" fill="none"/>`;
    // current column highlight
    const cur = moore ? cursor - 1 : cursor; // column index for the last revealed step
    if (cur >= 0 && cur < cols) g += `<rect x="${lx + cur * cw}" y="2" width="${cw}" height="${H - 6}" fill="${c('--warn')}" opacity=".13" rx="6"/>`;
    rows.forEach((r, i) => { g += `<text x="8" y="${i * rowH + 28}" fill="${c('--muted')}" font-size="12" font-weight="700" font-family="ui-monospace,monospace">${r}</text>`; });
    for (let t = 0; t < cols; t++) {
      const x = lx + t * cw;
      // clock
      g += `<path d="M${x} ${28} h${cw / 2} v-16 h${cw / 2} v16" fill="none" stroke="${c('--faint')}" stroke-width="1.6"/>`;
      // input
      const sym = t === 0 ? '' : res.input[t - 1];
      if (t > 0) g += `<rect x="${x + 4}" y="${rowH + 8}" width="${cw - 8}" height="22" rx="5" fill="${c('--surface-3')}" stroke="${c('--border-strong')}"/><text x="${x + cw / 2}" y="${rowH + 24}" text-anchor="middle" fill="${c('--text')}" font-size="12" font-family="ui-monospace,monospace">${esc(sym)}</text>`;
      // state
      if (states[t] !== undefined) g += `<rect x="${x + 4}" y="${2 * rowH + 8}" width="${cw - 8}" height="22" rx="5" fill="${c('--surface-3')}" stroke="${c('--accent')}"/><text x="${x + cw / 2}" y="${2 * rowH + 24}" text-anchor="middle" fill="${c('--text')}" font-size="12" font-family="ui-monospace,monospace">${esc(states[t].length > 7 ? states[t].slice(0, 6) + '…' : states[t])}</text>`;
      // output
      if (outs[t] !== undefined) {
        const y = 3 * rowH + 8;
        if (binary) {
          const hi = outs[t] === '1', yy = hi ? y + 2 : y + 24;
          const prev = outs[t - 1];
          const py = prev === undefined ? yy : (prev === '1' ? y + 2 : y + 24);
          g += `<path d="M${x} ${py} L${x} ${yy} L${x + cw} ${yy}" fill="none" stroke="${c('--accent-2')}" stroke-width="2.2"/><text x="${x + cw / 2}" y="${hi ? y + 20 : y + 16}" text-anchor="middle" fill="${c('--text')}" font-size="11" font-family="ui-monospace,monospace">${esc(outs[t])}</text>`;
        } else g += `<rect x="${x + 4}" y="${y}" width="${cw - 8}" height="22" rx="5" fill="${c('--surface-3')}" stroke="${c('--accent-2')}"/><text x="${x + cw / 2}" y="${y + 16}" text-anchor="middle" fill="${c('--text')}" font-size="11" font-family="ui-monospace,monospace">${esc(outs[t].length > 8 ? outs[t].slice(0, 7) + '…' : outs[t])}</text>`;
      }
    }
    return `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Timing diagram of clock, input, state and output">${g}</svg>`;
  };

  App.route({
    id: 'simulate', title: 'Simulator & Debugger', icon: '▶', group: 'Build', label: 'Simulate & Debug',
    async render(root, params) {
      const self = this;
      self.cursor = 0; self.res = null; self.timer = null;
      const M0 = S.M;
      const demo = params.input ?? (S.demoInput || M0.input_alphabet.concat(M0.input_alphabet).slice(0, 6).join(M0.input_alphabet.some((a) => a.length > 1) ? ' ' : ''));
      mount(root, html`
        ${App.pageHead('Step-by-step simulation & debugger', 'Run a string through the machine, step forwards and backwards, set breakpoints and watch the timing diagram.')}
        ${App.exampleBar('simulate')}
        <div class="split">
          <div class="stack">
            <div class="card">
              <div class="row" style="align-items:end">
                <label class="field" style="flex:1;min-width:220px">Input string (ε = empty${M0.input_alphabet.some((a) => a.length > 1) ? '; separate symbols with spaces' : ''})<input class="input mono" id="sInput" value="${demo}" autocomplete="off" spellcheck="false"></label>
                <label class="field">Missing transition<select class="select" id="sPolicy"><option value="strict">strict — stop with error</option><option value="trap">trap — go to ⊥</option></select></label>
                <button class="btn primary" id="sRun">▶ Run</button>
              </div>
              <div class="row" style="margin-top:12px">
                <button class="btn" id="sReset" title="Back to start (Home)">⏮ Reset</button>
                <button class="btn" id="sBack" title="Step back (←)">◀ Back</button>
                <button class="btn good" id="sStep" title="Step forward (→)">Step ▶</button>
                <button class="btn" id="sPlay" title="Play / pause (Space)">⏵ Play</button>
                <button class="btn" id="sEnd" title="Jump to end (End)">⏭ End</button>
                <label class="row small muted" style="margin-left:auto">speed <input type="range" id="sSpeed" min="150" max="1500" value="650" step="50" aria-label="Playback speed"></label>
              </div>
              <div class="row" style="margin-top:12px">
                <label class="field" style="width:170px">Break when state =<select class="select" id="bpState"><option value="">(none)</option>${M0.states.map((s) => html`<option>${s}</option>`)}</select></label>
                <label class="field" style="width:150px">Break when output =<input class="input mono" id="bpOut" placeholder="e.g. 1"></label>
                <label class="row small" style="margin-top:18px"><input type="checkbox" id="sCompare"> Compare with the converted ${M0.kind === 'mealy' ? 'Moore' : 'Mealy'} machine</label>
              </div>
            </div>
            <div id="sError"></div>
            <div class="card"><h3><span>${M0.name}</span>${App.kindBadge(M0.kind)}</h3>
              <div class="canvas-wrap"><div class="canvas" id="sCanvas"></div></div></div>
          </div>
          <div class="stack">
            <div class="card"><h3>Watch</h3><div class="watch" id="sWatch"></div>
              <div style="margin-top:12px"><div class="hint" style="margin-bottom:6px;font-weight:700">Output so far</div><div class="out-display" id="sOut"></div></div></div>
            <div class="card"><h3><span>Execution trace</span><small id="sTraceInfo"></small></h3><div class="tbl-wrap" style="max-height:340px" id="sTrace"></div></div>
          </div>
        </div>
        <div class="card" style="margin-top:16px"><h3><span>Timing diagram</span><small>${M0.kind === 'moore' ? 'Moore: output belongs to the state in the same column → n + 1 outputs' : 'Mealy: output is produced by the transition into the column → n outputs'}</small></h3><div class="timing" id="sTiming"></div></div>
        <div id="sCompareBox" style="margin-top:16px"></div>`);

      $('#sPolicy', root).value = params.policy || 'strict';
      self.d = await App.drawMachine($('#sCanvas', root), M0, { positions: S.positions });

      const stateAt = (c) => (c === 0 ? M0.start : self.res.steps[c - 1].state_after);
      const resetCursor = () => { self.cursor = M0.kind === 'moore' && self.res && self.res.steps.length ? 1 : 0; };

      const paint = () => {
        const r = self.res; if (!r) return;
        const c = self.cursor, steps = r.steps;
        const cur = c === 0 ? M0.start : steps[c - 1].state_after;
        const last = c > 0 ? steps[c - 1] : null;
        const visited = [M0.start, ...steps.slice(0, c).map((s) => s.state_after)].filter((s) => s !== '⊥');
        self.d.highlight({ state: cur === '⊥' ? null : cur, from: last && last.index > 0 ? last.state_before : null, to: last && last.index > 0 ? last.state_after : null, visited });
        mount($('#sWatch', root), html`<div><small>Current state</small><b>${cur}</b></div><div><small>Step</small><b>${c} / ${steps.length}</b></div>
          <div><small>Last input</small><b>${last && last.symbol != null ? last.symbol : '—'}</b></div><div><small>Last output</small><b>${last ? last.output : '—'}</b></div>`);
        const outs = steps.map((s) => s.output); const multi = outs.some((o) => String(o).length > 1);
        mount($('#sOut', root), outs.length ? html`${outs.map((o, i) => html`<span class="${i < c - 1 ? '' : i === c - 1 ? 'now' : 'dim'}">${o}${multi ? ' ' : ''}</span>`)}` : html`<span class="dim">ε (no output)</span>`);
        mount($('#sTraceInfo', root), html`${r.kind === 'moore' ? `${steps.length} outputs for ${r.input.length} inputs (n + 1)` : `${steps.length} outputs for ${r.input.length} inputs (n)`}`);
        mount($('#sTrace', root), html`<table class="tbl"><thead><tr><th>#</th><th>From</th><th>Read</th><th>To</th><th>Output</th><th>Note</th></tr></thead><tbody>
          ${steps.map((s, i) => html`<tr class="${i === c - 1 ? 'cur' : i < c - 1 ? 'done' : ''}" style="${i >= c ? 'opacity:.4' : ''}"><td class="num">${s.index}</td><td class="mono">${s.state_before ?? '—'}</td><td class="mono">${s.symbol ?? '(start)'}</td><td class="mono">${s.state_after}</td><td class="mono"><b>${s.output}</b></td><td class="small muted">${s.note}</td></tr>`)}</tbody></table>`);
        $('#sTiming', root).innerHTML = timingSvg(r, M0, c);
        $('#sBack', root).disabled = c <= (M0.kind === 'moore' ? 1 : 0);
        $('#sStep', root).disabled = c >= steps.length;
        $('#sEnd', root).disabled = c >= steps.length;
        const cr = $('.cur', $('#sTrace', root)); if (cr) cr.scrollIntoView({ block: 'nearest' });
      };

      const run = async () => {
        stop();
        try {
          const res = await api('/simulate', { machine: S.M, input: $('#sInput', root).value, policy: $('#sPolicy', root).value });
          self.res = res; resetCursor();
          mount($('#sError', root), res.error ? html`<div class="banner bad"><span class="big">⚠</span><div><b>Run stopped at step ${res.error.step}.</b><div style="font-weight:500">${res.error.message}</div><div class="small" style="font-weight:500;opacity:.9">The partial trace up to the error is shown below.</div></div></div>`
            : res.policy === 'trap' && res.final_state === '⊥' ? html`<div class="banner warn"><span class="big">⊥</span><div>The machine entered the implicit trap state (a transition was missing).</div></div>` : '');
          paint(); if (cmpOn()) compare();
        } catch (e) { App.fail(e); }
      };
      const stop = () => { if (self.timer) { clearInterval(self.timer); self.timer = null; $('#sPlay', root).textContent = '⏵ Play'; } };
      const hitBreak = () => {
        const r = self.res, c = self.cursor; if (!r || c === 0) return false;
        const st = $('#bpState', root).value, ob = $('#bpOut', root).value.trim(), s = r.steps[c - 1];
        return (st && s.state_after === st) || (ob && s.output === ob);
      };
      const step = (auto) => {
        if (!self.res) return run();
        if (self.cursor < self.res.steps.length) { self.cursor++; paint(); if (auto && hitBreak()) { stop(); App.toast('Breakpoint hit', 'warn'); } }
        if (self.cursor >= self.res.steps.length) stop();
      };
      const play = () => {
        if (self.timer) return stop();
        if (!self.res) return run().then(play);
        if (self.cursor >= self.res.steps.length) resetCursor();
        $('#sPlay', root).textContent = '⏸ Pause';
        const tick = () => step(true);
        self.timer = setInterval(tick, +$('#sSpeed', root).value);
      };
      $('#sSpeed', root).oninput = () => { if (self.timer) { stop(); play(); } };
      $('#sRun', root).onclick = run;
      $('#sReset', root).onclick = () => { stop(); if (self.res) { resetCursor(); paint(); } };
      $('#sBack', root).onclick = () => { stop(); if (self.res && self.cursor > (M0.kind === 'moore' ? 1 : 0)) { self.cursor--; paint(); } };
      $('#sStep', root).onclick = () => { stop(); step(false); };
      $('#sPlay', root).onclick = play;
      $('#sEnd', root).onclick = () => { stop(); if (self.res) { self.cursor = self.res.steps.length; paint(); } };
      $('#sInput', root).addEventListener('keydown', (e) => { if (e.key === 'Enter') run(); });

      /* compare run ------------------------------------------------------ */
      const cmpOn = () => $('#sCompare', root).checked;
      const compare = async () => {
        const box = $('#sCompareBox', root);
        if (!cmpOn()) { box.innerHTML = ''; return; }
        try {
          const r = await api('/simulate/compare', { machine: S.M, input: $('#sInput', root).value, policy: $('#sPolicy', root).value });
          const A = r.a, B = r.b, n = A.input.length;
          const outA = A.steps.map((s) => s.output), outB = B.steps.map((s) => s.output);
          const moore = A.kind === 'moore';
          const mooreRes = moore ? A : B, mealyRes = moore ? B : A;
          mount(box, html`<div class="card"><h3><span>Mealy vs Moore on the same input</span><small>${A.kind} (current) vs ${B.kind} (converted)</small></h3>
            <div class="callout" style="margin-bottom:12px">Input length n = <b>${n}</b>. The Mealy machine emits <b>${mealyRes.outputs.length}</b> output(s) (one per input symbol); the Moore machine emits <b>${mooreRes.outputs.length}</b> (its start-state output comes first). Apart from that initial Moore output the two output strings are identical: Mealy <code>${mealyRes.output_string || 'ε'}</code> · Moore <code>${mooreRes.output_string || 'ε'}</code>.</div>
            <div class="tbl-wrap"><table class="tbl"><thead><tr><th>#</th><th>Read</th><th>${A.kind} state</th><th>${A.kind} out</th><th>${B.kind} state</th><th>${B.kind} out</th></tr></thead><tbody>
            ${Array.from({ length: n + 1 }, (_, i) => { const a = A.steps.find((x) => x.index === i), b = B.steps.find((x) => x.index === i); if (!a && !b) return ''; return html`<tr><td class="num">${i}</td><td class="mono">${(a || b).symbol ?? '(start)'}</td><td class="mono">${a ? a.state_after : '—'}</td><td class="mono"><b>${a ? a.output : '—'}</b></td><td class="mono">${b ? b.state_after : '—'}</td><td class="mono"><b>${b ? b.output : '—'}</b></td></tr>`; })}</tbody></table></div></div>`);
        } catch (e) { box.innerHTML = ''; App.fail(e); }
      };
      $('#sCompare', root).onchange = compare;

      self.key = (e) => {
        if (/input|textarea|select/i.test(e.target.tagName)) return;
        if (e.key === 'ArrowRight') { $('#sStep', root).click(); e.preventDefault(); }
        else if (e.key === 'ArrowLeft') { $('#sBack', root).click(); e.preventDefault(); }
        else if (e.key === ' ') { play(); e.preventDefault(); }
        else if (e.key === 'Home') $('#sReset', root).click(); else if (e.key === 'End') $('#sEnd', root).click();
      };
      document.addEventListener('keydown', self.key);
      self.offs = [App.on('change', (e) => { if (e.detail.kind !== 'move') { stop(); App.render(); } })];
      if (params.run !== '0') await run();
      if (params.compare) { $('#sCompare', root).checked = true; await compare(); }
      if (params.step && self.res) { self.cursor = Math.min(self.res.steps.length, Math.max(M0.kind === 'moore' ? 1 : 0, +params.step)); paint(); }
    },
    destroy() { if (this.timer) clearInterval(this.timer); this.timer = null; (this.offs || []).forEach((f) => f()); document.removeEventListener('keydown', this.key); if (this.d) this.d.destroy(); this.d = null; },
  });
})();
