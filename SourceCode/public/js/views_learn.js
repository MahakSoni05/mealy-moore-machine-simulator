/* views_learn.js — FA toolkit, Real-world applications, Quiz, Test lab & export, Theory & about */
(function () {
  'use strict';
  const { S, html, raw, mount, $, $$, esc, api } = App;
  const words = (t) => String(t).split(/[\s,]+/).filter(Boolean);

  /* ============================================================ FA TOOLKIT */
  const SAMPLE_NFA = { kind: 'nfa', name: 'NFA: strings ending in 01', states: ['p', 'q', 'r'], alphabet: ['0', '1'], start: 'p', finals: ['r'],
    transitions: [{ from: 'p', symbol: '0', to: 'p' }, { from: 'p', symbol: '1', to: 'p' }, { from: 'p', symbol: '0', to: 'q' }, { from: 'q', symbol: '1', to: 'r' }] };
  const SAMPLE_DFA = { kind: 'dfa', name: 'Redundant DFA', states: ['A', 'B', 'C', 'D', 'E', 'F', 'G'], alphabet: ['0', '1'], start: 'A', finals: ['C', 'D', 'E'],
    transitions: [['A', '0', 'B'], ['A', '1', 'C'], ['B', '0', 'A'], ['B', '1', 'D'], ['C', '0', 'E'], ['C', '1', 'F'], ['D', '0', 'E'], ['D', '1', 'F'], ['E', '0', 'E'], ['E', '1', 'F'], ['F', '0', 'F'], ['F', '1', 'F'], ['G', '0', 'A'], ['G', '1', 'B']].map(([from, symbol, to]) => ({ from, symbol, to })) };

  App.route({
    id: 'toolkit', title: 'Finite-Automata Toolkit', icon: '⚙', group: 'Learn', label: 'FA Toolkit (RE · NFA · DFA)',
    async render(root) {
      const self = this; self.ds = []; self.tab = self.tab || 'regex';
      const clear = () => { self.ds.forEach((d) => d.destroy()); self.ds = []; };
      mount(root, html`${App.pageHead('Finite-automata toolkit', 'Supporting module: regular expression → ε-NFA (Thompson) → DFA (subset construction) → minimal DFA. The same engine that powers the Mealy/Moore checks.')}
        <div class="tabs"><button data-t="regex" class="${self.tab === 'regex' ? 'on' : ''}">Regex → Automata</button><button data-t="custom" class="${self.tab === 'custom' ? 'on' : ''}">Custom NFA / DFA</button></div><div id="tkBody"></div>`);
      $$('.tabs [data-t]', root).forEach((b) => (b.onclick = () => { self.tab = b.dataset.t; App.render(); }));
      const body = $('#tkBody', root);
      const faCard = (title, F, id, extra) => html`<div class="card"><h3><span>${title}</span><small>${F.states.length} states${extra || ''}</small></h3><div class="canvas-wrap"><div class="canvas short" id="${id}"></div></div></div>`;

      if (self.tab === 'regex') {
        mount(body, html`<div class="card"><div class="row" style="align-items:end"><label class="field" style="flex:1;min-width:240px">Regular expression<input class="input mono" id="rx" value="${self.rx || '(a|b)*abb'}" spellcheck="false"></label>
          <label class="field" style="flex:1;min-width:240px">Test words (space separated, ε = empty)<input class="input mono" id="rxw" value="${self.rxw || 'abb aabb ab babb ε'}" spellcheck="false"></label>
          <button class="btn primary" id="rxGo">Build automata</button></div>
          <p class="hint" style="margin-top:8px">Syntax: letters/digits, <code>|</code> union, juxtaposition = concatenation, <code>*</code> <code>+</code> <code>?</code>, <code>( )</code>, <code>ε</code>.</p>
          <div class="row" id="rxEx">${['(a|b)*abb', 'a*b*', '(ab)+', 'a(b|c)*d', '(aa|b)*', '(a|ε)b'].map((x) => html`<button class="btn small" data-rx="${x}">${x}</button>`)}</div></div><div id="rxOut" style="margin-top:16px"></div>`);
        const go = async () => {
          clear(); self.rx = $('#rx', root).value; self.rxw = $('#rxw', root).value;
          const out = $('#rxOut', root); mount(out, html`<span class="spin"></span>`);
          try {
            const r = await api('/fa/regex', { regex: self.rx, words: words(self.rxw) });
            mount(out, html`<div class="grid g3">${faCard('ε-NFA (Thompson)', r.nfa, 'fNfa')}${faCard('DFA (subset construction)', r.dfa, 'fDfa')}${faCard('Minimal DFA', r.min, 'fMin')}</div>
              <div class="grid g2" style="margin-top:16px">
                <div class="card"><h3>Subset construction table</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>DFA state</th><th>NFA states</th><th>Final</th>${r.dfa.alphabet.map((a) => html`<th>on ${a}</th>`)}</tr></thead><tbody>
                  ${r.table.map((t) => html`<tr><td class="mono"><b>${t.dfa_state}</b></td><td class="mono small">${t.nfa_states}</td><td>${t.final ? html`<span class="badge ok">yes</span>` : ''}</td>${r.dfa.alphabet.map((a) => html`<td class="mono">${t.moves[a].dfa_state}</td>`)}</tr>`)}</tbody></table></div></div>
                <div class="stack"><div class="card"><h3>Acceptance tests</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>Word</th><th>ε-NFA</th><th>Minimal DFA</th></tr></thead><tbody>
                  ${r.tests.map((t) => t.error ? html`<tr><td class="mono">${t.word}</td><td colspan="2" class="small" style="color:var(--bad)">${t.error}</td></tr>` : html`<tr><td class="mono">${t.word}</td><td><span class="badge ${t.nfa_accepted ? 'ok' : 'bad'}">${t.nfa_accepted ? 'accept' : 'reject'}</span></td><td><span class="badge ${t.accepted ? 'ok' : 'bad'}">${t.accepted ? 'accept' : 'reject'}</span></td></tr>`)}</tbody></table></div></div>
                  <div class="card"><h3>Minimisation rounds</h3>${r.rounds.map((rd, i) => html`<div class="row" style="margin-bottom:6px"><span class="muted small" style="width:60px">Round ${i}</span>${rd.map((b) => html`<span class="chip ${b.length > 1 ? 'on' : ''}">{ ${b.join(', ')} }</span>`)}</div>`)}</div></div></div>`);
            self.ds.push(App.drawFA($('#fNfa', root), r.nfa), App.drawFA($('#fDfa', root), r.dfa), App.drawFA($('#fMin', root), r.min));
          } catch (e) { mount(out, html`<div class="banner bad"><span class="big">⚠</span><div>${e.message}</div></div>`); }
        };
        $('#rxGo', root).onclick = go; $('#rx', root).addEventListener('keydown', (e) => { if (e.key === 'Enter') go(); });
        $$('[data-rx]', root).forEach((b) => (b.onclick = () => { $('#rx', root).value = b.dataset.rx; go(); }));
        go();
      } else {
        mount(body, html`<div class="grid g2"><div class="card"><h3>Automaton (JSON)</h3><textarea class="input" id="faJson" rows="14" spellcheck="false">${JSON.stringify(self.fa || SAMPLE_NFA, null, 1)}</textarea>
          <div class="row" style="margin-top:10px"><button class="btn" id="faNfa">Load sample NFA</button><button class="btn" id="faDfa">Load sample DFA</button></div>
          <div class="row" style="margin-top:10px"><button class="btn primary" id="faToDfa">NFA → DFA</button><button class="btn good" id="faMin">Minimise DFA</button></div>
          <div class="row" style="margin-top:10px"><input class="input mono" id="faWord" placeholder="test word" style="flex:1"><button class="btn" id="faTest">Test word</button></div><div id="faRes" style="margin-top:8px"></div></div>
          <div class="stack"><div class="card"><h3>Input automaton</h3><div class="canvas-wrap"><div class="canvas short" id="faIn"></div></div></div><div id="faResult"></div></div></div>`);
        const read = () => { try { return JSON.parse($('#faJson', root).value); } catch (e) { throw new Error('Invalid JSON: ' + e.message); } };
        const drawIn = () => { clear(); try { const f = read(); self.fa = f; self.ds.push(App.drawFA($('#faIn', root), faNormalize(f))); } catch (e) { /* shown on action */ } };
        const faNormalize = (f) => Object.assign({ finals: [], transitions: [], states: [], alphabet: [] }, f);
        const guard = (fn) => async () => { try { await fn(); } catch (e) { App.fail(e); } };
        $('#faNfa', root).onclick = () => { self.fa = SAMPLE_NFA; App.render(); };
        $('#faDfa', root).onclick = () => { self.fa = SAMPLE_DFA; App.render(); };
        $('#faToDfa', root).onclick = guard(async () => {
          const r = await api('/fa/nfa2dfa', { fa: read() }); drawIn();
          mount($('#faResult', root), faCard('Equivalent DFA', r.dfa, 'faR')); self.ds.push(App.drawFA($('#faR', root), r.dfa));
        });
        $('#faMin', root).onclick = guard(async () => {
          const r = await api('/fa/minimize', { fa: read() }); drawIn();
          mount($('#faResult', root), html`${faCard('Minimal DFA', r.dfa, 'faR', r.removed.length ? ` · removed unreachable: ${r.removed.join(', ')}` : '')}<div class="card" style="margin-top:12px"><h3>Rounds</h3>${r.rounds.map((rd, i) => html`<div class="row" style="margin-bottom:6px"><span class="muted small" style="width:60px">Round ${i}</span>${rd.map((b) => html`<span class="chip ${b.length > 1 ? 'on' : ''}">{ ${b.join(', ')} }</span>`)}</div>`)}</div>`);
          self.ds.push(App.drawFA($('#faR', root), r.dfa));
        });
        $('#faTest', root).onclick = guard(async () => {
          const r = await api('/fa/accepts', { fa: read(), word: $('#faWord', root).value.trim() });
          mount($('#faRes', root), html`<span class="badge ${r.accepted ? 'ok' : 'bad'}">${r.accepted ? 'accepted' : 'rejected'}</span> <span class="muted small mono">state sets: ${r.trace.map((s) => '{' + s.join(',') + '}').join(' → ')}</span>`);
        });
        drawIn();
      }
    },
    destroy() { (this.ds || []).forEach((d) => d.destroy()); this.ds = []; },
  });

  /* ============================================================ REAL WORLD */
  App.route({
    id: 'realworld', title: 'Real-World FSM Applications', icon: '🌍', group: 'Learn', label: 'Real-World Applications',
    async render(root) {
      mount(root, html`${App.pageHead('Real-world FSM applications', 'Where Mealy and Moore machines run in practice — each one is a working machine you can open, simulate, convert and verify.')}
        <div class="card" style="margin-bottom:18px"><h3>Which one should I use?</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th></th><th>${App.kindBadge('mealy')}</th><th>${App.kindBadge('moore')}</th></tr></thead><tbody>
          <tr><td><b>Output depends on</b></td><td>current state <b>and</b> current input</td><td>current state only</td></tr>
          <tr><td><b>Outputs for n inputs</b></td><td>n</td><td>n + 1 (start-state output first)</td></tr>
          <tr><td><b>Reaction time</b></td><td>immediate – same clock cycle as the input</td><td>one cycle later – after the state changes</td></tr>
          <tr><td><b>Typical state count</b></td><td>fewer (often) </td><td>more (Mealy→Moore may add states)</td></tr>
          <tr><td><b>Glitches</b></td><td>input changes can reach the output directly</td><td>outputs change only at clock edges – glitch-free</td></tr>
          <tr><td><b>Natural fit</b></td><td>protocol/pattern detectors, arithmetic, vending logic</td><td>controllers, displays, counters, actuators</td></tr></tbody></table></div></div>
        <div class="grid g3" id="rwGrid"><span class="spin"></span></div>`);
      try {
        const { applications } = await api('/applications');
        const theme = document.documentElement.dataset.theme;
        const grid = $('#rwGrid', root);
        mount(grid, html`${applications.map((a) => html`<div class="card app-card">
          <div class="row" style="justify-content:space-between"><b style="font-size:15px">${a.title}</b>${App.kindBadge(a.kind)}</div><small class="muted">${a.domain}</small>
          <div class="thumb" data-thumb="${a.id}"><span class="spin"></span></div>
          <div>${a.story}</div>
          <div class="small muted"><b>Inputs:</b> ${a.inputs}<br><b>Outputs:</b> ${a.outputs}</div>
          <div class="callout"><b>Why ${a.kind === 'mealy' ? 'Mealy' : 'Moore'}?</b> ${a.why}</div>
          <div class="row"><button class="btn primary small" data-sim="${a.id}">▶ Simulate</button><button class="btn small" data-ed="${a.id}">✎ Open in editor</button></div></div>`)}`);
        const byId = Object.fromEntries(applications.map((a) => [a.id, a]));
        $$('[data-sim]', grid).forEach((b) => (b.onclick = async () => { const a = byId[b.dataset.sim]; App.setMachine(a.machine); S.demoInput = a.demo_input; App.go('simulate', { input: a.demo_input }); }));
        $$('[data-ed]', grid).forEach((b) => (b.onclick = () => { App.setMachine(byId[b.dataset.ed].machine); App.go('editor'); }));
        for (const a of applications) {
          api('/svg', { machine: a.machine, theme }).then((r) => { const t = $(`[data-thumb="${a.id}"]`, grid); if (t) t.innerHTML = r.svg; }).catch(() => {});
        }
      } catch (e) { App.fail(e); }
    },
  });

  /* ================================================================== QUIZ */
  App.route({
    id: 'quiz', title: 'Practice & Quiz', icon: '✎', group: 'Learn', label: 'Practice & Quiz',
    async render(root) {
      const self = this; self.d = null;
      const stats = () => App.storeGet('mm.quiz', { answered: 0, correct: 0, streak: 0, best: 0 });
      const KINDS = { trace: 'Trace the output', next_state: 'Find the final state', kind: 'Mealy or Moore?', moore_states: 'Count Moore states', minimal_states: 'Count minimal states', output_length: 'Count output symbols' };
      self.type = self.type || 'mixed'; self.diff = self.diff || 'easy';
      const scoreHtml = () => { const s = stats(); return html`<div class="score"><div><b>${s.answered}</b><span class="muted small">answered</span></div><div><b>${s.answered ? Math.round((s.correct / s.answered) * 100) : 0}%</b><span class="muted small">accuracy</span></div><div><b>${s.streak}</b><span class="muted small">streak 🔥</span></div><div><b>${s.best}</b><span class="muted small">best streak</span></div></div>`; };
      mount(root, html`${App.pageHead('Practice & quiz mode', 'Questions are generated on the fly from random machines; every answer is checked by the real simulation engine, so the quiz can never disagree with the simulator.')}
        <div class="card" style="margin-bottom:16px"><div class="row" style="justify-content:space-between"><div class="row">
          <label class="field">Question type<select class="select" id="qType"><option value="mixed">Mixed</option>${Object.entries(KINDS).map(([k, l]) => html`<option value="${k}" ${self.type === k ? 'selected' : ''}>${l}</option>`)}</select></label>
          <label class="field">Difficulty<select class="select" id="qDiff">${['easy', 'medium', 'hard'].map((d) => html`<option ${self.diff === d ? 'selected' : ''}>${d}</option>`)}</select></label>
          <button class="btn primary" id="qNew" style="margin-top:18px">New question</button></div><div id="qScore">${scoreHtml()}</div></div></div>
        <div id="qBox"></div>`);
      $('#qType', root).onchange = (e) => { self.type = e.target.value; };
      $('#qDiff', root).onchange = (e) => { self.diff = e.target.value; };
      const hints = { trace: 'Mealy: output is produced on each transition. Moore: output is produced by the state you enter — and the start state also emits one before any input.', next_state: 'Follow one transition per input symbol, starting at the start state.', kind: 'Look at where the outputs are written: on the arrows (Mealy) or inside the states (Moore).', moore_states: 'Each Mealy state splits into one Moore state per distinct output on its incoming transitions; unreachable pairs are not created.', minimal_states: 'Remove states unreachable from the start, then merge states with the same behaviour.', output_length: 'Mealy: one output per input symbol. Moore: one more (the start-state output).' };
      const next = async () => {
        if (self.d) { self.d.destroy(); self.d = null; }
        const box = $('#qBox', root); mount(box, html`<span class="spin"></span>`);
        try {
          const ks = Object.keys(KINDS);
          const type = self.type === 'mixed' ? ks[Math.floor(Math.random() * ks.length)] : self.type;
          const { question: q } = await api('/quiz/new', { type, difficulty: self.diff });
          self.q = q;
          const M = Object.assign(App.blankMachine(), q.machine); M.state_outputs = q.machine.state_outputs || {};
          mount(box, html`<div class="grid g2"><div class="card"><h3><span>${KINDS[q.type]}</span><span class="badge warn">${q.difficulty}</span></h3>
            <div class="quiz-q">${q.prompt}</div>${q.input ? html`<div class="out-display" style="margin:12px 0;font-size:20px">${q.input.split('').join(' ')}</div>` : ''}
            <div class="hint" style="margin:8px 0">Answer format: ${q.answer_format}</div>
            ${q.type === 'kind' ? html`<div class="seg" id="qKind"><button data-v="mealy">Mealy</button><button data-v="moore">Moore</button></div>` : html`<input class="input mono" id="qAns" placeholder="your answer" autocomplete="off" style="width:100%">`}
            <div class="row" style="margin-top:12px"><button class="btn primary" id="qSubmit">Check answer</button><button class="btn" id="qHint">Hint</button><button class="btn ghost" id="qSkip">Skip</button></div><div id="qFeed" style="margin-top:12px"></div></div>
            <div class="stack"><div class="card"><h3>Machine ${q.type === 'kind' ? '' : App.kindBadge(M.kind)}</h3><div class="canvas-wrap"><div class="canvas short" id="qCanvas"></div></div></div><div class="card"><h3>Transition table</h3>${App.transitionTable(M)}</div></div></div>`);
          self.d = await App.drawMachine($('#qCanvas', root), M, {});
          let chosen = null;
          $$('#qKind button', root).forEach((b) => (b.onclick = () => { chosen = b.dataset.v; $$('#qKind button', root).forEach((x) => x.classList.toggle('on', x === b)); }));
          const submit = async () => {
            const ans = q.type === 'kind' ? chosen : $('#qAns', root).value.trim();
            if (!ans) return App.toast('Enter an answer first', 'warn');
            const r = await api('/quiz/check', { question: q, answer: ans });
            const s = stats(); s.answered++; if (r.correct) { s.correct++; s.streak++; s.best = Math.max(s.best, s.streak); } else s.streak = 0;
            App.storeSet('mm.quiz', s); mount($('#qScore', root), scoreHtml());
            mount($('#qFeed', root), html`<div class="banner ${r.correct ? 'ok' : 'bad'}"><span class="big">${r.correct ? '✓' : '✗'}</span><div>${r.correct ? 'Correct!' : html`Not quite — the answer is <code>${r.expected}</code>.`}<div class="small" style="font-weight:500;margin-top:4px">${r.explanation}</div></div></div><div class="row" style="margin-top:10px"><button class="btn primary" id="qAgain">Next question →</button></div>`);
            $('#qSubmit', root).disabled = true; $('#qAgain', root).onclick = next; $('#qAgain', root).focus();
          };
          $('#qSubmit', root).onclick = () => submit().catch(App.fail);
          if ($('#qAns', root)) $('#qAns', root).addEventListener('keydown', (e) => { if (e.key === 'Enter') submit().catch(App.fail); });
          $('#qHint', root).onclick = () => App.toast(hints[q.type], '', 7000);
          $('#qSkip', root).onclick = () => { const s = stats(); s.streak = 0; App.storeSet('mm.quiz', s); mount($('#qScore', root), scoreHtml()); next(); };
          if ($('#qAns', root)) $('#qAns', root).focus();
        } catch (e) { mount(box, html`<div class="banner bad">${e.message}</div>`); }
      };
      $('#qNew', root).onclick = next;
      await next();
    },
    destroy() { if (this.d) this.d.destroy(); this.d = null; },
  });

  /* ========================================================= TEST LAB & EXPORT */
  App.route({
    id: 'lab', title: 'Test Lab & Export', icon: '🧪', group: 'Tools', label: 'Test Lab & Export',
    async render(root) {
      const self = this; const M = S.M;
      const sample = async () => {
        const sym = M.input_alphabet; const cases = ['']; sym.forEach((a) => cases.push(a));
        cases.push((S.demoInput || sym.concat(sym).join(sym.some((a) => a.length > 1) ? ' ' : '')));
        const lines = [];
        for (const c of cases) {
          try { const r = await api('/simulate', { machine: M, input: c }); lines.push(`${c},${r.error ? 'ERROR' : r.output_string}`); } catch (e) { lines.push(`${c},`); }
        }
        lines.push(`${sym.some((a) => a.length > 1) ? 'zzz' : 'x'},ERROR`);
        return lines.join('\n');
      };
      mount(root, html`${App.pageHead('Test lab, exports & machine report', 'Run a batch of test cases with expected outputs (this produces the T01, T02, … table for your report), and export the machine in several formats.')}
        ${App.exampleBar('lab')}
        <div class="grid g2">
          <div class="card"><h3><span>Batch test runner</span><small>one case per line: <code>input,expected</code></small></h3>
            <textarea class="input" id="tCsv" rows="11" spellcheck="false" placeholder="input,expected"></textarea>
            <div class="row" style="margin-top:10px"><label class="field" style="width:190px">Missing transitions<select class="select" id="tPol"><option value="strict">strict</option><option value="trap">trap (⊥)</option></select></label>
              <button class="btn primary" id="tRun" style="margin-top:18px">Run tests</button><button class="btn" id="tFill" style="margin-top:18px" title="Replace expected outputs with what the simulator produces now (regression baseline)">Fill expected from simulator</button></div>
            <p class="hint" style="margin-top:8px">Use <code>ERROR</code> as expected value to assert that the run must fail (unknown symbol / missing transition). Empty input = ε.</p></div>
          <div class="card"><h3><span>Results</span><span id="tSum"></span></h3><div id="tRes"><div class="empty">Run the tests to see results.</div></div>
            <div class="row" style="margin-top:10px"><button class="btn" id="tDl" disabled>Download results (CSV)</button></div></div>
        </div>
        <div class="grid g2" style="margin-top:16px">
          <div class="card"><h3>Export machine</h3><div class="row">${['json', 'jff', 'dot', 'svg'].map((f) => html`<button class="btn" data-fmt="${f}">${{ json: 'JSON', jff: 'JFLAP (.jff)', dot: 'Graphviz DOT', svg: 'SVG image' }[f]}</button>`)}<button class="btn" id="xPng">PNG image</button></div>
            <p class="hint" style="margin-top:8px">JFLAP export lets you cross-check results in JFLAP, as the guidelines recommend. SVG/PNG are suitable for reports.</p></div>
          <div class="card"><h3>Printable machine report</h3><label class="field">Inputs to trace in the report (one per line)<textarea class="input" id="rIn" rows="3" spellcheck="false">${S.demoInput || ''}</textarea></label>
            <div class="row" style="margin-top:10px"><button class="btn primary" id="rGo">Generate report</button><span class="hint">Opens a page you can print / “Save as PDF”.</span></div></div>
        </div>`);
      $('#tCsv', root).value = await sample();
      let lastResults = [];
      const run = async () => {
        try {
          const r = await api('/batch', { machine: M, csv: $('#tCsv', root).value, policy: $('#tPol', root).value });
          lastResults = r.results;
          mount($('#tSum', root), html`<span class="pill ${r.passed === r.total ? 'ok' : 'bad'}">${r.passed} / ${r.total} passed</span>`);
          mount($('#tRes', root), html`<div class="tbl-wrap" style="max-height:330px"><table class="tbl"><thead><tr><th>ID</th><th>Input</th><th>Expected</th><th>Actual</th><th>Status</th></tr></thead><tbody>
            ${r.results.map((x) => html`<tr><td class="mono">${x.id}</td><td class="mono">${x.input}</td><td class="mono">${x.expected || 'ε'}</td><td class="mono" title="${x.detail}">${x.actual || 'ε'}</td><td><span class="badge ${x.status === 'Pass' ? 'ok' : 'bad'}">${x.status}</span></td></tr>`)}</tbody></table></div>`);
          $('#tDl', root).disabled = false;
        } catch (e) { App.fail(e); }
      };
      $('#tRun', root).onclick = run;
      $('#tFill', root).onclick = async () => {
        try {
          const lines = $('#tCsv', root).value.split('\n').filter((l) => l.trim()); const out = [];
          for (const l of lines) { const inp = l.split(',')[0]; const r = await api('/simulate', { machine: M, input: inp, policy: $('#tPol', root).value }); out.push(`${inp},${r.error ? 'ERROR' : r.output_string}`); }
          $('#tCsv', root).value = out.join('\n'); App.toast('Expected outputs filled from the simulator', 'ok');
        } catch (e) { App.fail(e); }
      };
      $('#tDl', root).onclick = () => {
        const q = (s) => '"' + String(s).replace(/"/g, '""') + '"';
        const csv = ['Test ID,Input,Expected,Actual,Status,Detail', ...lastResults.map((x) => [x.id, x.input, x.expected, x.actual, x.status, x.detail].map(q).join(','))].join('\n');
        App.download(App.slug(M.name) + '_test_results.csv', csv, 'text/csv');
      };
      $$('[data-fmt]', root).forEach((b) => (b.onclick = async () => { try { const r = await api('/export', { machine: M, format: b.dataset.fmt, theme: document.documentElement.dataset.theme }); App.download(r.filename, r.text, r.mime); } catch (e) { App.fail(e); } }));
      $('#xPng', root).onclick = async () => { const tmp = document.createElement('div'); tmp.style.cssText = 'position:fixed;left:-9999px;width:900px;height:600px'; document.body.appendChild(tmp); try { const d = await App.drawMachine(tmp, M, { positions: S.positions }); await new Promise((r) => setTimeout(r, 60)); App.downloadUrl(App.slug(M.name) + '.png', d.png()); d.destroy(); } catch (e) { App.fail(e); } tmp.remove(); };
      $('#rGo', root).onclick = async () => {
        try {
          const r = await api('/report', { machine: M, inputs: $('#rIn', root).value.split('\n').filter((l) => l.trim() !== '') });
          const url = URL.createObjectURL(new Blob([r.html], { type: 'text/html' }));
          const w = window.open(url, '_blank'); if (!w) App.download(r.filename, r.html, 'text/html');
          setTimeout(() => URL.revokeObjectURL(url), 60000);
        } catch (e) { App.fail(e); }
      };
    },
  });

  /* ========================================================== THEORY & ABOUT */
  App.route({
    id: 'theory', title: 'Theory & About', icon: 'ℹ', group: 'Tools', label: 'Theory & About',
    async render(root) {
      const team = [['Darsh Jasoria', 'S24CSEU0844', 'Team leader'], ['Mahak Soni', 'S24CSEU2741', 'Member'], ['Dhawni Jain', 'S24CSEU0864', 'Member'], ['Dev Nirwan', 'S24CSEU0835', 'Member']];
      mount(root, html`${App.pageHead('Theory, design decisions & about', 'Definitions used by the simulator, the exact policies for edge cases, and the project team.')}
        <div class="grid g2">
          <div class="card"><h3>Definitions</h3><div class="def">
            <p><b>Mealy machine</b> M = (Q, Σ, Δ, δ, λ, q<sub>0</sub>) with δ : Q × Σ → Q and λ : <i>Q × Σ → Δ</i>. The output is produced by the <i>transition</i>; n inputs give n outputs.</p>
            <p><b>Moore machine</b> M = (Q, Σ, Δ, δ, λ, q<sub>0</sub>) with λ : <i>Q → Δ</i>. The output belongs to the <i>state</i>, so n inputs give n + 1 outputs (the start state emits first).</p>
            <p><b>Equivalence.</b> Two machines are equivalent when every input word yields the same output word (the Moore initial output is excluded when comparing with a Mealy machine).</p>
            <p><b>Conversion.</b> Moore → Mealy: λ′(q, a) = λ(δ(q, a)). Mealy → Moore: states become pairs (q, o) — “in q having emitted o”.</p></div></div>
          <div class="card"><h3>How the simulator treats edge cases</h3><ul style="margin:0;padding-left:18px;display:grid;gap:8px">
            <li><b>Incomplete machines.</b> A missing transition is never filled in silently. <i>Strict</i> mode stops with an error and keeps the partial trace; <i>trap</i> mode moves to an explicit absorbing state ⊥ that outputs ⊥.</li>
            <li><b>Alphabet validation.</b> A symbol outside Σ is always an error, in both policies, with its position.</li>
            <li><b>ε input.</b> The empty string gives no output for a Mealy machine and exactly one output (the start state's) for a Moore machine.</li>
            <li><b>Determinism.</b> Two transitions for the same (state, symbol) are reported as an error; the first is kept.</li>
            <li><b>Multi-character symbols.</b> If any input symbol has more than one character, input is read as space/comma separated tokens.</li></ul></div>
        </div>
        <div class="grid g2" style="margin-top:16px">
          <div class="card"><h3>Algorithms implemented</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>Feature</th><th>Algorithm</th><th>Complexity</th></tr></thead><tbody>
            <tr><td>Simulation</td><td>deterministic walk, trace recording</td><td>O(n)</td></tr>
            <tr><td>Mealy ⇄ Moore</td><td>output-pair state splitting (BFS)</td><td>O(|Q|·|Δ|·|Σ|)</td></tr>
            <tr><td>Minimisation</td><td>partition refinement to a fixed point</td><td>O(|Q|²·|Σ|)</td></tr>
            <tr><td>Equivalence</td><td>BFS on the product automaton</td><td>O(|Q₁|·|Q₂|·|Σ|)</td></tr>
            <tr><td>Reachability</td><td>BFS with witness words; Tarjan SCC</td><td>O(|Q|·|Σ|)</td></tr>
            <tr><td>Logic synthesis</td><td>Quine–McCluskey + exact cover</td><td>exponential in bits (≤ 10)</td></tr>
            <tr><td>Regex → NFA → DFA</td><td>Thompson; subset construction</td><td>O(2<sup>|Q|</sup>) worst case</td></tr></tbody></table></div></div>
          <div class="card"><h3>Keyboard shortcuts</h3><div class="tbl-wrap"><table class="tbl"><tbody>
            <tr><td><span class="kbd">Ctrl/⌘ Z</span> · <span class="kbd">Ctrl/⌘ Shift Z</span></td><td>Undo · redo</td></tr><tr><td><span class="kbd">Ctrl/⌘ S</span> · <span class="kbd">Ctrl/⌘ O</span></td><td>Save · open machine file</td></tr>
            <tr><td><span class="kbd">V</span> <span class="kbd">S</span> <span class="kbd">T</span> <span class="kbd">D</span></td><td>Editor tools: select, state, transition, delete</td></tr><tr><td><span class="kbd">Del</span></td><td>Delete selected state / transition</td></tr>
            <tr><td><span class="kbd">→</span> <span class="kbd">←</span> <span class="kbd">Space</span></td><td>Simulator: step, back, play/pause</td></tr><tr><td><span class="kbd">F</span> · <span class="kbd">L</span></td><td>Editor: fit · auto-layout</td></tr></tbody></table></div></div>
        </div>
        <div class="grid g2" style="margin-top:16px">
          <div class="card"><h3>Project team</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>Name</th><th>Enrollment no.</th><th>Role</th></tr></thead><tbody>${team.map(([n, e, r]) => html`<tr><td><b>${n}</b></td><td class="mono">${e}</td><td>${r}</td></tr>`)}</tbody></table></div>
            <p class="muted" style="margin:10px 0 0">Faculty: <b>Rashmi Kumari</b> · Batch 43<br>CSET302 — Automata Theory and Computability · School of Computer Science and Engineering Technology, Bennett University</p></div>
          <div class="card"><h3>About this project</h3><p style="margin:0 0 8px">Python engine (pure standard library) behind a Flask JSON API, with a dependency-light browser front end (Cytoscape.js for diagrams). The engine is covered by an automated test-suite; all behaviour shown here comes from that engine.</p>
            <p class="muted small" style="margin:0">Known limitations: exact logic minimisation is capped at 10 Boolean inputs; machines are limited to 60 states for responsiveness; JFLAP import/export covers Mealy and Moore machines only.</p></div>
        </div>`);
    },
  });
})();
