// The probe: a point on a surface z = f(x, y) that shows its partial
// derivatives, gradient, tangent plane and directional derivative.
import * as THREE from '../vendor/three.bundle.min.js';
import * as G from './geometry.js';
import { derivs, classify } from './calculus.js';

const ok = Number.isFinite;
export const PROBE_COLORS = { plane: 0x7080a0, x: 0xd1453b, y: 0x2e9d5b, grad: 0x8e44ad, normal: 0x555c66, dir: 0x0f9aa8 };

export function probeData(info, x, y, theta) {
  const d = derivs(info);
  const z = d.f(x, y); const fx = d.fx(x, y); const fy = d.fy(x, y);
  const g = Math.hypot(fx, fy);
  const u = [Math.cos(theta), Math.sin(theta)];
  const data = {
    x, y, z, fx, fy, g, theta, u, du: fx * u[0] + fy * u[1],
    fxx: d.fxx(x, y), fxy: d.fxy(x, y), fyy: d.fyy(x, y), d,
  };
  data.flat = g < 1e-6 * (1 + Math.abs(z));
  data.type = data.flat ? classify(d, x, y) : null;
  return data;
}

export function buildProbe(info, probe, view) {
  const group = new THREE.Group();
  const p = probeData(info, probe.x, probe.y, probe.theta || 0);
  if (![p.z, p.fx, p.fy].every(ok)) return { group, data: p };
  const L = view.L; const zMax = view.zMax; const r = L * 0.0055;
  const P = [p.x, p.y, p.z]; const show = probe.show;
  const handle = G.sphere(P, 0x111111, L * 0.034);
  handle.userData.probeHandle = true;
  group.add(handle);
  const ring = G.sphere(P, 0xffffff, L * 0.045);
  ring.material.transparent = true; ring.material.opacity = 0.35; ring.userData.probeHandle = true;
  group.add(ring);
  group.add(view.contentLabel('P', P, 'pt probe-label'));

  if (show.plane) {
    const s = L * 0.42;
    const zAt = (dx, dy) => p.z + p.fx * dx + p.fy * dy;
    group.add(G.plane([[p.x - s, p.y - s, zAt(-s, -s)], [p.x + s, p.y - s, zAt(s, -s)], [p.x + s, p.y + s, zAt(s, s)], [p.x - s, p.y + s, zAt(-s, s)]], PROBE_COLORS.plane, 0.42));
  }
  if (show.traces) {
    const f = p.d.f; const n = 240;
    const tx = []; const ty = [];
    for (let k = 0; k <= n; k++) {
      const a = -L + (2 * L * k) / n;
      const zx = f(a, p.y); const zy = f(p.x, a);
      tx.push(ok(zx) && Math.abs(zx) < zMax * 2 ? [a, p.y, zx] : null);
      ty.push(ok(zy) && Math.abs(zy) < zMax * 2 ? [p.x, a, zy] : null);
    }
    group.add(G.tube(tx, PROBE_COLORS.x, r * 1.1));
    group.add(G.tube(ty, PROBE_COLORS.y, r * 1.1));
    const len = L * 0.55;
    const lineAlong = (dir, color) => {
      const m = Math.hypot(...dir); const k = len / m;
      group.add(G.tube([P.map((c, i) => c - dir[i] * k), P.map((c, i) => c + dir[i] * k)], color, r * 0.75));
    };
    lineAlong([1, 0, p.fx], PROBE_COLORS.x);
    lineAlong([0, 1, p.fy], PROBE_COLORS.y);
    // faint slices: y held fixed, x held fixed
    group.add(G.plane([[-L, p.y, -zMax], [L, p.y, -zMax], [L, p.y, zMax], [-L, p.y, zMax]], PROBE_COLORS.x, 0.06));
    group.add(G.plane([[p.x, -L, -zMax], [p.x, L, -zMax], [p.x, L, zMax], [p.x, -L, zMax]], PROBE_COLORS.y, 0.06));
  }
  if (show.grad && p.g > 1e-9) {
    const k = p.g > L * 0.8 ? (L * 0.8) / p.g : 1;
    p.gradScaled = k !== 1;
    group.add(G.arrow(P, [p.fx * k, p.fy * k, 0], PROBE_COLORS.grad, r * 1.3));
    // the path of steepest ascent on the tangent plane
    const m = (L * 0.4) / p.g;
    group.add(G.tube([P, [p.x + p.fx * m, p.y + p.fy * m, p.z + p.g * p.g * m]], PROBE_COLORS.grad, r * 0.6));
  }
  if (show.normal) {
    const n = [-p.fx, -p.fy, 1]; const m = Math.hypot(...n);
    group.add(G.arrow(P, n.map((c) => (c / m) * L * 0.4), PROBE_COLORS.normal, r * 1.1));
  }
  if (show.dir) {
    const len = L * 0.45;
    group.add(G.arrow(P, [p.u[0] * len, p.u[1] * len, 0], PROBE_COLORS.dir, r * 1.2));
    group.add(G.tube([P, [p.x + p.u[0] * len, p.y + p.u[1] * len, p.z + p.du * len]], PROBE_COLORS.dir, r * 0.8));
  }
  return { group, data: p };
}
