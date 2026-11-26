/* core.js — state store, API client, safe HTML helpers, router, dialogs.
   Everything is attached to the global `App` namespace (no build step). */
(function () {
  'use strict';
  const App = (window.App = { views: {}, bus: new EventTarget() });

  /* ---------------------------------------------------------- safe html */
  class Raw { constructor(s) { this.s = s; } toString() { return this.s; } }
  const esc = (v) => String(v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (v) => (v == null || v === false) ? '' : Array.isArray(v) ? v.map(fmt).join('') : v instanceof Raw ? v.s : esc(v);
  /** Tagged template: every interpolation is HTML-escaped unless it is itself html`` or raw(). */
  const html = (strings, ...vals) => new Raw(strings.reduce((o, s, i) => o + s + (i < vals.length ? fmt(vals[i]) : ''), ''));
  const raw = (s) => new Raw(s);
  const mount = (el, r) => { el.innerHTML = r instanceof Raw ? r.s : esc(r); return el; };
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  Object.assign(App, { esc, html, raw, mount, $, $$, Raw });

  /* ---------------------------------------------------------------- api */
  async function api(path, body) {
    let res;
    try {
      res = await fetch('/api' + path, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    } catch (e) { throw new Error('Cannot reach the server. Is it running?'); }
    let data = null;
    try { data = await res.json(); } catch (e) { /* non-JSON */ }
    if (!res.ok) throw new Error((data && data.error) || `Request failed (${res.status}).`);
    return data;
  }
  App.api = api;

  /* ------------------------------------------------------------- toasts */
  App.toast = (msg, kind = '', ms = 3200) => {
    const t = document.createElement('div');
    t.className = 'toast ' + kind; t.textContent = msg; t.setAttribute('role', 'status');
    $('#toasts').appendChild(t);
    setTimeout(() => t.remove(), ms);
  };
  App.fail = (e) => App.toast(e.message || String(e), 'bad', 5200);

  /* ------------------------------------------------------------- modals */
  /** modal({title, body: html``, actions:[{label, primary, value}]}) → Promise<value|null>; body inputs can be read via `read(rootEl)` */
  App.modal = ({ title, body, actions, onOpen, read }) => new Promise((resolve) => {
    const root = $('#modalRoot');
    const back = document.createElement('div');
    back.className = 'modal-back';
    back.innerHTML = `<div class="modal" role="dialog" aria-modal="true" aria-label="${esc(title)}"><header>${esc(title)}</header><div class="body">${fmt(body)}</div><footer></footer></div>`;
    const foot = $('footer', back);
    const close = (v) => { back.remove(); document.removeEventListener('keydown', onKey); resolve(v); };
    const onKey = (e) => { if (e.key === 'Escape') close(null); };
    document.addEventListener('keydown', onKey);
    (actions || [{ label: 'OK', primary: true, value: true }]).forEach((a) => {
      const b = document.createElement('button');
      b.className = 'btn ' + (a.primary ? 'primary' : ''); b.textContent = a.label;
      b.onclick = () => close(a.value === undefined ? true : (a.value === 'form' && read ? read(back) : a.value));
      foot.appendChild(b);
    });
    back.addEventListener('mousedown', (e) => { if (e.target === back) close(null); });
    root.appendChild(back);
    const first = $('input, select, textarea, .btn.primary', back); if (first) first.focus();
    back.addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.tagName !== 'TEXTAREA') { const p = $('.btn.primary', back); if (p) p.click(); } });
    if (onOpen) onOpen(back);
  });
  App.confirm = (title, text, label = 'Confirm') =>
    App.modal({ title, body: html`<p style="margin:0">${text}</p>`, actions: [{ label: 'Cancel', value: false }, { label, primary: true, value: true }] });

  /* ------------------------------------------------------- machine model */
  const blank = () => ({ kind: 'mealy', name: 'Untitled machine', states: [], input_alphabet: ['0', '1'], output_alphabet: ['0', '1'], start: '', transitions: [], state_outputs: {} });
  const clone = (o) => JSON.parse(JSON.stringify(o));
  App.blankMachine = blank;
  App.clone = clone;

  const S = (App.S = {
    M: blank(), positions: {}, hist: [], fut: [], theme: 'dark', sim: null, issues: null, stats: null, examples: [],
  });

  function storeGet(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }
  function storeSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } }
  App.storeGet = storeGet; App.storeSet = storeSet;

  const snapshot = () => JSON.stringify({ M: S.M, positions: S.positions });
  let validateTimer = null;
  function changed(kind) {
    storeSet('mm.machine', { M: S.M, positions: S.positions });
    App.bus.dispatchEvent(new CustomEvent('change', { detail: { kind } }));
    clearTimeout(validateTimer);
    validateTimer = setTimeout(App.refreshValidation, 250);
  }
  /** Apply a mutation with undo support:  App.edit('add state', M => {...}) */
  App.edit = (label, fn, opts = {}) => {
    const before = snapshot();
    const r = fn(S.M, S.positions);
    if (snapshot() === before) return r;
    S.hist.push(before); if (S.hist.length > 120) S.hist.shift();
    S.fut = [];
    changed(opts.kind || 'edit');
    return r;
  };
  App.undo = () => { if (!S.hist.length) return; S.fut.push(snapshot()); const s = JSON.parse(S.hist.pop()); S.M = s.M; S.positions = s.positions; changed('undo'); };
  App.redo = () => { if (!S.fut.length) return; S.hist.push(snapshot()); const s = JSON.parse(S.fut.pop()); S.M = s.M; S.positions = s.positions; changed('redo'); };
  /** Replace the whole machine (load / example / convert result). Undoable. */
  App.setMachine = (m, positions = null, label = 'load') => {
    S.hist.push(snapshot()); S.fut = [];
    S.M = Object.assign(blank(), clone(m)); S.M.state_outputs = S.M.state_outputs || {};
    S.positions = positions ? clone(positions) : {};
    S.sim = null;
    changed('replace');
  };
  App.refreshValidation = async () => {
    try {
      const r = await api('/validate', { machine: S.M });
      S.issues = r.issues; S.stats = r.statistics; S.summary = r.summary;
    } catch (e) { S.issues = [{ level: 'error', code: 'E_API', message: e.message, where: {} }]; S.summary = { errors: 1, warnings: 0, info: 0, valid: false }; S.stats = null; }
    App.bus.dispatchEvent(new CustomEvent('validated'));
  };
  App.on = (ev, fn) => { App.bus.addEventListener(ev, fn); return () => App.bus.removeEventListener(ev, fn); };

  /* editing primitives (all go through App.edit) */
  App.ops = {
    uniqueName(base) { let i = 0; while (S.M.states.includes(base + i)) i++; return base + i; },
    addState(name, pos) {
      return App.edit('add state', (M, P) => {
        const n = (name || App.ops.uniqueName('q')).trim();
        if (!n || M.states.includes(n)) throw new Error(`State "${n}" already exists or is empty.`);
        M.states.push(n);
        if (!M.start) M.start = n;
        if (M.kind === 'moore') M.state_outputs[n] = M.output_alphabet[0] || '0';
        if (pos) P[n] = [pos.x, pos.y];
        return n;
      });
    },
    removeState(n) {
      App.edit('delete state', (M, P) => {
        M.states = M.states.filter((s) => s !== n);
        M.transitions = M.transitions.filter((t) => t.from !== n && t.to !== n);
        delete M.state_outputs[n]; delete P[n];
        if (M.start === n) M.start = M.states[0] || '';
      });
    },
    renameState(a, b) {
      b = (b || '').trim();
      if (!b || a === b) return;
      if (S.M.states.includes(b)) throw new Error(`State "${b}" already exists.`);
      App.edit('rename state', (M, P) => {
        M.states = M.states.map((s) => (s === a ? b : s));
        M.transitions.forEach((t) => { if (t.from === a) t.from = b; if (t.to === a) t.to = b; });
        if (M.start === a) M.start = b;
        if (a in M.state_outputs) { M.state_outputs[b] = M.state_outputs[a]; delete M.state_outputs[a]; }
        if (a in P) { P[b] = P[a]; delete P[a]; }
      });
    },
    setStart(n) { App.edit('set start', (M) => { M.start = n; }); },
    setStateOutput(n, o) {
      App.edit('set output', (M) => { M.state_outputs[n] = o; if (o && !M.output_alphabet.includes(o)) M.output_alphabet.push(o); });
    },
    setTransition(from, input, to, output) {
      App.edit('set transition', (M) => {
        const t = M.transitions.find((x) => x.from === from && x.input === input);
        if (t) { t.to = to; if (M.kind === 'mealy') t.output = output; }
        else M.transitions.push(M.kind === 'mealy' ? { from, input, to, output: output ?? '' } : { from, input, to });
        if (M.kind === 'mealy' && output && !M.output_alphabet.includes(output)) M.output_alphabet.push(output);
      });
    },
    removeTransition(from, input) { App.edit('delete transition', (M) => { M.transitions = M.transitions.filter((t) => !(t.from === from && t.input === input)); }); },
    setAlphabet(which, list) {
      App.edit('edit alphabet', (M) => { M[which === 'in' ? 'input_alphabet' : 'output_alphabet'] = list; });
    },
    setKind(kind) {
      if (S.M.kind === kind) return;
      App.edit('change type', (M) => {
        M.kind = kind;
        if (kind === 'moore') {
          M.transitions.forEach((t) => delete t.output);
          M.states.forEach((s) => { if (!(s in M.state_outputs)) M.state_outputs[s] = M.output_alphabet[0] || '0'; });
        } else {
          M.transitions.forEach((t) => { if (t.output == null) t.output = M.output_alphabet[0] || '0'; });
        }
      });
    },
    rename(name) { App.edit('rename machine', (M) => { M.name = name || 'Untitled machine'; }); },
  };

  /* ---------------------------------------------------------- file i/o */
  App.download = (filename, text, mime = 'text/plain') => {
    const url = URL.createObjectURL(new Blob([text], { type: mime }));
    const a = document.createElement('a'); a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    setTimeout(() => { a.remove(); URL.revokeObjectURL(url); }, 500);
  };
  App.downloadUrl = (filename, url) => { const a = document.createElement('a'); a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove(); };
  App.slug = (s) => (String(s).replace(/[^\w]+/g, '_').replace(/^_+|_+$/g, '') || 'machine').slice(0, 60);
  App.saveMachine = () => {
    const out = Object.assign(clone(S.M), { layout: S.positions });
    App.download(App.slug(S.M.name) + '.json', JSON.stringify(out, null, 2), 'application/json');
    App.toast('Machine saved', 'ok');
  };
  App.loadText = async (name, text) => {
    try {
      if (/\.(jff|xml)$/i.test(name) || text.trim().startsWith('<')) {
        const r = await api('/import/jff', { text });
        App.setMachine(r.machine); App.toast('JFLAP file imported', 'ok');
      } else {
        const j = JSON.parse(text);
        if (!j || typeof j !== 'object' || !['mealy', 'moore'].includes(j.kind)) throw new Error('Not a machine file (missing kind: mealy|moore).');
        const m = Object.assign(blank(), j); delete m.layout; delete m.format;
        App.setMachine(m, j.layout && typeof j.layout === 'object' ? j.layout : null);
        App.toast('Machine loaded', 'ok');
      }
    } catch (e) { App.fail(e instanceof SyntaxError ? new Error('That file is not valid JSON.') : e); }
  };
  App.loadExample = async (id, opts = {}) => {
    const r = await api('/examples/' + encodeURIComponent(id));
    App.setMachine(r.machine);
    S.demoInput = r.demo_input;
    if (opts.quiet !== true) App.toast('Loaded: ' + r.machine.name, 'ok');
    return r;
  };

  /* ------------------------------------------- "Try an example" buttons (one bar per feature page)
     item = [example id, button label, optional page params] */
  const XB = {
    editor: [['mealy-seq101', 'Mealy 101 detector'], ['moore-traffic-light', 'Moore traffic light'], ['mealy-vending', 'Vending machine'], ['mealy-serial-adder', 'Serial adder']],
    simulate: [['mealy-seq101', 'Mealy 101 detector', { input: '1010101' }], ['moore-traffic-light', 'Moore traffic light', { input: 't t t e t' }], ['mealy-vending', 'Vending machine', { input: '5 5 10 10 5' }],
      ['mealy-serial-adder', 'Serial adder 3+5', { input: '11 10 01 00' }], ['moore-digital-lock', 'Code lock 1-2-3', { input: '1 2 3' }]],
    convert: [['mealy-seq101', 'Mealy 101 detector → Moore'], ['mealy-vending', 'Vending machine → Moore'], ['mealy-serial-adder', 'Serial adder → Moore'], ['moore-traffic-light', 'Traffic light → Mealy'], ['moore-turnstile', 'Turnstile → Mealy']],
    minimize: [['mealy-redundant', 'Redundant machine (5 → 3)'], ['mealy-seq101', '101 detector (already minimal)'], ['mealy-vending', 'Vending machine'], ['moore-seq1011', 'Moore 1011 detector']],
    equivalence: [['mealy-seq101', '101 detector vs parity (different)', { bex: 'mealy-parity' }], ['mealy-vending', 'Vending vs its Moore version (same)', { bsrc: 'converted' }],
      ['mealy-redundant', 'Redundant vs minimised (same)', { bsrc: 'minimal' }]],
    analysis: [['mealy-redundant', 'Machine with an unreachable state'], ['mealy-seq101', 'Clean machine'], ['mealy-vending', 'Vending machine'], ['moore-digital-lock', 'Code lock']],
    logic: [['mealy-seq101', 'Mealy 101 detector'], ['moore-seq1011', 'Moore 1011 detector'], ['moore-mod3-counter', 'Modulo-3 counter'], ['moore-traffic-light', 'Traffic light']],
    lab: [['mealy-seq101', 'Mealy 101 detector'], ['mealy-vending', 'Vending machine'], ['mealy-serial-adder', 'Serial adder']],
  };
  App.exampleBar = (view) => html`<div class="card" style="margin-bottom:16px;padding:12px 16px"><div class="row"><b class="small" style="color:var(--accent)">★ Try an example:</b>${(XB[view] || []).map((x, i) => html`<button class="btn small" data-xb="${view}:${i}">${x[1]}</button>`)}</div></div>`;
  document.addEventListener('click', async (ev) => {
    const b = ev.target.closest ? ev.target.closest('[data-xb]') : null;
    if (!b) return;
    const [view, i] = b.dataset.xb.split(':');
    const item = (XB[view] || [])[+i];
    if (!item) return;
    try {
      await App.loadExample(item[0], { quiet: true });
      App.toast('Loaded: ' + item[1], 'ok');
      const before = location.hash;
      App.go(view, item[2]);
      if (location.hash === before) App.render();     // same page, same parameters: refresh it
    } catch (e) { App.fail(e); }
  });

  /* ------------------------------------------------------------- router */
  const routes = [];
  App.route = (def) => { routes.push(def); App.views[def.id] = def; };
  App.routes = routes;
  let current = null;
  App.parseHash = () => {
    const h = location.hash.replace(/^#\/?/, '');
    const [path, qs] = h.split('?');
    return { id: path || 'dashboard', params: Object.fromEntries(new URLSearchParams(qs || '')) };
  };
  App.go = (id, params) => { location.hash = '#/' + id + (params ? '?' + new URLSearchParams(params) : ''); };
  /* Renders run strictly one after another (a page's destroy() must never run before its render() has
     finished registering listeners); a queued render that was overtaken by a newer request is skipped. */
  let renderChain = Promise.resolve();
  let renderTicket = 0;
  App.render = () => {
    const ticket = ++renderTicket;
    renderChain = renderChain.then(() => (ticket === renderTicket ? doRender() : undefined)).catch((e) => console.error(e));
    return renderChain;
  };
  const doRender = async () => {
    const { id, params } = App.parseHash();
    const def = App.views[id] || App.views.dashboard;
    if (current && current.destroy) { try { current.destroy(); } catch (e) { console.error(e); } }
    document.title = def.title + ' — Mealy & Moore Simulator';
    $$('#nav .nav-item').forEach((a) => a.classList.toggle('active', a.dataset.id === def.id));
    $('#sidebar').classList.remove('open');
    const root = $('#view');
    root.innerHTML = '';
    current = def;
    try { await def.render(root, params); } catch (e) { console.error(e); mount(root, html`<div class="banner bad">Something went wrong: ${e.message}</div>`); }
    window.scrollTo(0, 0);
  };
  window.addEventListener('hashchange', App.render);

  /* ------------------------------------------------------------ helpers */
  App.kindBadge = (k) => html`<span class="badge ${k}">${k}</span>`;
  App.fmtSeq = (arr) => (arr.every((x) => String(x).length <= 1) ? arr.join('') : arr.join(' '));
  App.debounce = (fn, ms = 250) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  App.plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  App.pct = (x) => Math.round(x * 100) + '%';
  App.issuesHtml = (issues) => html`${issues.map((i) => html`<div class="issue ${i.level}"><span class="tag">${i.code}</span><span>${i.message}</span></div>`)}`;
  App.pageHead = (title, sub, actions) => html`<div class="page-head"><div><h1>${title}</h1>${sub ? html`<p>${sub}</p>` : ''}</div><div class="row">${actions || ''}</div></div>`;

  /** Show a machine's transition table as HTML. */
  App.transitionTable = (M) => {
    if (!M.states.length) return html`<div class="empty">No states yet.</div>`;
    const idx = {}; M.transitions.forEach((t) => { idx[t.from + '\u0000' + t.input] = t; });
    const head = M.kind === 'mealy'
      ? html`<tr><th>State</th>${M.input_alphabet.map((a) => html`<th>on ${a} → next / out</th>`)}</tr>`
      : html`<tr><th>State</th><th>Output</th>${M.input_alphabet.map((a) => html`<th>on ${a} → next</th>`)}</tr>`;
    const rows = M.states.map((s) => html`<tr><td><b>${s}</b>${s === M.start ? html` <span class="badge ok">start</span>` : ''}</td>
      ${M.kind === 'moore' ? html`<td class="mono">${M.state_outputs[s] ?? '?'}</td>` : ''}
      ${M.input_alphabet.map((a) => { const t = idx[s + '\u0000' + a]; return html`<td class="mono">${t ? (M.kind === 'mealy' ? `${t.to} / ${t.output}` : t.to) : html`<span class="faint">—</span>`}</td>`; })}</tr>`);
    return html`<div class="tbl-wrap"><table class="tbl"><thead>${head}</thead><tbody>${rows}</tbody></table></div>`;
  };
})();
