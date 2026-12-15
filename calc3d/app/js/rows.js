// The expression rows on the right: one card per row, with the typed text,
// a typeset preview, the tools for that row and its results.
import { fmt, niceStep } from './calculus.js';

const K = (s) => {
  try { return globalThis.katex.renderToString(s, { throwOnError: false, displayMode: false }); } catch { return ''; }
};
// numbers for LaTeX: ASCII minus and braces around exponents
const kn = (v, d) => fmt(v, d).replace(/−/g, '-').replace(/×10\^(-?\d+)/, '\\times10^{$1}').replace('∞', '\\infty');
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

export const PALETTE = ['#2f6fd6', '#d1453b', '#2e9d5b', '#8e44ad', '#e08a1e', '#0f9aa8', '#c2185b', '#5d6d7e'];

const isNum = (v) => /^\s*-?(\d+\.?\d*|\.\d+)\s*$/.test(String(v));
const stepFor = (L) => (L <= 3 ? 0.05 : L <= 10 ? 0.1 : 0.5);
// A number line from -L to L with two handles: the left and right ends of
// a range. The boxes at each end can also be typed in (e.g. "x" for y).
function numberLine(attr, k1, k2, v1, v2, name, L) {
  const step = niceStep(2 * L, 10); const lab = niceStep(2 * L, 4); let ticks = '';
  for (let t = Math.ceil(-L / step) * step; t <= L + 1e-9; t += step) {
    const p = (((t + L) / (2 * L)) * 100).toFixed(2);
    const major = Math.abs(t / lab - Math.round(t / lab)) < 1e-6;
    ticks += `<i class="tk ${major ? 'mj' : ''}" style="left:${p}%">${major ? `<b>${fmt(t, 3)}</b>` : ''}</i>`;
  }
  return `<div class="nl" data-attr="${attr}">
    <span class="nl-name">${name}</span>
    <input class="bv" data-${attr}="${k1}" value="${esc(v1)}" aria-label="${name}: left end">
    <div class="nl-track" data-l="${L}"><div class="nl-line"></div><div class="nl-sel"></div>${ticks}
      <button class="nl-h" data-end="1" aria-label="${name}: drag the left end"></button><button class="nl-h" data-end="2" aria-label="${name}: drag the right end"></button></div>
    <input class="bv" data-${attr}="${k2}" value="${esc(v2)}" aria-label="${name}: right end">
  </div>`;
}

// Place the handles and the highlighted stretch from the two boxes.
function layoutLine(nl) {
  const [b1, b2] = nl.querySelectorAll('.bv'); const track = nl.querySelector('.nl-track');
  const L = +track.dataset.l; const pct = (v) => Math.max(0, Math.min(100, ((v + L) / (2 * L)) * 100));
  const [h1, h2] = nl.querySelectorAll('.nl-h'); const sel = nl.querySelector('.nl-sel');
  const p1 = isNum(b1.value) ? pct(+b1.value) : null; const p2 = isNum(b2.value) ? pct(+b2.value) : null;
  h1.hidden = p1 === null; h2.hidden = p2 === null;
  if (p1 !== null) h1.style.left = `${p1}%`;
  if (p2 !== null) h2.style.left = `${p2}%`;
  const lo = p1 ?? 0; const hi = p2 ?? 100;
  sel.style.left = `${Math.min(lo, hi)}%`; sel.style.width = `${Math.abs(hi - lo)}%`;
  sel.classList.toggle('open', p1 === null || p2 === null); // an end that depends on x
}

const isZSurface = (info) => info && (info.kind === 'surface' || info.kind === 'fdef') && info.fn && (info.axis || 'z') === 'z';
const chip = (k, t, on) => `<button class="chip ${on ? 'on' : ''}" data-act="${k}">${t}</button>`;

function signature(row, info, L) {
  const o = row.opts;
  return [info?.kind, !!info?.branch, !!info?.fn, info?.free?.length, info?.axis, info?.name, info?.curve2d, info?.min, info?.max, !!o.integral, !!o.area, o.tpoint != null,
    !!o.contours, !!o.gradField, !!o.crit, !!o.playing, row.probe, L].join('|');
}

export class RowList {
  constructor(host, app) { this.host = host; this.app = app; this.els = new Map(); }

  sync(rows) {
    for (const [id, el] of this.els) if (!rows.some((r) => r.id === id)) { el.remove(); this.els.delete(id); }
    rows.forEach((row, i) => {
      let el = this.els.get(row.id);
      if (!el) { el = this.create(row); this.els.set(row.id, el); }
      if (this.host.children[i] !== el) this.host.insertBefore(el, this.host.children[i] || null);
      el.querySelector('.idx').textContent = i + 1;
    });
  }

  create(row) {
    const el = document.createElement('div');
    el.className = 'row'; el.dataset.id = row.id;
    el.innerHTML = `
      <button class="dot" title="Show or hide" aria-label="Show or hide"></button>
      <div class="row-main">
        <div class="in"><span class="idx"></span><input class="expr" spellcheck="false" autocomplete="off" autocapitalize="off" placeholder="Type an expression, e.g. z = x^2 - y^2"></div>
        <div class="pretty"></div>
        <div class="msg"></div>
        <div class="extra"></div>
        <div class="live"></div>
      </div>
      <button class="del" title="Delete" aria-label="Delete row">×</button>`;
    const input = el.querySelector('.expr');
    input.value = row.text;
    input.addEventListener('input', () => this.app.setText(row.id, input.value));
    input.addEventListener('keydown', (e) => this.app.rowKey(row.id, e, input));
    el.querySelector('.dot').addEventListener('click', () => this.app.toggle(row.id));
    el.querySelector('.del').addEventListener('click', () => this.app.remove(row.id));
    el.addEventListener('click', (e) => {
      const b = e.target.closest('[data-act], [data-slider]'); if (!b) return;
      if (b.dataset.slider) this.app.addSlider(b.dataset.slider, row.id);
      else this.app.action(row.id, b.dataset.act);
    });
    el.querySelector('.extra').addEventListener('input', (e) => this.onInput(row.id, e));
    el.querySelector('.extra').addEventListener('pointerdown', (e) => this.dragEnd(row.id, e));
    return el;
  }

  focus(id, end = true) {
    const input = this.els.get(id)?.querySelector('.expr');
    if (!input) return;
    input.focus();
    if (end) input.setSelectionRange(input.value.length, input.value.length);
  }

  update(row, info, meta) {
    const el = this.els.get(row.id); if (!el) return;
    el.style.setProperty('--c', row.color);
    el.classList.toggle('hidden', !!row.hidden);
    el.classList.toggle('error', info?.kind === 'error');
    const input = el.querySelector('.expr');
    if (input.value !== row.text && (document.activeElement !== input || info?.kind === 'slider')) input.value = row.text;
    const pretty = el.querySelector('.pretty'); const texKey = info?.tex || '';
    if (pretty.dataset.tex !== texKey) { pretty.dataset.tex = texKey; pretty.innerHTML = texKey && info?.kind !== 'slider' ? K(texKey) : ''; }
    let m = '';
    if (info?.kind === 'error') m = `<span class="err">${esc(info.message)}</span>`;
    else if (info?.free?.length) m = `Add slider: ${info.free.map((f) => `<button class="chip" data-slider="${f}">${f}</button>`).join(' ')}`;
    else if (info?.kind === 'value') m = `= <b>${fmt(info.fn(), 8)}</b>`;
    const msg = el.querySelector('.msg');
    if (msg.dataset.m !== m) { msg.dataset.m = m; msg.innerHTML = m; }
    const extra = el.querySelector('.extra'); const sig = signature(row, info, this.app.state.L);
    if (extra.dataset.sig !== sig) { extra.dataset.sig = sig; extra.innerHTML = this.extraHTML(row, info); }
    extra.querySelectorAll('.nl').forEach(layoutLine);
    if (info?.kind === 'slider') {
      const r = extra.querySelector('.rng');
      if (r && document.activeElement !== r) r.value = info.value;
    }
    el.querySelector('.live').innerHTML = this.liveHTML(row, meta);
  }

  extraHTML(row, info) {
    const o = row.opts;
    if (!info || info.free?.length) return '';
    if (info.kind === 'slider') {
      return `<div class="slider"><button class="play" data-act="play" title="Play" aria-label="Play">${o.playing ? '❚❚' : '▶'}</button>
        <span class="end">${fmt(info.min, 3)}</span><input type="range" class="rng" data-k="value" min="${info.min}" max="${info.max}" step="any" value="${info.value}" aria-label="${info.name}"><span class="end">${fmt(info.max, 3)}</span></div>`;
    }
    if (info.branch) {
      return `<div class="tools"><span class="tools-label">Choose a branch for calculus</span>
        ${chip('upper', 'Upper (+√)')}${chip('lower', 'Lower (−√)')}</div>`;
    }
    if (info.kind === 'implicit' || (info.kind === 'surface' && info.axis !== 'z' && !info.curve2d) || info.kind === 'psurface') {
      return '<div class="muted small">Partial derivatives and tangent planes need a surface written as z = f(x, y).</div>';
    }
    if (isZSurface(info)) {
      let h = `<div class="tools"><span class="tools-label">Use a tool:</span>
        ${chip('probe', 'Point &amp; tangent plane', row.probe)}${chip('partials', 'Partial derivatives')}${chip('gradient', 'Gradient')}${chip('directional', 'Directional derivative')}${chip('contours', 'Level curves', o.contours)}${chip('gradField', '∇ Gradient field', o.gradField)}${chip('crit', 'Critical points', o.crit)}${chip('integral', '∬ Double integral', o.integral)}</div>`;
      if (o.integral) {
        const I = o.integral;
        const L = this.app.state.L;
        h += `<div class="integral"><div class="bounds">
          ${numberLine('i', 'a', 'b', I.a, I.b, 'x', L)}
          ${numberLine('i', 'c', 'd', I.c, I.d, 'y', L)}</div>
          <p class="hint-sm">Drag the ends along each line, or type them. y ends can use x, like 0 to x.</p>
          <div class="nrow"><span>boxes</span><input type="range" data-i="n" min="1" max="40" step="1" value="${esc(I.n)}"><span class="nval">${esc(I.n)}×${esc(I.n)}</span></div></div>`;
      }
      return h;
    }
    if (info.curve2d) {
      let h = `<div class="tools"><span class="tools-label">Use a tool:</span>${chip('probe', 'Tangent line', row.probe)}${chip('area', '∫ Area under the curve', o.area)}</div>`;
      if (o.area) {
        const A = o.area;
        const L = this.app.state.L;
        h += `<div class="integral"><div class="bounds">${numberLine('a', 'a', 'b', A.a, A.b, 'x', L)}</div>
          <div class="nrow"><span>rectangles</span><input type="range" data-a="n" min="1" max="100" step="1" value="${esc(A.n)}"><span class="nval">${esc(A.n)}</span></div></div>`;
      }
      return h;
    }
    if (info.kind === 'pcurve') {
      return `<div class="range">t from <input data-r="tmin" value="${esc(o.tmin ?? '0')}"> to <input data-r="tmax" value="${esc(o.tmax ?? '2pi')}">${chip('tpoint', 'Velocity', o.tpoint != null)}</div>
        ${o.tpoint != null ? `<div class="range">at t = <input data-r="tpoint" value="${esc(o.tpoint)}"></div>` : ''}`;
    }
    if (info.kind === 'psurface') {
      return `<div class="range">u from <input data-r="umin" value="${esc(o.umin ?? '0')}"> to <input data-r="umax" value="${esc(o.umax ?? '2pi')}"></div>
        <div class="range">v from <input data-r="vmin" value="${esc(o.vmin ?? '0')}"> to <input data-r="vmax" value="${esc(o.vmax ?? '2pi')}"></div>`;
    }
    return '';
  }

  liveHTML(row, meta) {
    if (!meta || row.hidden) return '';
    let h = '';
    if (meta.integral) {
      const I = meta.integral;
      if (typeof I.error === 'string') h += `<p class="err">${esc(I.error)}</p>`;
      else h += `<div class="result">${K(`\\textstyle\\sum f\\,\\Delta A = ${kn(I.sum, 6)}`)}<span class="muted"> ${I.n}×${I.n} boxes</span></div>
        <div class="result">${K(`\\textstyle\\iint_R f\\,dA \\approx ${kn(I.value, 8)}`)}</div>`;
    }
    if (meta.area) {
      const A = meta.area;
      h += `<div class="result">${K(`\\textstyle\\sum f(x)\\,\\Delta x = ${kn(A.sum, 6)}`)}<span class="muted"> ${A.n} rectangles</span></div>
        <div class="result">${K(`\\textstyle\\int_{${kn(A.a, 4)}}^{${kn(A.b, 4)}} f(x)\\,dx \\approx ${kn(A.value, 8)}`)}</div>`;
    } else if (meta.error) h += `<p class="err">${esc(meta.error)}</p>`;
    if (meta.crit) {
      const c = meta.crit;
      if (!c.length) h += '<p class="muted small">No critical points in view.</p>';
      else {
        h += `<ul class="crit">${c.slice(0, 8).map((p) => `<li><span class="tag ${p.type}">${p.type}</span> (${fmt(p.x, 4)}, ${fmt(p.y, 4)}, ${fmt(p.z, 4)})</li>`).join('')}</ul>`;
        if (c.length > 8) h += `<p class="muted small">and ${c.length - 8} more in view</p>`;
      }
    }
    if (meta.curve) {
      const { t, p, v, speed } = meta.curve;
      h += `<div class="result">${K(`\\mathbf r(${kn(t, 3)}) = (${p.map((q) => kn(q, 3)).join(', ')})`)}</div>
        <div class="result">${K(`\\mathbf r'(t) = \\langle ${v.map((q) => kn(q, 3)).join(', ')} \\rangle,\\ |\\mathbf r'| = ${kn(speed, 4)}`)}</div>`;
    }
    return h;
  }

  // Drag a number-line handle: the box beside it follows, and the ends can't cross.
  dragEnd(id, e) {
    const h = e.target.closest('.nl-h'); if (!h) return;
    e.preventDefault(); h.setPointerCapture(e.pointerId);
    const nl = h.closest('.nl'); const track = nl.querySelector('.nl-track'); const boxes = nl.querySelectorAll('.bv');
    const mine = boxes[h.dataset.end === '1' ? 0 : 1]; const other = boxes[h.dataset.end === '1' ? 1 : 0];
    const attr = nl.dataset.attr; const key = mine.dataset[attr];
    const move = (ev) => {
      const r = track.getBoundingClientRect(); const L = +track.dataset.l; const st = stepFor(L);
      let v = Math.round((-L + ((ev.clientX - r.left) / r.width) * 2 * L) / st) * st;
      v = Math.max(-L, Math.min(L, v));
      if (isNum(other.value)) v = h.dataset.end === '1' ? Math.min(v, +other.value - st) : Math.max(v, +other.value + st);
      const dec = Math.max(0, -Math.floor(Math.log10(st)));
      mine.value = String(+v.toFixed(dec));
      layoutLine(nl);
      if (attr === 'i') this.app.integralInput(id, key, mine.value); else this.app.areaInput(id, key, mine.value);
    };
    move(e);
    h.onpointermove = move;
    h.onpointerup = () => { h.onpointermove = null; h.onpointerup = null; };
  }

  onInput(id, e) {
    const t = e.target;
    if (t.classList.contains('bv')) layoutLine(t.closest('.nl'));
    if (t.dataset.k) this.app.sliderInput(id, t.dataset.k, t.value);
    else if (t.dataset.i) {
      if (t.dataset.i === 'n') t.parentElement.querySelector('.nval').textContent = `${t.value}×${t.value}`;
      this.app.integralInput(id, t.dataset.i, t.value);
    } else if (t.dataset.a) {
      if (t.dataset.a === 'n') t.parentElement.querySelector('.nval').textContent = t.value;
      this.app.areaInput(id, t.dataset.a, t.value);
    } else if (t.dataset.r) this.app.rangeInput(id, t.dataset.r, t.value);
  }

  fixSelects() { /* nothing to sync any more */ }
}
