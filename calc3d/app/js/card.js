// The Point P card at the side of the graph: f, ∂f/∂x, ∂f/∂y, the
// gradient, tangent plane, direction and normal. It can be minimised.
import { fmt } from './calculus.js';

const ok = Number.isFinite;
const K = (s) => { try { return globalThis.katex.renderToString(s, { throwOnError: false }); } catch { return s; } };
const n = (v) => fmt(v, 4).replace(/−/g, '-').replace(/×10\^(-?\d+)/, '\\times10^{$1}').replace('∞', '\\infty');
const sgn = (v) => (v < 0 ? `- ${n(-v)}` : `+ ${n(v)}`);
const deg = (t) => Math.round((((t * 180) / Math.PI) % 360 + 360) % 360);

function head(title, inputs, min) {
  return `<div class="card-head" data-drag><b>${title}</b>${inputs}
    <button class="x" data-act="min" title="${min ? 'Maximise' : 'Minimise'}" aria-label="${min ? 'Maximise' : 'Minimise'}">${min ? '▢' : '–'}</button>
    <button class="x" data-act="close" title="Remove the point" aria-label="Remove the point">×</button></div>`;
}

export function surfaceCard(el, info, probe, p) {
  const min = el.classList.contains('min');
  const inputs = `<label>x <input type="number" step="0.1" data-k="x" value="${+p.x.toFixed(4)}"></label>
    <label>y <input type="number" step="0.1" data-k="y" value="${+p.y.toFixed(4)}"></label>`;
  if (![p.z, p.fx, p.fy].every(ok)) {
    el.innerHTML = `${head('Point P', inputs, min)}<p class="muted">${ok(p.z) ? 'No finite partial derivatives here.' : 'Outside the function’s domain.'} Change x or y to move P.</p>`;
    return;
  }
  const show = probe.show;
  const dfx = info.dxTex ? `${info.dxTex} = ` : ''; const dfy = info.dyTex ? `${info.dyTex} = ` : '';
  const kind = p.type ? `<div class="note">∇f = 0 here: ${p.type === 'unclear' ? 'the second-derivative test can’t tell' : `a local <b>${p.type === 'saddle' ? 'saddle point' : p.type === 'max' ? 'maximum' : 'minimum'}</b>`}.</div>` : '';
  const nv = [-p.fx, -p.fy, 1]; const nl = Math.hypot(...nv);
  el.innerHTML = `${head('Point P', inputs, min)}
    <div class="m">${K(`f(P) = ${n(p.z)}`)}</div>
    <div class="m"><span class="sw" style="background:#d1453b"></span>${K(`\\dfrac{\\partial f}{\\partial x} = ${dfx}${n(p.fx)}`)}</div>
    <div class="m"><span class="sw" style="background:#2e9d5b"></span>${K(`\\dfrac{\\partial f}{\\partial y} = ${dfy}${n(p.fy)}`)}</div>
    <div class="m"><span class="sw" style="background:#8e44ad"></span>${K(`\\nabla f = \\langle ${n(p.fx)},\\ ${n(p.fy)} \\rangle,\\ |\\nabla f| = ${n(p.g)}`)}</div>
    <div class="m wrap"><span class="sw" style="background:#7080a0"></span>${K(`z = ${n(p.z)} ${sgn(p.fx)}(x ${sgn(-p.x)})`)} ${K(`${sgn(p.fy)}(y ${sgn(-p.y)})`)}</div>
    ${show.normal ? `<div class="m"><span class="sw" style="background:#555c66"></span>${K(`\\mathbf n = \\langle ${n(nv[0] / nl)},\\ ${n(nv[1] / nl)},\\ ${n(1 / nl)} \\rangle`)}</div>` : ''}
    ${show.dir ? `<div class="m"><span class="sw" style="background:#0f9aa8"></span>${K(`D_{\\mathbf u}f = \\nabla f\\cdot\\mathbf u = ${n(p.du)}`)}
      <div class="dir"><input type="range" min="0" max="360" step="1" value="${deg(p.theta)}" data-k="theta" aria-label="Direction angle"><span>${deg(p.theta)}°</span></div></div>` : ''}
    <details class="second"><summary>Second derivatives</summary>${K(`f_{xx} = ${n(p.fxx)},\\ f_{xy} = ${n(p.fxy)},\\ f_{yy} = ${n(p.fyy)}`)}</details>
    ${kind}
    <div class="toggles">${[['plane', 'Tangent plane'], ['traces', 'Slices ∂x ∂y'], ['grad', 'Gradient'], ['dir', 'Direction'], ['normal', 'Normal']]
    .map(([k, t]) => `<button class="chip ${show[k] ? 'on' : ''}" data-show="${k}">${t}</button>`).join('')}</div>`;
}

export function lineCard(el, info, data) {
  const min = el.classList.contains('min');
  const inputs = `<label>x <input type="number" step="0.1" data-k="x" value="${+data.a.toFixed(4)}"></label>`;
  if (![data.y, data.m].every(ok)) { el.innerHTML = `${head('Tangent line', inputs, min)}<p class="muted">No finite tangent slope here. Change x to move the point.</p>`; return; }
  el.innerHTML = `${head('Tangent line', inputs, min)}
    <div class="m">${K(`f(${n(data.a)}) = ${n(data.y)}`)}</div>
    <div class="m"><span class="sw" style="background:#7080a0"></span>${K(`f'(x) = ${info.d1Tex ? `${info.d1Tex},\\quad f'(${n(data.a)}) = ` : ''}${n(data.m)}`)}</div>
    <div class="m">${K(`y = ${n(data.y)} ${sgn(data.m)}(x ${sgn(-data.a)})`)}</div>`;
}
