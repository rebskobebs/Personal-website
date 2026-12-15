// 3D Graphing Calculator: app state, parsing and drawing, undo and redo.
// The panel (ui.js) and the graph's mouse handling (interact.js) call the
// `app` object defined here.
import { View } from './scene.js';
import { parseRow, ParseError, VARS } from './parse.js';
import { buildRow } from './render.js';
import { buildProbe } from './probe.js';
import { tangentLine } from './curve2d.js';
import { surfaceCard, lineCard } from './card.js';
import { RowList, PALETTE } from './rows.js';
import { EXAMPLES } from './examples.js';
import { share, loadShared } from './share.js';
import { TOOLS, targetOf } from './tools.js';
import { initUI } from './ui.js';
import { initInteract } from './interact.js';

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
const embed = params.has('embed');
if (embed) document.body.classList.add('embed');

let nextId = 1;
const state = { rows: [], probe: null, L: 7, zScale: 1, mode: '3D' };
const S = {};
let infos = new Map(); let metas = new Map(); const groups = new Map();
let probeGroup = null; let needParse = true; let needBuild = true; let scheduled = false;
const view = new View($('#view'));
const DEFAULT_SHOW = { plane: true, traces: true, grad: true, dir: false, normal: false };

function row(id) { return state.rows.find((r) => r.id === id); }
function makeRow(text = '', opts = {}, color) {
  const used = new Set(state.rows.map((r) => r.color));
  const c = color || PALETTE.find((p) => !used.has(p)) || PALETTE[state.rows.length % PALETTE.length];
  return { id: nextId++, text, opts: { ...opts }, color: c, hidden: false };
}
function schedule() {
  if (scheduled) return;
  scheduled = true;
  requestAnimationFrame(() => { scheduled = false; refresh(); });
}
const changed = (parse = false) => { if (parse) needParse = true; needBuild = true; schedule(); };

// ---------- parse + build ----------
const rank = (r) => (/^\s*[a-zA-Z]\s*\(/.test(r.text) && r.text.includes('=') ? 0 : /^\s*[a-zA-Z]\s*=\s*[^=]*$/.test(r.text) ? 1 : 2);
let editedRow = null;
function parseAll() {
  for (const k of Object.keys(S)) delete S[k];
  const sliders = new Set();
  for (const r of state.rows) {
    const m = r.text.match(/^\s*([a-zA-Z])\s*=\s*([^=]+)$/);
    if (m && !VARS.has(m[1]) && m[1] !== 'e') sliders.add(m[1]);
  }
  const ctx = { sliders, userFns: new Map(), S };
  infos = new Map();
  for (const r of [...state.rows].sort((a, b) => rank(a) - rank(b))) {
    let info;
    try { info = parseRow(r.text, ctx); } catch (err) {
      info = { kind: 'error', message: err instanceof ParseError ? err.message : 'That can’t be read' };
    }
    if (info.kind === 'slider') {
      if (S[info.name] !== undefined) info = { kind: 'error', message: `${info.name} is already a slider` };
      else S[info.name] = info.value;
    }
    if (info.kind === 'fdef') ctx.userFns.set(info.name, { params: info.params, body: info.body });
    infos.set(r.id, info);
  }
  const edited = infos.get(editedRow);
  editedRow = null;
  if (state.mode === '2D' && (targetOf(edited) === 'surface' ||
      (edited?.kind === 'implicit' && !edited.flat) || ['pcurve', 'psurface'].includes(edited?.kind))) {
    state.mode = '3D';
    view.setMode('3D');
  }
}

function buildAll() {
  for (const [id, g] of groups) { view.clear(g); groups.delete(id); }
  metas = new Map();
  for (const r of state.rows) {
    const info = infos.get(r.id);
    if (!info || r.hidden || info.free?.length || ['error', 'empty', 'slider', 'value'].includes(info.kind)) continue;
    try {
      const { group, meta } = buildRow(info, r, view, S);
      view.content.add(group); groups.set(r.id, group); metas.set(r.id, meta);
    } catch (err) {
      console.error(err);
      infos.set(r.id, { kind: 'error', message: 'Couldn’t draw this one' });
    }
  }
  buildProbeLayer();
}

function probeInfo() {
  const p = state.probe; if (!p) return null;
  const r = row(p.rowId); const info = r && infos.get(r.id);
  if (!r || r.hidden || !info || !info.fn || info.free?.length) return null;
  if (info.curve2d || (info.kind === 'surface' && info.axis === 'z') || info.kind === 'fdef') return info;
  return null;
}

// Point P on a surface or curve, with its card at the side of the graph.
function buildProbeLayer() {
  if (probeGroup) { view.clear(probeGroup); probeGroup = null; }
  const card = $('#probeCard'); const info = probeInfo();
  if (!info) { card.hidden = true; view.setShift(0); return; }
  const curve = !!info.curve2d;
  const { group, data } = curve ? tangentLine(info, state.probe, view) : buildProbe(info, state.probe, view);
  probeGroup = group; view.content.add(group);
  card.hidden = false;
  // Keep the focused controls in the DOM while updating their results.
  const editing = card.contains(document.activeElement) && document.activeElement.matches('input');
  const output = editing ? card.cloneNode(false) : card;
  const expanded = card.querySelector('.second')?.open;
  if (curve) lineCard(output, info, data);
  else surfaceCard(output, info, state.probe, data);
  if (editing) {
    const direction = card.querySelector('.dir');
    if (direction?.contains(document.activeElement)) {
      const formula = output.querySelector('.dir')?.previousElementSibling;
      if (formula) direction.previousElementSibling.replaceWith(formula);
    } else {
      while (card.lastElementChild !== card.firstElementChild) card.lastElementChild.remove();
      card.append(...Array.from(output.children).slice(1));
    }
  }
  const details = card.querySelector('.second');
  if (details && expanded) details.open = true;
  card.style.setProperty('--c', row(state.probe.rowId).color);
  // keep the cube clear of the open card on wide screens
  view.setShift(!card.classList.contains('min') && window.innerWidth >= 760 ? Math.round(card.offsetWidth * 0.4) : 0);
}

function refresh() {
  if (needParse) { parseAll(); needBuild = true; }
  if (needBuild) buildAll();
  needParse = false; needBuild = false;
  list.sync(state.rows);
  for (const r of state.rows) {
    r.probe = state.probe?.rowId === r.id;
    list.update(r, infos.get(r.id), metas.get(r.id)); list.fixSelects(r);
  }
  view.request();
  saveSoon();
  ui.refresh();
}
function refreshProbeOnly() { buildProbeLayer(); view.request(); saveSoon(); }

// ---------- undo / redo ----------
const past = []; const future = []; let lastSnap = null; let typingTimer;
function snap() { return JSON.stringify(serial()); }
function commit() {
  clearTimeout(typingTimer);
  const s = snap();
  if (s === lastSnap) return;
  if (lastSnap !== null) { past.push(lastSnap); if (past.length > 100) past.shift(); future.length = 0; }
  lastSnap = s; ui?.refresh();
}
function commitSoon() { clearTimeout(typingTimer); typingTimer = setTimeout(commit, 700); }
function travel(from, to) {
  commit();
  if (!from.length) return;
  to.push(lastSnap); lastSnap = from.pop();
  restore(JSON.parse(lastSnap), false);
}

// ---------- rows ----------
function addRow(text = '', opts = {}, afterId) {
  const r = makeRow(text, opts);
  const i = afterId ? state.rows.findIndex((x) => x.id === afterId) : -1;
  if (i >= 0) state.rows.splice(i + 1, 0, r); else {
    // fill a trailing empty row instead of adding below it
    const last = state.rows[state.rows.length - 1];
    if (text && last && !last.text.trim()) { last.text = text; last.opts = { ...opts }; changed(true); return last.id; }
    state.rows.push(r);
  }
  changed(true);
  return r.id;
}
function removeRow(id) {
  const i = state.rows.findIndex((r) => r.id === id);
  if (i < 0) return;
  state.rows.splice(i, 1);
  if (state.probe?.rowId === id) state.probe = null;
  if (!state.rows.length) state.rows.push(makeRow());
  changed(true); commit();
}

function setSlider(r, info, val) {
  const step = ((info.max ?? 10) - (info.min ?? -10)) / 1000;
  const shown = +val.toFixed(Math.max(0, Math.ceil(-Math.log10(step))));
  info.value = shown; S[info.name] = shown;
  const tail = info.ranged ? ` from ${info.min} to ${info.max}` : '';
  r.text = `${info.name} = ${shown}${tail}`; info.tex = `${info.name}=${shown}`;
  changed();
}

let animating = false; let last = 0;
function animate() {
  if (animating) return;
  animating = true; last = performance.now();
  const tick = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const playing = state.rows.filter((r) => r.opts.playing && infos.get(r.id)?.kind === 'slider');
    if (!playing.length) { animating = false; return; }
    for (const r of playing) {
      const info = infos.get(r.id); const lo = info.min ?? -10; const hi = info.max ?? 10;
      let v = info.value + ((hi - lo) / 6) * dt * (r.opts.dir || 1);
      if (v > hi) { v = hi; r.opts.dir = -1; } else if (v < lo) { v = lo; r.opts.dir = 1; }
      setSlider(r, info, v);
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

const list = new RowList($('#rows'), {
  state, schedule,
  showToggle(k) { if (state.probe) { state.probe.show[k] = !state.probe.show[k]; changed(); commit(); } },
  setTheta(v) { if (state.probe) { state.probe.theta = (v * Math.PI) / 180; refreshProbeOnly(); commitSoon(); } },
  setText(id, text) { editedRow = id; row(id).text = text; changed(true); commitSoon(); },
  toggle(id) { const r = row(id); r.hidden = !r.hidden; changed(); commit(); },
  remove: removeRow,
  rowKey(id, e, input) {
    const i = state.rows.findIndex((r) => r.id === id);
    if (e.key === 'Enter') {
      e.preventDefault(); commit();
      const nid = addRow('', {}, id); refresh(); list.focus(nid);
    } else if (e.key === 'ArrowDown' && i < state.rows.length - 1) { e.preventDefault(); list.focus(state.rows[i + 1].id); }
    else if (e.key === 'ArrowUp' && i > 0) { e.preventDefault(); list.focus(state.rows[i - 1].id); }
    else if (e.key === 'Backspace' && input.value === '' && state.rows.length > 1) {
      e.preventDefault(); const prev = state.rows[Math.max(0, i - 1)].id;
      removeRow(id); refresh(); list.focus(prev);
    }
  },
  addSlider(name, beforeId) {
    const i = state.rows.findIndex((r) => r.id === beforeId);
    state.rows.splice(Math.max(0, i), 0, makeRow(`${name} = 1`));
    changed(true); commit();
  },
  action(id, act) {
    const r = row(id); const o = r.opts;
    if (act === 'upper' || act === 'lower') {
      const branch = infos.get(id)?.branch;
      if (!branch) return;
      commit();
      r.text = 'z = ' + (act === 'lower' ? '-' : '') + 'sqrt(' + branch + ')';
      prepareTool(id, 'surface');
      changed(true); commit();
      return;
    }
    const tool = TOOLS.find(t => t.id === act);
    if (tool) return app.applyTool(tool, id);
    const target = targetOf(infos.get(id));
    if (target && act !== 'play') prepareTool(id, target);
    if (act === 'probe') {
      if (state.probe?.rowId === id && !$('#probeCard').classList.contains('min')) state.probe = null;
      else {
        $('#probeCard').classList.remove('min');
        state.probe = { rowId: id, ...toolPoint(id), theta: 0, show: { ...DEFAULT_SHOW } };
      }
    } else if (act === 'integral') {
      o.integral = o.integral ? null : { a: '0', b: '2', c: '0', d: '2', n: 6, rule: 'mid' };
      o.opacity = o.integral ? 0.35 : undefined;
    } else if (act === 'area') {
      o.area = o.area ? null : { a: '0', b: '2', n: 8, rule: 'mid' };
    } else if (act === 'tpoint') o.tpoint = o.tpoint != null ? null : (o.tmin ?? '0');
    else if (act === 'play') { o.playing = !o.playing; if (o.playing) animate(); }
    else if (['contours', 'gradField', 'crit'].includes(act)) o[act] = !o[act];
    changed(); commit();
  },
  sliderInput(id, k, v) {
    const r = row(id); const info = infos.get(id);
    if (k === 'value') { setSlider(r, info, +v); commitSoon(); } else {
      r.opts[k] = +v; changed(); commit();
      const el = document.querySelector(`.row[data-id="${id}"] .rng`); if (el) el[k] = v;
    }
  },
  integralInput(id, k, v) { const I = row(id).opts.integral; I[k] = k === 'n' ? +v : v; changed(); commitSoon(); },
  areaInput(id, k, v) { const A = row(id).opts.area; A[k] = k === 'n' ? +v : v; changed(); commitSoon(); },
  rangeInput(id, k, v) { row(id).opts[k] = v; changed(); commitSoon(); },
});

// ---------- saving, sharing, examples ----------
function serial() {
  const pr = state.probe;
  return {
    r: state.rows.map((r) => [r.text, r.opts, r.color, r.hidden ? 1 : 0]),
    p: pr ? { i: state.rows.findIndex((r) => r.id === pr.rowId), x: +pr.x.toFixed(4), y: +pr.y.toFixed(4), t: +(pr.theta || 0).toFixed(3), s: pr.show } : null,
    L: state.L, z: state.zScale, m: state.mode,
  };
}
let saveTimer;
function saveSoon() {
  if (embed) return;
  clearTimeout(saveTimer); saveTimer = setTimeout(() => { if ($('#originalPane').hidden) share(serial(), true); }, 400);
}
function restore(d, resetCam = true) {
  state.rows = d.r.map(([text, opts, color, hidden]) => ({ ...makeRow(text, structuredClone(opts || {}), color), hidden: !!hidden }));
  state.L = d.L || 7; state.zScale = d.z || 1;
  state.probe = d.p && state.rows[d.p.i] ? { rowId: state.rows[d.p.i].id, x: d.p.x, y: d.p.y, theta: d.p.t, show: d.p.s } : null;
  setMode(d.m === '2D' ? '2D' : '3D', resetCam);
  view.setRange(state.L, state.zScale);
  if (resetCam) view.resetCamera();
  changed(true);
}
function loadExample(ex) {
  nextId = 1; state.rows = []; state.probe = null;
  ex.rows.forEach((r) => state.rows.push(makeRow(r.text, structuredClone(r.opts || {}))));
  state.L = ex.view?.L || ex.L || 7; state.zScale = 1;
  if (ex.probe) {
    const i = ex.probe.row ?? state.rows.findIndex((r) => !/^\s*[a-zA-Z]\s*=\s*[^=]*$/.test(r.text) || /^\s*[xyz]\s*=/.test(r.text));
    state.probe = { theta: 0, y: 0, ...structuredClone(ex.probe), rowId: state.rows[Math.max(0, i)].id, show: { ...DEFAULT_SHOW, ...(ex.probe.show || {}) } };
  }
  setMode(ex.mode || '3D', false);
  view.setRange(state.L, 1); view.resetCamera();
  changed(true); commit();
}
function setMode(m, reset = true) {
  state.mode = m; view.setMode(m);
  if (reset) view.resetCamera();
  changed();
}

function prepareTool(id, target) {
  row(id).hidden = false;
  const mode = target === 'curve' ? '2D' : '3D';
  if (mode !== state.mode) setMode(mode);
}

function toolPoint(id) {
  const info = infos.get(id);
  const prev = state.probe;
  const candidates = [[1, 1], [0.5, 0.5], [0, 0]];
  if (prev?.rowId === id) candidates.unshift([prev.x, prev.y]);
  for (const [x, y] of candidates) {
    if (Math.abs(info.fn(x, y)) <= view.zMax) return { x, y };
  }
  const grid = metas.get(id)?.grid;
  if (grid) {
    const { pos, valid } = grid;
    const k = valid.findIndex((v, i) => v && Math.abs(pos[3*i+2]) <= view.zMax);
    if (k >= 0) return { x: pos[3*k], y: pos[3*k+1] };
  }
  return { x: 1, y: 1 };
}

const app = {
  applyTool(tool, id, point) {
    prepareTool(id, tool.target);
    if (tool.example.probe) $('#probeCard').classList.remove('min');
    tool.apply(app, id, point || (tool.target === 'pcurve' ? {} : toolPoint(id)));
  },
  state, view, S, embed, EXAMPLES, row, makeRow,
  get infos() { return infos; }, get metas() { return metas; }, get groups() { return groups; },
  get probeGroup() { return probeGroup; },
  schedule, changed, commit, refreshProbeOnly, addRow, removeRow, loadExample, serial,
  focusRow: (id) => list.focus(id),
  undo: () => travel(past, future), redo: () => travel(future, past),
  canUndo: () => past.length > 0 || (lastSnap !== null && snap() !== lastSnap), canRedo: () => future.length > 0,
  setMode(m) { setMode(m); commit(); },
  setRange(L) { state.L = L; view.setRange(L, state.zScale); changed(); commit(); },
  setZScale(z) { state.zScale = z; view.setRange(state.L, z); changed(); commit(); },
  resetView() { view.controls.autoRotate = false; state.zScale = 1; state.L = 7; view.setRange(7, 1); view.resetCamera(); changed(); commit(); },
  setProbe(id, x, y, show) {
    const prev = state.probe;
    state.probe = { rowId: id, x, y, theta: prev?.theta || 0, show: show || prev?.show || { ...DEFAULT_SHOW } };
    changed(); commit();
  },
  clearProbe() { state.probe = null; changed(); commit(); },
  setOpt(id, k, v) { row(id).opts[k] = v; changed(); commit(); },
  insertRows(rows) {
    let first = null;
    rows.forEach((r) => { const id = addRow(r.text, structuredClone(r.opts || {})); first ??= id; });
    changed(true); commit();
    return first;
  },
};

// scroll: more or fewer units on the axes, smoothly
view.onRangeWheel = (dy) => {
  const L = Math.max(0.5, Math.min(200, state.L * Math.exp(dy * 0.0015)));
  if (Math.abs(L - state.L) < 1e-9) return;
  state.L = L; view.setRange(L, state.zScale); changed(); commitSoon();
};

const ui = initUI(app);
initInteract(app);

// ---------- start ----------
const shared = loadShared();
const exParam = params.get('ex');
if (shared) { restore(shared); commit(); } else loadExample(EXAMPLES.find((x) => x.id === exParam) || EXAMPLES[0]);
if (state.rows.some((r) => r.opts.playing)) animate();
window.calc3d = app;
