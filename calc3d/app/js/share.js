// Saving the whole graph in the link, so it can be shared or bookmarked.

function encode(obj) {
  const bytes = new TextEncoder().encode(JSON.stringify(obj));
  let bin = ''; bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function decode(text) {
  const bin = atob(text.replace(/-/g, '+').replace(/_/g, '/'));
  return JSON.parse(new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0))));
}

// Put the state in the address bar; returns the full link.
export function share(obj, quiet = false) {
  const url = `${location.origin}${location.pathname}${location.search}#g=${encode(obj)}`;
  if (quiet) history.replaceState(null, '', url); else history.pushState(null, '', url);
  return url;
}

// Only known option names, with the right types, survive a shared link.
const STR = ['tmin', 'tmax', 'tpoint', 'umin', 'umax', 'vmin', 'vmax'];
const NUM = ['min', 'max', 'opacity'];
const BOOL = ['contours', 'gradField', 'crit', 'playing'];
const str = (v) => (typeof v === 'string' || typeof v === 'number') && String(v).length <= 60;
function cleanOpts(o) {
  const out = {};
  if (!o || typeof o !== 'object') return out;
  STR.forEach((k) => { if (str(o[k])) out[k] = String(o[k]); });
  NUM.forEach((k) => { if (Number.isFinite(o[k]) && Math.abs(o[k]) < 1e6) out[k] = o[k]; });
  BOOL.forEach((k) => { if (typeof o[k] === 'boolean') out[k] = o[k]; });
  if (out.opacity !== undefined) out.opacity = Math.min(1, Math.max(0.1, out.opacity));
  const I = o.integral;
  if (I && typeof I === 'object' && ['a', 'b', 'c', 'd'].every((k) => str(I[k]))) {
    out.integral = {
      a: String(I.a), b: String(I.b), c: String(I.c), d: String(I.d),
      n: Math.min(40, Math.max(1, Math.round(+I.n) || 6)),
      rule: ['mid', 'low', 'high'].includes(I.rule) ? I.rule : 'mid',
    };
  }
  const A = o.area;
  if (A && typeof A === 'object' && str(A.a) && str(A.b)) {
    out.area = { a: String(A.a), b: String(A.b), n: Math.min(100, Math.max(1, Math.round(+A.n) || 8)), rule: ['mid', 'left', 'right'].includes(A.rule) ? A.rule : 'mid' };
  }
  return out;
}

export function loadShared() {
  const m = location.hash.match(/#g=([A-Za-z0-9_-]+)/);
  if (!m) return null;
  try {
    const d = decode(m[1]);
    if (!Array.isArray(d.r)) return null;
    // validate shape: texts are strings, options are plain objects
    d.r = d.r.filter((r) => Array.isArray(r) && typeof r[0] === 'string' && r[0].length < 500)
      .slice(0, 40)
      .map(([t, o, c, h]) => [t, cleanOpts(o), /^#[0-9a-f]{6}$/i.test(c) ? c : undefined, h]);
    if (d.L !== undefined && !(d.L >= 0.5 && d.L <= 200)) d.L = 5;
    if (d.z !== undefined && !(d.z >= 0.02 && d.z <= 20)) d.z = 1;
    d.m = d.m === '2D' ? '2D' : '3D';
    const p = d.p;
    if (p && !(Number.isInteger(p.i) && [p.x, p.y, p.t].every(Number.isFinite))) d.p = null;
    else if (p) p.s = Object.fromEntries(['plane', 'traces', 'grad', 'dir', 'normal'].map((k) => [k, !!(p.s && p.s[k])]));
    return d;
  } catch {
    return null;
  }
}

export async function copy(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch { return false; }
}
