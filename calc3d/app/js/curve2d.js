// 2D curves y = f(x) and implicit curves F(x, y) = 0 drawn on the floor
// (z = 0), with the 2D tools from the original: tangent line, area and
// Riemann rectangles.
import * as THREE from '../vendor/three.bundle.min.js';
import { slope } from './calculus.js';
import * as G from './geometry.js';

const ok = Number.isFinite;

// One mesh of thin flat quads, one per segment [x1, y1, x2, y2].
export function ribbon(segs, color, width, z = 0) {
  const pos = []; const w = width / 2;
  for (const [x1, y1, x2, y2] of segs) {
    const dx = x2 - x1; const dy = y2 - y1; const len = Math.hypot(dx, dy) || 1;
    const nx = (-dy / len) * w; const ny = (dx / len) * w;
    // extend a little past each end so joints don't show gaps
    const ex = (dx / len) * w * 0.6; const ey = (dy / len) * w * 0.6;
    const a = [x1 - ex + nx, y1 - ey + ny]; const b = [x1 - ex - nx, y1 - ey - ny];
    const c = [x2 + ex - nx, y2 + ey - ny]; const d = [x2 + ex + nx, y2 + ey + ny];
    pos.push(...a, z, ...b, z, ...c, z, ...a, z, ...c, z, ...d, z);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  const mat = new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide });
  return new THREE.Mesh(geo, mat);
}

function polySegs(pts) {
  const segs = [];
  for (let k = 1; k < pts.length; k++) if (pts[k - 1] && pts[k]) segs.push([...pts[k - 1], ...pts[k]]);
  return segs;
}

export function sampleCurve(f, L, n = 600) {
  const pts = []; let prev = null;
  for (let k = 0; k <= n; k++) {
    const x = -L + (2 * L * k) / n; const y = f(x);
    const good = ok(y) && Math.abs(y) < L * 6 && !(prev && Math.abs(y - prev[1]) > L * 2);
    pts.push(good ? [x, y] : null); prev = good ? [x, y] : null;
  }
  return pts;
}

// y = f(x) as a line (used in 2D; in 3D the sheet is drawn instead)
export function curveLine(info, view, color) {
  const f = (x) => info.fn(x, 0, 0);
  return ribbon(polySegs(sampleCurve(f, view.L)), color, view.L * 0.014, 0.002);
}

// F(x, y) = 0 by marching squares, as a line
export function implicitLine(F, view, color) {
  const L = view.L; const n = 220; const h = (2 * L) / n; const segs = [];
  const v = new Float64Array((n + 1) * (n + 1));
  for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) v[j * (n + 1) + i] = F(-L + i * h, -L + j * h, 0);
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const c = [v[j * (n + 1) + i], v[j * (n + 1) + i + 1], v[(j + 1) * (n + 1) + i + 1], v[(j + 1) * (n + 1) + i]];
      if (!c.every(ok)) continue;
      const xy = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => [-L + a * h, -L + b * h]);
      const pts = [];
      for (let e = 0; e < 4; e++) {
        const a = c[e]; const b = c[(e + 1) % 4];
        if ((a < 0) !== (b < 0)) {
          const t = a / (a - b); const p = xy[e]; const q = xy[(e + 1) % 4];
          pts.push([p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]);
        }
      }
      if (pts.length === 2) segs.push([...pts[0], ...pts[1]]);
      else if (pts.length === 4) { segs.push([...pts[0], ...pts[1]], [...pts[2], ...pts[3]]); }
    }
  }
  return ribbon(segs, color, L * 0.014, 0.002);
}

// Area between y = f(x) and the x axis, with Riemann rectangles.
const GX = [0, -0.5384693101056831, 0.5384693101056831, -0.906179845938664, 0.906179845938664];
const GW = [0.5688888888888889, 0.4786286704993665, 0.4786286704993665, 0.2369268850561891, 0.2369268850561891];
export function integrate1(f, a, b, panels = 200) {
  let s = 0; const w = (b - a) / panels;
  for (let p = 0; p < panels; p++) {
    const m = a + w * (p + 0.5);
    for (let k = 0; k < 5; k++) s += GW[k] * f(m + (w / 2) * GX[k]);
  }
  return (s * w) / 2;
}

export function areaLayer(info, opt, view, color, num, S) {
  const f = (x) => info.fn(x, 0, 0);
  const a = num(opt.a, S); const b = num(opt.b, S);
  const n = Math.max(1, Math.min(100, Math.round(opt.n || 8)));
  const g = new THREE.Group();
  if (!ok(a) || !ok(b)) return { group: g, meta: { error: 'Enter numeric bounds.' } };
  if (!(b > a)) return { group: g, meta: { error: 'The range needs a < b' } };
  // shaded area
  const pos = []; const m = 200;
  for (let k = 0; k < m; k++) {
    const x0 = a + ((b - a) * k) / m; const x1 = a + ((b - a) * (k + 1)) / m;
    const y0 = f(x0); const y1 = f(x1);
    if (!ok(y0) || !ok(y1)) return { group: g, meta: { error: 'The function is undefined on this interval.' } };
    pos.push(x0, 0, 0, x1, 0, 0, x1, y1, 0, x0, 0, 0, x1, y1, 0, x0, y0, 0);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.22, side: THREE.DoubleSide, depthWrite: false })));
  // rectangles
  const w = (b - a) / n; const rule = opt.rule || 'mid'; let sum = 0; const edges = [];
  for (let i = 0; i < n; i++) {
    const x0 = a + i * w; const xs = x0 + w * (rule === 'left' ? 0 : rule === 'right' ? 1 : 0.5);
    const h = f(xs);
    if (!ok(h)) return { group: g, meta: { error: 'The function is undefined on this interval.' } };
    sum += h * w;
    edges.push(x0, 0, 0.001, x0, h, 0.001, x0, h, 0.001, x0 + w, h, 0.001, x0 + w, h, 0.001, x0 + w, 0, 0.001);
  }
  g.add(G.lines(edges, color, 0.95));
  const value = integrate1(f, a, b);
  if (!ok(value)) return { group: g, meta: { error: 'The function is undefined on this interval.' } };
  return { group: g, meta: { area: { sum, value, n, a, b, rule } } };
}

// Tangent line at x = a on y = f(x).
export function tangentLine(info, probe, view) {
  const g = new THREE.Group();
  const f = (x) => info.fn(x, 0, 0); const a = probe.x; const y = f(a);
  const m = slope(f, a, info.f1p?.(a, 0, 0));
  const data = { a, y, m };
  if (!ok(y) || !ok(m)) return { group: g, data };
  const L = view.L; const s = L * 0.7 / Math.sqrt(1 + m * m);
  g.add(ribbon([[a - s, y - m * s, a + s, y + m * s]], 0x7080a0, L * 0.01, 0.004));
  const dot = G.sphere([a, y, 0.006], 0x111111, L * 0.03); dot.userData.probeHandle = true;
  g.add(dot);
  g.add(view.contentLabel('P', [a, y, 0], 'pt probe-label'));
  return { group: g, data };
}
