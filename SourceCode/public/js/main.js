/* main.js — boot: navigation, top bar, theme, shortcuts, initial machine. */
(function () {
  'use strict';
  const { S, html, mount, $, $$, api } = App;

  /* theme */
  const setTheme = (t) => {
    S.theme = t; document.documentElement.dataset.theme = t; App.storeSet('mm.theme', t);
    if (App.Diagram) App.Diagram.restyleAll();
    if (App.parseHash().id === 'simulate' || App.parseHash().id === 'realworld') App.render();
  };

  /* navigation */
  function buildNav() {
    const groups = [];
    App.routes.forEach((r) => { let g = groups.find((x) => x.name === r.group); if (!g) groups.push((g = { name: r.group, items: [] })); g.items.push(r); });
    mount($('#nav'), html`${groups.map((g) => html`<div class="nav-group">${g.name}</div>${g.items.map((r) => html`<a class="nav-item" data-id="${r.id}" href="#/${r.id}"><span class="ico" aria-hidden="true">${r.icon}</span>${r.label}</a>`)}`)}`);
  }

  /* top bar */
  function paintTop() {
    const M = S.M;
    mount($('#machineChip'), html`${App.kindBadge(M.kind)}<b>${M.name}</b><small>${App.plural(M.states.length, 'state')} · ${App.plural(M.transitions.length, 'transition')}</small>`);
    $('#undoBtn').disabled = !S.hist.length; $('#redoBtn').disabled = !S.fut.length;
  }
  function paintPill() {
    const p = $('#validPill'), s = S.summary;
    if (!s) { p.className = 'pill'; p.textContent = 'validating…'; return; }
    p.className = 'pill ' + (s.errors ? 'bad' : s.warnings ? 'warn' : 'ok');
    p.textContent = s.errors ? `✗ ${s.errors} error${s.errors > 1 ? 's' : ''}` : s.warnings ? `⚠ ${s.warnings} warning${s.warnings > 1 ? 's' : ''}` : '✓ valid';
  }

  async function init() {
    setTheme(App.storeGet('mm.theme', 'dark'));
    buildNav();

    /* examples list */
    try { S.examples = (await api('/examples')).examples; } catch (e) { S.examples = []; App.fail(e); }
    const sel = $('#exampleSelect');
    mount(sel, html`<option value="">Load example…</option><optgroup label="Mealy">${S.examples.filter((e) => e.kind === 'mealy').map((e) => html`<option value="${e.id}">${e.name}</option>`)}</optgroup><optgroup label="Moore">${S.examples.filter((e) => e.kind === 'moore').map((e) => html`<option value="${e.id}">${e.name}</option>`)}</optgroup>`);
    sel.onchange = async () => { if (sel.value) { try { await App.loadExample(sel.value); } catch (e) { App.fail(e); } sel.value = ''; } };

    /* initial machine: ?ex= in the hash, else the saved one, else a default example */
    const { params } = App.parseHash();
    if (params.theme === 'light' || params.theme === 'dark') setTheme(params.theme);
    const saved = App.storeGet('mm.machine', null);
    if (params.ex) {
      try { const r = await api('/examples/' + encodeURIComponent(params.ex)); S.M = Object.assign(App.blankMachine(), r.machine); S.demoInput = r.demo_input; } catch (e) { App.fail(e); }
    } else if (saved && saved.M && ['mealy', 'moore'].includes(saved.M.kind) && Array.isArray(saved.M.states)) {
      S.M = Object.assign(App.blankMachine(), saved.M); S.positions = saved.positions || {};
    } else {
      try { const r = await api('/examples/mealy-seq101'); S.M = Object.assign(App.blankMachine(), r.machine); S.demoInput = r.demo_input; } catch (e) { /* offline */ }
    }

    /* events */
    App.on('change', paintTop); App.on('validated', paintPill);
    paintTop(); paintPill(); App.refreshValidation();
    $('#undoBtn').onclick = App.undo; $('#redoBtn').onclick = App.redo;
    $('#themeBtn').onclick = () => setTheme(S.theme === 'dark' ? 'light' : 'dark');
    $('#menuBtn').onclick = () => $('#sidebar').classList.toggle('open');
    $('#machineChip').onclick = () => App.go('editor');
    $('#validPill').onclick = () => App.go('analysis');
    $('#saveBtn').onclick = App.saveMachine;
    $('#loadBtn').onclick = () => $('#fileInput').click();
    $('#fileInput').onchange = async (e) => { const f = e.target.files[0]; if (f) { await App.loadText(f.name, await f.text()); } e.target.value = ''; };
    $('#newBtn').onclick = async () => { if (await App.confirm('New machine?', 'The current machine will be replaced (you can undo).', 'New machine')) { const b = App.blankMachine(); App.setMachine(b); App.go('editor'); } };
    document.addEventListener('keydown', (e) => {
      const mod = e.metaKey || e.ctrlKey, inField = /input|textarea|select/i.test(e.target.tagName);
      if (mod && e.key.toLowerCase() === 'z' && !inField) { e.preventDefault(); e.shiftKey ? App.redo() : App.undo(); }
      else if (mod && e.key.toLowerCase() === 'y' && !inField) { e.preventDefault(); App.redo(); }
      else if (mod && e.key.toLowerCase() === 's') { e.preventDefault(); App.saveMachine(); }
      else if (mod && e.key.toLowerCase() === 'o') { e.preventDefault(); $('#fileInput').click(); }
    });
    if (!location.hash) location.hash = '#/dashboard';
    App.render();
  }
  init();
})();
