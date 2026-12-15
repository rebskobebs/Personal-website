// Numerical calculus: derivatives with a symbolic-first fallback,
// critical points, double integrals and Riemann sums.

const ok = Number.isFinite;

// Reject persistent one-sided slope disagreement even when a symbolic
// formula gives a finite value there (for example sign(0) for abs).
export function slope(at, v, symbolic) {
  const h = 1e-4 * (1 + Math.abs(v));
  const a = at(v - h), b = at(v), c = at(v + h);
  if (![a, b, c].every(ok)) return NaN;
  const gap = Math.abs(c - 2*b + a);
  if (gap > 1e-5 * h && Math.abs(at(v + h/2) - 2*b + at(v - h/2)) > 0.4 * gap) return NaN;
  return ok(symbolic) ? symbolic : (c - a) / (2 * h);
}

// Derivative helpers: use the compiled symbolic derivative when it gives a
// real number, otherwise a central difference.
export function derivs(info) {
  const f = info.fn;
  const h = (v) => 1e-4 * (1 + Math.abs(v));
  const pick = (sym, num) => (x, y) => {
    const s = sym ? sym(x, y) : NaN;
    return ok(s) ? s : num(x, y);
  };
  const fx = (x, y) => slope(t => f(t, y), x, info.fx?.(x, y));
  const fy = (x, y) => slope(t => f(x, t), y, info.fy?.(x, y));
  const fxx = pick(info.fxx, (x, y) => (fx(x + h(x), y) - fx(x - h(x), y)) / (2 * h(x)));
  const fxy = pick(info.fxy, (x, y) => (fx(x, y + h(y)) - fx(x, y - h(y))) / (2 * h(y)));
  const fyy = pick(info.fyy, (x, y) => (fy(x, y + h(y)) - fy(x, y - h(y))) / (2 * h(y)));
  return { f: (x, y) => f(x, y), fx, fy, fxx, fxy, fyy };
}

export function classify(d, x, y) {
  const a = d.fxx(x, y); const b = d.fxy(x, y); const c = d.fyy(x, y);
  const D = a * c - b * b;
  const tol = 1e-7 * (1 + Math.abs(a * c) + b * b);
  if (D > tol) return a < 0 ? 'max' : 'min';
  if (D < -tol) return 'saddle';
  return 'unclear';
}

// Newton's method on grad f = 0 from a grid of starting points.
export function criticalPoints(d, L, zmin = -Infinity, zmax = Infinity) {
  const found = [];
  const seeds = 16;
  for (let i = 0; i < seeds; i++) {
    for (let j = 0; j < seeds; j++) {
      let x = -L + (2 * L * (i + 0.5)) / seeds;
      let y = -L + (2 * L * (j + 0.5)) / seeds;
      let converged = false;
      for (let k = 0; k < 50; k++) {
        const gx = d.fx(x, y); const gy = d.fy(x, y);
        if (!ok(gx) || !ok(gy)) break;
        if (Math.hypot(gx, gy) < 1e-10) { converged = true; break; }
        const a = d.fxx(x, y); const b = d.fxy(x, y); const c = d.fyy(x, y);
        const det = a * c - b * b;
        if (!ok(det) || Math.abs(det) < 1e-14) break;
        let dx = (c * gx - b * gy) / det; let dy = (a * gy - b * gx) / det;
        const step = Math.hypot(dx, dy); const cap = L * 0.5;
        if (step > cap) { dx *= cap / step; dy *= cap / step; }
        x -= dx; y -= dy;
        if (Math.abs(x) > L * 1.5 || Math.abs(y) > L * 1.5) break;
      }
      if (!converged) {
        const g = Math.hypot(d.fx(x, y), d.fy(x, y));
        if (!(g < 1e-7)) continue;
      }
      if (Math.abs(x) > L || Math.abs(y) > L) continue;
      const z = d.f(x, y);
      if (!ok(z) || z < zmin || z > zmax) continue;
      if (found.some((p) => Math.hypot(p.x - x, p.y - y) < L * 1e-4)) continue;
      found.push({ x, y, z, type: classify(d, x, y) });
      if (found.length >= 60) return found;
    }
  }
  return found.sort((p, q) => p.x - q.x || p.y - q.y);
}

// 5-point Gauss-Legendre on [-1, 1]
const GX = [0, -0.5384693101056831, 0.5384693101056831, -0.906179845938664, 0.906179845938664];
const GW = [0.5688888888888889, 0.4786286704993665, 0.4786286704993665, 0.2369268850561891, 0.2369268850561891];

function gauss(fn, a, b, panels) {
  let sum = 0; const w = (b - a) / panels;
  for (let p = 0; p < panels; p++) {
    const mid = a + w * (p + 0.5);
    for (let k = 0; k < 5; k++) sum += GW[k] * fn(mid + (w / 2) * GX[k]);
  }
  return (sum * w) / 2;
}

// Integral of f over a <= x <= b, c(x) <= y <= d(x).
export function doubleIntegral(f, a, b, c, d, panels = 24) {
  const once = (n) => gauss((x) => {
    const lo = c(x); const hi = d(x);
    if (!ok(lo) || !ok(hi)) return NaN;
    return gauss((y) => f(x, y), lo, hi, n);
  }, a, b, n);
  const fine = once(panels); const coarse = once(panels / 2);
  return { value: fine, error: Math.abs(fine - coarse) };
}

// Riemann boxes: n strips in x, each cut into n pieces in y between the
// curves at the strip's middle. rule: 'mid' | 'low' | 'high'
export function riemann(f, a, b, c, d, n, rule = 'mid') {
  const boxes = []; let sum = 0;
  const dx = (b - a) / n;
  const at = (lo, w, i) => lo + w * (i + (rule === 'low' ? 0 : rule === 'high' ? 1 : 0.5));
  for (let i = 0; i < n; i++) {
    const x0 = a + i * dx; const xm = x0 + dx / 2;
    const lo = c(xm); const hi = d(xm);
    if (!ok(lo) || !ok(hi)) continue;
    const dy = (hi - lo) / n;
    for (let j = 0; j < n; j++) {
      const y0 = lo + j * dy;
      const h = f(at(a, dx, i), at(lo, dy, j));
      if (!ok(h)) continue;
      boxes.push({ x0, x1: x0 + dx, y0, y1: y0 + dy, h });
      sum += h * dx * dy;
    }
  }
  return { boxes, sum };
}

// Tidy numbers for display
export function fmt(v, digits = 4) {
  if (!ok(v)) return v > 0 ? '∞' : v < 0 ? '−∞' : 'undefined';
  if (Math.abs(v) < 1e-12) return '0';
  const a = Math.abs(v);
  if (a >= 1e6 || a < 1e-4) return v.toExponential(digits - 1).replace('e+', 'e').replace('e', '×10^').replace(/-/g, '−');
  return String(parseFloat(v.toPrecision(digits))).replace(/-/g, '−');
}

export function niceStep(span, target = 10) {
  const raw = span / target; const p = 10 ** Math.floor(Math.log10(raw));
  const m = raw / p;
  return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p;
}
