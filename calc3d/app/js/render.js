// Turning one parsed row (plus its options) into objects in the 3D view.
import * as THREE from '../vendor/three.bundle.min.js';
import * as G from './geometry.js';
import { slope, derivs, criticalPoints, doubleIntegral, riemann, niceStep, fmt } from './calculus.js';
import { curveLine, implicitLine, areaLayer } from './curve2d.js';

import { boundFunction } from './parse.js';

const ok = Number.isFinite;
const num = (text, S) => boundFunction(text, S)();

export function levelColor(t) {
  return new THREE.Color().setHSL(0.66 * (1 - t), 0.75, 0.5);
}

export function buildRow(info, row, view, S) {
  const L = view.L; const zMax = view.zMax;
  const group = new THREE.Group(); const meta = {};
  group.userData.rowId = row.id;
  const color = row.color;

  if (info.curve2d && view.flat) {
    group.add(curveLine(info, view, color));
  } else if (info.kind === 'implicit' && info.flat && view.flat) {
    group.add(implicitLine(info.fn, view, color));
  } else if (info.kind === 'surface' || (info.kind === 'fdef' && info.fn)) {
    const axis = info.axis || 'z'; const f = info.fn;
    const N = row.opts.res || 140;
    let grid;
    if (axis === 'z') {
      grid = G.sampleGrid(N, N, (i, j) => {
        const x = -L + (2 * L * i) / N; const y = -L + (2 * L * j) / N;
        return [x, y, f(x, y)];
      });
    } else {
      grid = G.sampleGrid(N, N, (i, j) => {
        const a = -L + (2 * L * i) / N; const b = -zMax + (2 * zMax * j) / N;
        // f reads its inputs by name: x = f(y, z) or y = f(x, z)
        return axis === 'x' ? [f(0, a, b), a, b] : [a, f(a, 0, b), b];
      });
    }
    const surf = G.gridMesh(grid, color, {
      zSpan: zMax, jump: axis === 'z' ? zMax * 3 : Infinity, wire: true, opacity: row.opts.opacity ?? 1,
    });
    surf.userData.mesh.userData = { rowId: row.id, pickable: axis === 'z' || !!info.curve2d };
    group.add(surf);
    if (axis === 'z') {
      meta.grid = grid;
      const d = derivs(info);
      if (row.opts.contours) group.add(contourLayer(grid, zMax));
      if (row.opts.gradField) group.add(gradientField(d, L, zMax, color));
      if (row.opts.crit) {
        meta.crit = criticalPoints(d, L, -zMax, zMax);
        group.add(critLayer(meta.crit, view));
      }
      if (row.opts.integral) {
        meta.integral = integralLayer(group, f, row.opts.integral, S, view, color);
      }
    }
  } else if (info.kind === 'implicit') {
    const F = info.fn;
    group.add(G.implicitMesh((x, y, z) => F(x, y, z), [-L, L, -L, L, -zMax, zMax], row.opts.res ? Math.round(row.opts.res / 3) : 46, color, zMax));
  } else if (info.kind === 'psurface') {
    const [fx, fy, fz] = info.fns; const o = row.opts;
    const u0 = num(o.umin ?? '0', S); const u1 = num(o.umax ?? '2pi', S);
    const v0 = num(o.vmin ?? '0', S); const v1 = num(o.vmax ?? '2pi', S);
    if (![u0,u1,v0,v1].every(ok) || u0 >= u1 || v0 >= v1)
      return { group, meta: { error: 'Enter increasing numeric ranges for u and v.' } };
    const N = 110;
    const grid = G.sampleGrid(N, N, (i, j) => {
      const u = u0 + ((u1 - u0) * i) / N; const v = v0 + ((v1 - v0) * j) / N;
      return [fx(0, 0, 0, 0, u, v), fy(0, 0, 0, 0, u, v), fz(0, 0, 0, 0, u, v)];
    });
    group.add(G.gridMesh(grid, color, { zSpan: zMax, wire: true, opacity: row.opts.opacity ?? 1 }));
  } else if (info.kind === 'pcurve') {
    const o = row.opts;
    const t0 = num(o.tmin ?? '0', S); const t1 = num(o.tmax ?? '2pi', S);
    if (!ok(t0) || !ok(t1) || t0 >= t1)
      return { group, meta: { error: 'Enter an increasing numeric range for t.' } };
    const at = (t) => info.fns.map((g) => g(0, 0, 0, t));
    const pts = [];
    const n = 700; let prev = null;
    for (let k = 0; k <= n; k++) {
      const p = at(t0 + ((t1 - t0) * k) / n);
      const good = p.every(ok) && p.every((c, a) => Math.abs(c) < (a === 2 ? zMax : L) * 4);
      const jump = prev && Math.hypot(p[0] - prev[0], p[1] - prev[1], p[2] - prev[2]) > L;
      pts.push(good && !jump ? p : null); prev = good ? p : null;
    }
    group.add(G.tube(pts, color, L * 0.011));
    if (o.tpoint !== undefined && o.tpoint !== null) curvePoint(group, info, at, num(o.tpoint, S), view, color, meta);
  } else if (info.kind === 'point') {
    const p = info.fns.map((g) => g());
    if (p.every(ok)) {
      group.add(G.sphere(p, color, L * 0.025));
      group.add(view.contentLabel(`(${p.map((c) => fmt(c, 3)).join(', ')})`, p));
    }
  }
  if (info.curve2d && row.opts.area) {
    const r = areaLayer(info, row.opts.area, view, color, num, S);
    group.add(r.group); Object.assign(meta, r.meta);
  }
  return { group, meta };
}

function contourLayer(grid, zMax) {
  const step = niceStep(2 * zMax, 14);
  const levels = [];
  for (let v = Math.ceil(-zMax / step) * step; v <= zMax; v += step) levels.push(v);
  return G.contours(grid, levels, -zMax * 0.999, (lv) => levelColor((lv + zMax) / (2 * zMax)));
}

function gradientField(d, L, zMax, color) {
  const n = 15; const cell = (2 * L) / n; const list = []; let gmax = 0;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const x = -L + cell * (i + 0.5); const y = -L + cell * (j + 0.5);
    const g = [d.fx(x, y), d.fy(x, y)];
    if (!g.every(ok)) continue;
    const m = Math.hypot(...g); gmax = Math.max(gmax, m);
    list.push({ x, y, g, m });
  }
  const arrows = list.filter((a) => a.m > 1e-9).map(({ x, y, g, m }) => {
    const len = cell * 0.85 * Math.sqrt(m / gmax);
    return { o: [x - (g[0] / m) * len * 0.5, y - (g[1] / m) * len * 0.5, -zMax * 0.995], d: [(g[0] / m) * len, (g[1] / m) * len, 0] };
  });
  return G.arrowField(arrows, new THREE.Color(color).multiplyScalar(0.75), L * 0.006);
}

const CRIT_COLOR = { max: 0xd1453b, min: 0x2f6fd6, saddle: 0xe08a1e, unclear: 0x888888 };
function critLayer(points, view) {
  const g = new THREE.Group();
  for (const p of points) {
    g.add(G.sphere([p.x, p.y, p.z], CRIT_COLOR[p.type], view.L * 0.026));
    g.add(view.contentLabel(p.type, [p.x, p.y, p.z], `pt crit-${p.type}`));
  }
  return g;
}

function integralLayer(group, f, opt, S, view, color) {
  const a = num(opt.a, S); const b = num(opt.b, S);
  const c = boundFunction(opt.c, S, true); const d = boundFunction(opt.d, S, true);
  const n = Math.max(1, Math.min(60, Math.round(opt.n || 8)));
  if (!ok(a) || !ok(b)) return { error: 'Enter numeric bounds for x.' };
  for (let i = 0; i <= 80; i++) {
    const x = a + (b - a) * i / 80;
    const lo = c(x), hi = d(x);
    if (!ok(lo) || !ok(hi)) return { error: 'Use numbers, sliders or functions of x for the y bounds.' };
    if (hi < lo) return { error: 'The upper y bound must be at least the lower bound.' };
  }
  if (!(b > a)) return { error: 'The x range needs a < b' };
  const r = riemann(f, a, b, c, d, n, opt.rule || 'mid');
  const exact = doubleIntegral(f, a, b, c, d);
  if (!ok(exact.value) || r.boxes.length !== n*n) return { error: 'The function is undefined in this region.' };
  if (r.boxes.length) group.add(G.boxes(r.boxes, 0xe89a2c, 0xd1453b)); // orange stands out from the surface
  // region outline on the xy-plane (z = 0), where the boxes stand
  const fl = 0.002; const pts = []; const m = 80;
  for (let k = 0; k <= m; k++) { const x = a + ((b - a) * k) / m; pts.push([x, c(x), fl]); }
  for (let k = m; k >= 0; k--) { const x = a + ((b - a) * k) / m; pts.push([x, d(x), fl]); }
  pts.push(pts[0]);
  group.add(G.polyline(pts.map((p) => (p.every(ok) ? p : null)), 0x111111, 0.8));
  return { sum: r.sum, value: exact.value, error: exact.error, n, a, b };
}

function curvePoint(group, info, at, t, view, color, meta) {
  if (!ok(t)) { meta.error = 'Enter a numeric value for t.'; return; }
  const p = at(t);
  if (!p.every(ok)) { meta.error = 'The curve is undefined here.'; return; }
  const L = view.L;
  group.add(G.sphere(p, 0x111111, L * 0.022));
  let v = info.vel ? info.vel.map((g) => g(0, 0, 0, t)) : null;
  v = p.map((_, k) => slope(s => at(s)[k], t, v?.[k]));
  if (!v.every(ok)) { meta.error = 'Velocity is undefined here.'; return; }
  const speed = Math.hypot(...v);
  const scale = speed > L * 0.8 ? (L * 0.8) / speed : 1;
  group.add(G.arrow(p, v.map((c) => c * scale), 0x8e44ad, L * 0.008));
  meta.curve = { t, p, v, speed, scaled: scale !== 1 };
}
