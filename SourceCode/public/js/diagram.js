/* diagram.js — Cytoscape wrapper used by every page that draws a machine or automaton. */
(function () {
  'use strict';
  const { esc } = App;
  const instances = new Set();

  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

  function styles() {
    const c = { text: css('--text'), surface: css('--surface-2'), border: css('--accent'), edge: css('--muted'), hl: css('--warn'),
      bg: css('--surface'), dead: css('--faint'), mealy: css('--mealy'), moore: css('--moore'), ok: css('--ok'), bad: css('--bad'), a2: css('--accent-2') };
    return [
      { selector: 'node', style: { 'background-color': c.surface, 'border-width': 2.5, 'border-color': c.border, label: 'data(label)', color: c.text, 'font-size': 13, 'font-weight': 700, 'text-valign': 'center', 'text-halign': 'center', 'text-wrap': 'wrap', width: 'data(size)', height: 'data(size)', 'font-family': 'ui-sans-serif, system-ui, sans-serif', 'text-max-width': 120, 'transition-property': 'background-color, border-color, border-width', 'transition-duration': '0.15s' } },
      { selector: 'node.final', style: { 'border-style': 'double', 'border-width': 6 } },
      { selector: 'node.moore', style: { 'font-size': 12 } },
      { selector: 'node.start', style: { 'border-color': c.a2 } },
      { selector: 'node.dead', style: { 'border-style': 'dashed', 'border-color': c.dead, color: c.dead, opacity: 0.75 } },
      { selector: 'node.current', style: { 'background-color': c.hl, color: '#1a1200', 'border-color': c.hl, 'border-width': 4 } },
      { selector: 'node.visited', style: { 'border-color': c.hl } },
      { selector: 'node.picked', style: { 'border-color': c.hl, 'border-width': 5 } },
      { selector: 'node.good', style: { 'border-color': c.ok } },
      { selector: 'node.bad', style: { 'border-color': c.bad, 'background-color': css('--bad-bg') } },
      { selector: 'node:selected', style: { 'border-color': c.hl, 'border-width': 5, 'overlay-opacity': 0 } },
      { selector: 'node.ghost', style: { width: 1, height: 1, opacity: 0, label: '', 'border-width': 0, events: 'no' } },
      { selector: 'edge', style: { width: 2, 'line-color': c.edge, 'target-arrow-color': c.edge, 'target-arrow-shape': 'triangle', 'curve-style': 'bezier', 'control-point-step-size': 46, label: 'data(label)', color: c.text, 'font-size': 12, 'font-weight': 600, 'text-wrap': 'wrap', 'text-background-color': c.bg, 'text-background-opacity': 0.92, 'text-background-padding': 3, 'text-background-shape': 'roundrectangle', 'arrow-scale': 1.1, 'loop-direction': '-45deg', 'loop-sweep': '-70deg', 'font-family': 'ui-monospace, Menlo, monospace', 'text-rotation': 'none' } },
      { selector: 'edge.loop', style: { 'curve-style': 'bezier', 'text-margin-y': -4 } },
      { selector: 'edge.bent', style: { 'curve-style': 'unbundled-bezier', 'control-point-distances': 'data(bend)', 'control-point-weights': 0.5 } },
      { selector: 'edge.ghost', style: { 'line-color': c.a2, 'target-arrow-color': c.a2, label: '', events: 'no', width: 2.4 } },
      { selector: 'edge.active', style: { 'line-color': c.hl, 'target-arrow-color': c.hl, width: 4, color: c.hl, 'z-index': 99 } },
      { selector: 'edge.dead', style: { 'line-style': 'dashed', 'line-color': c.dead, 'target-arrow-color': c.dead, opacity: 0.6 } },
      { selector: 'edge.eps', style: { 'line-style': 'dotted' } },
      { selector: 'edge:selected', style: { 'line-color': c.hl, 'target-arrow-color': c.hl, width: 4 } },
    ];
  }

  function wrapLabels(labels, per = 2) {
    const out = [];
    for (let i = 0; i < labels.length; i += per) out.push(labels.slice(i, i + per).join(', '));
    return out.join('\n');
  }

  /** machine dict → cytoscape elements.  Mealy edge label "a/o", Moore state label "q\n/out". */
  function machineElements(M, positions) {
    const moore = M.kind === 'moore';
    const nodes = M.states.map((s) => {
      const label = moore ? `${s}\n/ ${M.state_outputs[s] ?? '?'}` : s;
      const widest = Math.max(...label.split('\n').map((l) => l.length));
      return {
      group: 'nodes', classes: (moore ? 'moore ' : 'mealy ') + (s === M.start ? 'start' : ''),
      data: { id: s, size: Math.min(130, Math.max(moore ? 64 : 54, widest * 8.4 + 22)), label },
      position: positions[s] ? { x: positions[s][0], y: positions[s][1] } : undefined,
      };
    });
    const groups = new Map();
    M.transitions.forEach((t) => {
      if (!M.states.includes(t.from) || !M.states.includes(t.to)) return;
      const k = t.from + '\u0000' + t.to;
      if (!groups.has(k)) groups.set(k, { from: t.from, to: t.to, labels: [], inputs: [] });
      const g = groups.get(k);
      g.labels.push(moore ? t.input : `${t.input}/${t.output ?? '?'}`);
      g.inputs.push(t.input);
    });
    const edges = [...groups.values()].map((g) => {
      const bend = g.from === g.to ? 0 : blockedBend(g.from, g.to, positions, M.states);
      return {
        group: 'edges', classes: (g.from === g.to ? 'loop ' : '') + (bend ? 'bent' : ''),
        data: { id: 'e:' + g.from + '→' + g.to, source: g.from, target: g.to, label: wrapLabels(g.labels), inputs: g.inputs, bend },
      };
    });
    return [...nodes, ...edges];
  }

  /** If a straight edge u→v would run through another node, return a bend distance (px) to route around it. */
  function blockedBend(u, v, pos, states) {
    const a = pos[u], b = pos[v];
    if (!a || !b) return 0;
    const dx = b[0] - a[0], dy = b[1] - a[1], len2 = dx * dx + dy * dy || 1;
    for (const s of states) {
      if (s === u || s === v || !pos[s]) continue;
      const t = ((pos[s][0] - a[0]) * dx + (pos[s][1] - a[1]) * dy) / len2;
      if (t <= 0.05 || t >= 0.95) continue;
      const px = a[0] + t * dx, py = a[1] + t * dy;
      if (Math.hypot(pos[s][0] - px, pos[s][1] - py) < 42) return dx >= 0 ? -85 : 85;
    }
    return 0;
  }

  /** FA dict (kind dfa/nfa/enfa) → elements (finals double-bordered). */
  function faElements(F) {
    const finals = new Set(F.finals);
    const nodes = F.states.map((s) => ({ group: 'nodes', classes: (finals.has(s) ? 'final ' : '') + (s === F.start ? 'start' : ''), data: { id: s, size: 54, label: s } }));
    const groups = new Map();
    F.transitions.forEach((t) => {
      const k = t.from + '\u0000' + t.to;
      if (!groups.has(k)) groups.set(k, { from: t.from, to: t.to, labels: [] });
      groups.get(k).labels.push(t.symbol);
    });
    const edges = [...groups.values()].map((g) => ({
      group: 'edges', classes: (g.from === g.to ? 'loop ' : '') + (g.labels.length === 1 && g.labels[0] === 'ε' ? 'eps' : ''),
      data: { id: 'e:' + g.from + '→' + g.to, source: g.from, target: g.to, label: wrapLabels(g.labels, 3) },
    }));
    return [...nodes, ...edges];
  }

  class Diagram {
    /** opts: {interactive, onNodeTap(id), onEdgeTap(edge), onBgDblTap(pos), onMove(id,pos), fa} */
    constructor(container, opts = {}) {
      this.opts = opts; this.el = container;
      this.cy = cytoscape({
        container, elements: [], style: styles(), minZoom: 0.25, maxZoom: 3, wheelSensitivity: 0.25,
        userZoomingEnabled: opts.zoom !== false, userPanningEnabled: true, boxSelectionEnabled: false,
        autoungrabify: !opts.interactive,
      });
      this.mode = 'select'; this.pending = null;
      instances.add(this);
      const cy = this.cy;
      cy.on('tap', 'node', (e) => { if (e.target.hasClass('ghost')) return; opts.onNodeTap && opts.onNodeTap(e.target.id(), e); });
      cy.on('tap', 'edge', (e) => { if (e.target.hasClass('ghost')) return; opts.onEdgeTap && opts.onEdgeTap(e.target, e); });
      cy.on('dbltap', (e) => { if (e.target === cy && opts.onBgDblTap) opts.onBgDblTap(e.position); });
      cy.on('tap', (e) => { if (e.target === cy && opts.onBgTap) opts.onBgTap(e.position); });
      cy.on('dragfree', 'node', (e) => { if (e.target.hasClass('ghost')) return; this.placeGhost(); opts.onMove && opts.onMove(e.target.id(), e.target.position()); });
      cy.on('drag', 'node', () => this.placeGhost());
    }

    load(elements, { fit = true, layout = 'preset', start = null } = {}) {
      const cy = this.cy;
      cy.batch(() => {
        cy.elements().remove();
        cy.add(elements);
        if (start) {
          cy.add([{ group: 'nodes', classes: 'ghost', data: { id: '__start' } }, { group: 'edges', classes: 'ghost', data: { id: '__start_e', source: '__start', target: start } }]);
        }
      });
      if (layout !== 'preset') {
        cy.layout({ name: layout, directed: true, padding: 30, spacingFactor: 1.25, animate: false, roots: start ? '#' + CSS.escape(start) : undefined }).run();
      }
      this.placeGhost();
      if (fit) this.fit();
    }

    placeGhost() {
      const g = this.cy.getElementById('__start');
      if (!g.length) return;
      const target = this.cy.getElementById('__start_e').target();
      if (target.length) g.position({ x: target.position('x') - 70, y: target.position('y') });
    }
    positions() { const p = {}; this.cy.nodes().forEach((n) => { if (!n.hasClass('ghost')) p[n.id()] = [Math.round(n.position('x')), Math.round(n.position('y'))]; }); return p; }
    fit() { this.cy.resize(); this.cy.fit(this.cy.elements(), 36); if (this.cy.zoom() > 1.35) { this.cy.zoom(1.35); this.cy.center(); } }
    restyle() { this.cy.style(styles()); }
    clearHighlights() { this.cy.elements().removeClass('current active visited picked good bad dead'); }
    setClass(ids, cls, on = true) { ids.forEach((id) => { const n = this.cy.getElementById(id); if (n.length) n[on ? 'addClass' : 'removeClass'](cls); }); }
    highlight({ state = null, from = null, to = null, visited = [] } = {}) {
      const cy = this.cy;
      cy.elements().removeClass('current active visited');
      visited.forEach((s) => cy.getElementById(s).addClass('visited'));
      if (state) cy.getElementById(state).addClass('current');
      if (from && to) cy.getElementById('e:' + from + '→' + to).addClass('active');
    }
    markDead(states) {
      const set = new Set(states);
      this.cy.nodes().forEach((n) => n.toggleClass('dead', set.has(n.id())));
      this.cy.edges().forEach((e) => e.toggleClass('dead', set.has(e.source().id()) && !e.hasClass('ghost')));
    }
    png(scale = 2) { return this.cy.png({ full: true, scale, bg: css('--surface'), maxWidth: 4000, maxHeight: 4000 }); }
    destroy() { instances.delete(this); try { this.cy.destroy(); } catch (e) { /* ignore */ } }
  }

  Diagram.restyleAll = () => instances.forEach((d) => d.restyle());
  Diagram.machineElements = machineElements;
  Diagram.faElements = faElements;
  App.Diagram = Diagram;

  /** Build a diagram for a machine in one call. positions: {state:[x,y]} (optional → server layout). */
  App.drawMachine = async (container, M, opts = {}) => {
    const d = new Diagram(container, opts);
    let pos = Object.assign({}, opts.positions || {});
    const missing = M.states.filter((s) => !pos[s]);
    if (missing.length) {
      try {
        const r = await App.api('/layout', { machine: M });
        if (missing.length > M.states.length / 2) pos = r.positions; else missing.forEach((s) => { pos[s] = r.positions[s]; });
      } catch (e) { /* fall back to breadthfirst below */ }
    }
    const haveAll = M.states.every((s) => pos[s]);
    d.load(machineElements(M, pos), { layout: haveAll ? 'preset' : 'breadthfirst', start: M.start });
    d.positionsUsed = pos;
    return d;
  };
  App.drawFA = (container, F, opts = {}) => {
    const d = new Diagram(container, opts);
    d.load(faElements(F), { layout: 'breadthfirst', start: F.start });
    return d;
  };
})();
