// Buttons and menus, laid out like the original: Reset, 2D, 3D and the
// range over the graph; Undo, Redo, Tools, Shapes and Calculator over the
// rows; the keypad at the bottom.
import { TOOLS, SHAPES, targetOf } from './tools.js';
import { parseRow } from './parse.js';
import { copy, share } from './share.js';
import { fmt } from './calculus.js';

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const RANGES = [1, 2, 3, 5, 7, 10, 15, 20, 30, 50, 70, 100];
// the original's keypad; "other functions" spans two keys, Enter all four
const KEYS = [
  ['sin', 'cos', 'tan', 'sqrt'], ['e', 'ln', 'other functions'], ['pi', '(', ')', ','],
  ['7', '8', '9', '/'], ['4', '5', '6', '*'], ['1', '2', '3', '-'], ['0', '.', '^', '+'],
  ['x', 'y', 'z', '='], ['Enter'],
];
const OTHER = ['sec', 'csc', 'cot', 'asin', 'acos', 'atan', 'abs', 'log'];
const INSERT = { sin: 'sin(', cos: 'cos(', tan: 'tan(', sqrt: 'sqrt(', ln: 'ln(' };

export function initUI(app) {
  const { view, state } = app;
  let toastTimer; let lastInput = null; let calcMode = false;
  const toast = (text) => {
    const t = $('#toast'); t.textContent = text; t.classList.add('show');
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 2400);
  };
  app.toast = toast;

  // ---------- Tools and Shapes menus (over the rows, as in the original) ----------
  const menus = { tools: $('#toolsMenu'), shapes: $('#shapesMenu') };
  const closeMenus = () => {
    Object.values(menus).forEach((m) => { m.hidden = true; });
    document.querySelectorAll('[data-menu]').forEach((b) => b.classList.remove('on'));
  };
  const openMenu = (name) => {
    const was = menus[name].hidden; closeMenus(); menus[name].hidden = !was;
    menus[name].scrollTop = 0;
    document.querySelector(`[data-menu="${name}"]`).classList.toggle('on', was);
  };
  document.querySelectorAll('[data-menu]').forEach((b) => { b.onclick = (e) => { e.stopPropagation(); openMenu(b.dataset.menu); }; });
  document.addEventListener('click', (e) => { if (!e.target.closest('.menu, [data-menu]')) closeMenus(); });

  const head = (title, tip) => `<div class="menu-head"><b>${title}</b><span>${tip}</span><button class="x" data-close aria-label="Close">×</button></div>`;
  menus.tools.innerHTML = head('Tools', 'Click to use on your equation, or drag onto the graph.')
    + `<div class="menu-grid">${TOOLS.map((t) => `<button class="cell" draggable="true" data-tool="${t.id}"><b>${t.name}</b><span>${t.hint}</span><em>${t.how}</em></button>`).join('')}</div>`;
  menus.shapes.innerHTML = head('Shapes', 'Click one to add it.')
    + `<div class="menu-grid">${SHAPES.map((s, i) => `<button class="cell" data-shape="${i}"><b>${s.name}</b><span>${esc(s.text)}</span></button>`).join('')}</div>`;
  Object.values(menus).forEach((m) => m.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) closeMenus(); }));

  menus.tools.addEventListener('dragstart', (e) => {
    const b = e.target.closest('[data-tool]'); if (!b) return;
    e.dataTransfer.setData('text/calc3d-tool', b.dataset.tool);
    e.dataTransfer.effectAllowed = 'copy';
    document.body.classList.add('dragging-tool');
    setTimeout(closeMenus, 0);
  });
  document.addEventListener('dragend', () => document.body.classList.remove('dragging-tool'));
  menus.tools.addEventListener('click', (e) => {
    const b = e.target.closest('[data-tool]'); if (!b) return;
    const tool = TOOLS.find(t => t.id === b.dataset.tool);
    closeMenus();
    const selected = lastInput?.closest('.row')?.dataset.id;
    const visible = state.rows.filter(r => !r.hidden && r.text.trim());
    const current = visible.find(r => String(r.id) === selected);
    const matches = visible.filter(r => targetOf(app.infos.get(r.id)) === tool.target);
    const r = current || (matches.length === 1 ? matches[0] : null);
    if (r && matches.includes(r)) {
      app.applyTool(tool, r.id);
      toast(tool.name + ' · Row ' + (state.rows.indexOf(r) + 1));
    } else {
      const form = { surface: 'z = f(x, y)', curve: 'y = f(x)', pcurve: '(x(t), y(t), z(t))' };
      toast('Select a row with ' + form[tool.target] + ' first.');
    }
  });
  menus.shapes.addEventListener('click', (e) => {
    const b = e.target.closest('[data-shape]'); if (!b) return;
    const s = SHAPES[+b.dataset.shape];
    const mode = s.name.includes('(2D)') ? '2D' : '3D';
    if (mode !== state.mode) app.setMode(mode);
    const id = app.insertRows([{ text: s.text, opts: s.opts }]); closeMenus();
    requestAnimationFrame(() => app.focusRow(id));
  });

  // ---------- rows area: add a row, examples ----------
  $('#addRow').onclick = () => { const id = app.addRow(); app.schedule(); requestAnimationFrame(() => app.focusRow(id)); };
  $('#examples').innerHTML = app.EXAMPLES.map((ex, i) => `<button data-ex="${i}" title="${esc(ex.blurb)}">${ex.title}</button>`).join('');
  $('#examples').onclick = (e) => { const b = e.target.closest('[data-ex]'); if (b) app.loadExample(app.EXAMPLES[+b.dataset.ex]); };

  // ---------- Undo, Redo, Calculator ----------
  $('#undoBtn').onclick = () => app.undo();
  $('#redoBtn').onclick = () => app.redo();
  document.addEventListener('keydown', (e) => {
    if (!(e.metaKey || e.ctrlKey) || e.key.toLowerCase() !== 'z' || document.activeElement?.matches('input')) return;
    e.preventDefault(); if (e.shiftKey) app.redo(); else app.undo();
  });
  $('#calcBtn').onclick = () => {
    calcMode = !calcMode;
    $('#graphPane').hidden = calcMode; $('#calcPane').hidden = !calcMode;
    $('#calcBtn').classList.toggle('on', calcMode);
    if (calcMode) $('#calcInput').focus();
  };
  const history = [];
  function calculate() {
    const input = $('#calcInput'); const text = input.value.trim(); if (!text) return;
    let out;
    try {
      const info = parseRow(text, { sliders: new Set(Object.keys(app.S)), userFns: new Map(), S: app.S });
      if (info.kind !== 'value') throw new Error('Use numbers only here');
      out = { text, value: fmt(info.fn(), 10) };
    } catch (err) { out = { text, error: err.message }; }
    history.push(out); input.value = '';
    $('#calcHistory').innerHTML = history.map((h) => `<div class="calc-line"><span>${esc(h.text)}</span>${h.error ? `<em>${esc(h.error)}</em>` : `<b>= ${esc(h.value)}</b>`}</div>`).join('');
    $('#calcHistory').scrollTop = 1e6;
  }
  $('#calcInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); calculate(); } });

  // ---------- keypad ----------
  $('#keys').innerHTML = KEYS.map((row) => row.map((k) => {
    const span = k === 'Enter' ? 4 : k === 'other functions' ? 2 : 1;
    return `<button class="key ${k === 'Enter' ? 'enter' : ''}" style="grid-column: span ${span}" data-key="${k}">${k}</button>`;
  }).join('')).join('');
  $('#otherFns').innerHTML = OTHER.map((f) => `<button class="key" data-key="${f}">${f}</button>`).join('');
  document.addEventListener('focusin', (e) => { if (e.target.matches('.expr, #calcInput')) lastInput = e.target; });
  const keypad = $('#keypad');
  keypad.addEventListener('pointerdown', (e) => { if (e.target.closest('.key')) e.preventDefault(); }); // keep the caret
  keypad.addEventListener('click', (e) => {
    const b = e.target.closest('.key'); if (!b) return;
    const k = b.dataset.key;
    if (k === 'other functions') { $('#otherFns').hidden = !$('#otherFns').hidden; return; }
    $('#otherFns').hidden = true;
    let input = calcMode ? $('#calcInput') : (lastInput && document.contains(lastInput) && lastInput.id !== 'calcInput' ? lastInput : null);
    if (!input) input = document.querySelector('.row:last-child .expr');
    if (!input) return;
    input.focus();
    if (k === 'Enter') { input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); return; }
    const text = INSERT[k] ?? (OTHER.includes(k) ? `${k}(` : k);
    const s = input.selectionStart ?? input.value.length; const end = input.selectionEnd ?? s;
    input.setRangeText(text, s, end, 'end');
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });
  $('#keypadToggle').onclick = () => keypad.classList.toggle('closed');
  // small screens: keypad folded and the P card minimised, whenever the width crosses 760px
  let narrow = null;
  const fit = () => {
    const now = window.innerWidth < 760;
    if (now === narrow) return;
    narrow = now;
    keypad.classList.toggle('closed', now);
    $('#probeCard').classList.toggle('min', now);
    app.refreshProbeOnly();
  };
  window.addEventListener('resize', fit);
  requestAnimationFrame(() => { fit(); if (app.embed) keypad.classList.add('closed'); }); // embedded: more room for rows

  // ---------- over the graph: Reset, 2D, 3D, range, full screen ----------
  $('#resetBtn').onclick = () => app.resetView();
  document.querySelectorAll('[data-mode]').forEach((b) => { b.onclick = () => app.setMode(b.dataset.mode); });
  const stepRange = (dir) => {
    const i = RANGES.findIndex((r) => r >= state.L - 1e-9);
    app.setRange(RANGES[Math.max(0, Math.min(RANGES.length - 1, (i < 0 ? RANGES.length - 1 : i) + dir))]);
  };
  $('#zoomIn').onclick = () => stepRange(-1);
  $('#zoomOut').onclick = () => stepRange(1);
  $('#fitZ').onclick = () => {
    let lo = Infinity; let hi = -Infinity;
    for (const m of app.metas.values()) {
      if (!m.grid) continue;
      const { pos, valid } = m.grid;
      for (let k = 0; k < valid.length; k++) if (valid[k]) { lo = Math.min(lo, pos[3 * k + 2]); hi = Math.max(hi, pos[3 * k + 2]); }
    }
    const span = Math.max(Math.abs(lo), Math.abs(hi));
    const z = Number.isFinite(span) && span > 0 ? Math.min(20, Math.max(0.02, state.L / (span * 1.05))) : 1;
    app.setZScale(Math.abs(z - state.zScale) < 1e-6 ? 1 : z);
    toast(state.zScale === 1 ? 'Equal scales on all axes' : `z axis squeezed ×${+state.zScale.toFixed(2)} to fit`);
  };
  $('#spinBtn').onclick = (e) => { view.controls.autoRotate = !view.controls.autoRotate; e.currentTarget.classList.toggle('on', view.controls.autoRotate); };

  // ---------- Improved / CMU Graphics: one page, two versions ----------
  let original = null;
  function showVersion(v) {
    const orig = v === 'original';
    $('#helpBtn').hidden = orig;
    $('#shareBtn').hidden = orig;
    $('#pngBtn').disabled = orig && $('#cmuCanvas').hidden;
    $('#improvedPane').hidden = orig; $('#originalPane').hidden = !orig;
    document.querySelectorAll('[data-version]').forEach((b) => { const on = b.dataset.version === v; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
    if (!orig) { view.resize(); app.schedule(); }
    window.history.replaceState(null, '', location.pathname + location.search + (orig ? '#original' : location.hash.replace('#original', '')));
  }
  document.querySelectorAll('[data-version]').forEach((b) => { b.onclick = () => showVersion(b.dataset.version); });
  $('#runBtn').onclick = async () => {
    const stage = $('#cmuStage'); const btn = $('#runBtn');
    btn.disabled = true; stage.classList.add('loading');
    try {
      original ??= await import('../../original/runner.js');
      await original.runOriginal({ canvas: $('#cmuCanvas'), status: $('#cmuStatus'), base: '../original/' });
      stage.classList.remove('loading'); stage.classList.add('running');
      $('#cmuCanvas').hidden = false;
      $('#pngBtn').disabled = false;
      if (!$('#originalPane').hidden) $('#cmuCanvas').focus();
    } catch (err) {
      console.error(err); stage.classList.remove('loading');
      $('#cmuStatus').textContent = `Sorry, it couldn’t start here: ${err.message}`; btn.disabled = false;
    }
  };
  if (location.hash === '#original') showVersion('original');

  $('#fullBtn').onclick = () => {
    const stage = $('.stage');
    if (document.fullscreenElement) document.exitFullscreen();
    else if (stage.requestFullscreen) stage.requestFullscreen().catch(() => stage.classList.toggle('maxed'));
    else stage.classList.toggle('maxed');
  };

  // ---------- header ----------
  $('#shareBtn').onclick = async () => { const url = share(app.serial()); toast((await copy(url)) ? 'Link copied' : 'The link is in the address bar'); };
  $('#pngBtn').onclick = () => {
    const a = document.createElement('a');
    a.href = $('#originalPane').hidden ? view.png() : $('#cmuCanvas').toDataURL('image/png');
    a.download = '3d-graph.png';
    a.click();
  };
  $('#themeBtn').onclick = () => {
    const dark = document.documentElement.getAttribute('data-theme') !== 'dark';
    if (dark) document.documentElement.setAttribute('data-theme', 'dark'); else document.documentElement.removeAttribute('data-theme');
    try { localStorage.setItem('theme', dark ? 'dark' : 'light'); } catch { /* private mode */ }
    view.setTheme(dark); app.changed();
  };
  $('#helpBtn').onclick = () => { $('#help').hidden = false; };
  $('#help').onclick = (e) => { if (e.target.id === 'help' || e.target.closest('[data-close]')) $('#help').hidden = true; };
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { $('#help').hidden = true; closeMenus(); } });

  return {
    refresh() {
      $('#undoBtn').disabled = !app.canUndo(); $('#redoBtn').disabled = !app.canRedo();
      document.querySelectorAll('[data-mode]').forEach((b) => b.classList.toggle('on', b.dataset.mode === state.mode));
      $('#rangeLabel').textContent = `Range: −${fmt(state.L, 3)} to ${fmt(state.L, 3)}`;
      $('#spinBtn').classList.toggle('on', view.controls.autoRotate);
      $('#fitZ').hidden = state.mode === '2D'; $('#spinBtn').hidden = state.mode === '2D';
    },
  };
}
