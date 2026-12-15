// Building Three.js objects from sampled math.
import * as THREE from '../vendor/three.bundle.min.js';

const ok = Number.isFinite;
const tmpColor = new THREE.Color();

export function material(color, opts = {}) {
  return new THREE.MeshStandardMaterial({
    color, roughness: 0.42, metalness: 0.0, side: THREE.DoubleSide,
    vertexColors: !!opts.vertexColors, transparent: opts.opacity < 1, opacity: opts.opacity ?? 1,
    polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
    depthWrite: !(opts.opacity < 1),
  });
}

// Sample a grid. sample(i, j) returns [x, y, z] in content units or null.
export function sampleGrid(n, m, sample) {
  const pos = new Float32Array((n + 1) * (m + 1) * 3);
  const valid = new Uint8Array((n + 1) * (m + 1));
  for (let j = 0; j <= m; j++) {
    for (let i = 0; i <= n; i++) {
      const k = j * (n + 1) + i; const p = sample(i, j);
      if (p && ok(p[0]) && ok(p[1]) && ok(p[2])) {
        pos[3 * k] = p[0]; pos[3 * k + 1] = p[1]; pos[3 * k + 2] = p[2]; valid[k] = 1;
      }
    }
  }
  return { n, m, pos, valid };
}

// A shaded surface from a sampled grid, coloured by height.
// jump: skip cells whose z spread is larger than this (breaks at asymptotes).
export function gridMesh(grid, color, { zSpan, jump = Infinity, opacity = 1, wire = false }) {
  const { n, m, pos, valid } = grid;
  const index = [];
  const at = (i, j) => j * (n + 1) + i;
  for (let j = 0; j < m; j++) {
    for (let i = 0; i < n; i++) {
      const a = at(i, j); const b = at(i + 1, j); const c = at(i + 1, j + 1); const d = at(i, j + 1);
      if (jump < Infinity) {
        const zs = [a, b, c, d].filter((k) => valid[k]).map((k) => pos[3 * k + 2]);
        if (zs.length && Math.max(...zs) - Math.min(...zs) > jump) continue;
      }
      if (valid[a] && valid[b] && valid[c]) index.push(a, b, c);
      if (valid[a] && valid[c] && valid[d]) index.push(a, c, d);
      else if (!valid[c] && valid[a] && valid[b] && valid[d]) index.push(a, b, d);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setIndex(index);
  geo.computeVertexNormals();
  // height colours: darker low, lighter high
  const base = new THREE.Color(color); const hsl = {}; base.getHSL(hsl);
  const cols = new Float32Array(pos.length);
  for (let k = 0; k < valid.length; k++) {
    const t = Math.min(1, Math.max(0, (pos[3 * k + 2] / zSpan + 1) / 2));
    tmpColor.copy(base); void t; void hsl; // one colour; the light does the shading
    cols[3 * k] = tmpColor.r; cols[3 * k + 1] = tmpColor.g; cols[3 * k + 2] = tmpColor.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  const group = new THREE.Group();
  const mesh = new THREE.Mesh(geo, material(0xffffff, { vertexColors: true, opacity }));
  mesh.material.depthWrite = true; // see what's behind, not the surface's own far side
  group.add(mesh);
  if (wire) group.add(gridLines(grid, jump));
  group.userData.mesh = mesh;
  return group;
}

function gridLines(grid, jump) {
  const { n, m, pos, valid } = grid;
  const every = Math.max(1, Math.round(n / 20));
  const v = [];
  const seg = (a, b) => {
    if (!valid[a] || !valid[b] || Math.abs(pos[3 * a + 2] - pos[3 * b + 2]) > jump) return;
    v.push(pos[3 * a], pos[3 * a + 1], pos[3 * a + 2], pos[3 * b], pos[3 * b + 1], pos[3 * b + 2]);
  };
  for (let j = 0; j <= m; j++) {
    for (let i = 0; i <= n; i++) {
      const k = j * (n + 1) + i;
      if (j % every === 0 && i < n) seg(k, k + 1);
      if (i % every === 0 && j < m) seg(k, k + n + 1);
    }
  }
  return lines(v, 0x000000, 0.18);
}

export function lines(verts, color, opacity = 1, colors = null) {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  if (colors) geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  const mat = new THREE.LineBasicMaterial({
    color: colors ? 0xffffff : color, vertexColors: !!colors, transparent: opacity < 1, opacity,
  });
  return new THREE.LineSegments(geo, mat);
}

export function polyline(points, color, opacity = 1) {
  const v = [];
  for (let k = 1; k < points.length; k++) {
    const a = points[k - 1]; const b = points[k];
    if (a && b) v.push(a[0], a[1], a[2], b[0], b[1], b[2]);
  }
  return lines(v, color, opacity);
}

// Level curves of the z values in a grid (marching squares).
export function contours(grid, levels, floorZ, colorFor) {
  const { n, m, pos, valid } = grid;
  const surf = []; const surfC = []; const floor = []; const floorC = [];
  const at = (i, j) => j * (n + 1) + i;
  for (const level of levels) {
    const c = colorFor(level);
    for (let j = 0; j < m; j++) {
      for (let i = 0; i < n; i++) {
        const ks = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)];
        if (!ks.every((k) => valid[k])) continue;
        const vals = ks.map((k) => pos[3 * k + 2] - level);
        const pts = [];
        for (let e = 0; e < 4; e++) {
          const a = vals[e]; const b = vals[(e + 1) % 4];
          if ((a < 0) !== (b < 0)) {
            const t = a / (a - b); const ka = ks[e]; const kb = ks[(e + 1) % 4];
            pts.push([
              pos[3 * ka] + t * (pos[3 * kb] - pos[3 * ka]),
              pos[3 * ka + 1] + t * (pos[3 * kb + 1] - pos[3 * ka + 1]),
            ]);
          }
        }
        let pairs = [];
        if (pts.length === 2) pairs = [[pts[0], pts[1]]];
        else if (pts.length === 4) {
          const centre = vals.reduce((s, q) => s + q, 0) / 4;
          pairs = (centre < 0) === (vals[0] < 0) ? [[pts[0], pts[3]], [pts[1], pts[2]]] : [[pts[0], pts[1]], [pts[2], pts[3]]];
        }
        for (const [p, q] of pairs) {
          surf.push(p[0], p[1], level, q[0], q[1], level);
          floor.push(p[0], p[1], floorZ, q[0], q[1], floorZ);
          for (let r = 0; r < 2; r++) { surfC.push(c.r, c.g, c.b); floorC.push(c.r, c.g, c.b); }
        }
      }
    }
  }
  const g = new THREE.Group();
  if (surf.length) { g.add(lines(surf, 0, 0.95, surfC)); g.add(lines(floor, 0, 0.9, floorC)); }
  return g;
}

// Implicit surface F(x, y, z) = 0 by marching tetrahedra.
const TETS = [[0, 1, 3, 7], [0, 3, 2, 7], [0, 2, 6, 7], [0, 6, 4, 7], [0, 4, 5, 7], [0, 5, 1, 7]];
export function implicitMesh(F, box, n, color, zSpan) {
  const [x0, x1, y0, y1, z0, z1] = box;
  const dx = (x1 - x0) / n; const dy = (y1 - y0) / n; const dz = (z1 - z0) / n;
  const N = n + 1; const vals = new Float32Array(N * N * N);
  for (let k = 0; k < N; k++) for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    vals[(k * N + j) * N + i] = F(x0 + i * dx, y0 + j * dy, z0 + k * dz);
  }
  const out = [];
  const corner = new Array(8); const cv = new Array(8);
  for (let k = 0; k < n; k++) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    let anyBad = false; let pos = 0; let neg = 0;
    for (let c = 0; c < 8; c++) {
      const ci = i + (c & 1); const cj = j + ((c >> 1) & 1); const ck = k + ((c >> 2) & 1);
      const v = vals[(ck * N + cj) * N + ci];
      if (!ok(v)) { anyBad = true; break; }
      cv[c] = v; corner[c] = [x0 + ci * dx, y0 + cj * dy, z0 + ck * dz];
      if (v < 0) neg++; else pos++;
    }
    if (anyBad || neg === 0 || pos === 0) continue;
    for (const t of TETS) tetra(t, corner, cv, out);
  }
  const positions = new Float32Array(out);
  const normals = new Float32Array(out.length);
  const colors = new Float32Array(out.length);
  const base = new THREE.Color(color); const hsl = {}; base.getHSL(hsl);
  const h = Math.max(dx, dy, dz) * 0.5;
  for (let p = 0; p < out.length; p += 9) {
    const g = [0, 1, 2].map((q) => grad(F, out[p + 3 * q], out[p + 3 * q + 1], out[p + 3 * q + 2], h));
    // orient each triangle so its face normal agrees with the gradient
    const e1 = [out[p + 3] - out[p], out[p + 4] - out[p + 1], out[p + 5] - out[p + 2]];
    const e2 = [out[p + 6] - out[p], out[p + 7] - out[p + 1], out[p + 8] - out[p + 2]];
    const fn = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
    const gs = [g[0][0] + g[1][0] + g[2][0], g[0][1] + g[1][1] + g[2][1], g[0][2] + g[1][2] + g[2][2]];
    if (fn[0] * gs[0] + fn[1] * gs[1] + fn[2] * gs[2] < 0) {
      for (let q = 0; q < 3; q++) { const a = positions[p + 3 + q]; positions[p + 3 + q] = positions[p + 6 + q]; positions[p + 6 + q] = a; }
      const a = g[1]; g[1] = g[2]; g[2] = a;
    }
    for (let q = 0; q < 3; q++) {
      const len = Math.hypot(...g[q]) || 1;
      normals[p + 3 * q] = g[q][0] / len; normals[p + 3 * q + 1] = g[q][1] / len; normals[p + 3 * q + 2] = g[q][2] / len;
      const t = Math.min(1, Math.max(0, (positions[p + 3 * q + 2] / zSpan + 1) / 2));
      tmpColor.copy(base); void t;
      colors[p + 3 * q] = tmpColor.r; colors[p + 3 * q + 1] = tmpColor.g; colors[p + 3 * q + 2] = tmpColor.b;
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const mesh = new THREE.Mesh(geo, material(0xffffff, { vertexColors: true, opacity: 0.82 }));
  mesh.material.depthWrite = true;
  const group = new THREE.Group(); group.add(mesh); group.userData.mesh = mesh;
  return group;
}

function grad(F, x, y, z, h) {
  return [
    F(x + h, y, z) - F(x - h, y, z), F(x, y + h, z) - F(x, y - h, z), F(x, y, z + h) - F(x, y, z - h),
  ];
}

function tetra(t, corner, cv, out) {
  const inside = t.filter((c) => cv[c] < 0); const outside = t.filter((c) => cv[c] >= 0);
  const cut = (a, b) => {
    const s = cv[a] / (cv[a] - cv[b]); const p = corner[a]; const q = corner[b];
    return [p[0] + s * (q[0] - p[0]), p[1] + s * (q[1] - p[1]), p[2] + s * (q[2] - p[2])];
  };
  if (inside.length === 1 || inside.length === 3) {
    const [lone, others] = inside.length === 1 ? [inside[0], outside] : [outside[0], inside];
    out.push(...cut(lone, others[0]), ...cut(lone, others[1]), ...cut(lone, others[2]));
  } else if (inside.length === 2) {
    const [a, b] = inside; const [c, d] = outside;
    const p1 = cut(a, c); const p2 = cut(a, d); const p3 = cut(b, d); const p4 = cut(b, c);
    out.push(...p1, ...p2, ...p3, ...p1, ...p3, ...p4);
  }
}

// A tube along sampled points; breaks the tube where points are missing.
export function tube(points, color, radius) {
  const group = new THREE.Group(); let run = [];
  const flush = () => {
    if (run.length > 1) {
      const curve = new THREE.CatmullRomCurve3(run.map((p) => new THREE.Vector3(...p)));
      const geo = new THREE.TubeGeometry(curve, Math.min(800, run.length * 2), radius, 8, false);
      group.add(new THREE.Mesh(geo, material(color)));
    }
    run = [];
  };
  for (const p of points) { if (p) run.push(p); else flush(); }
  flush();
  return group;
}

export function sphere(p, color, radius) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(radius, 24, 16), material(color));
  m.position.set(...p);
  return m;
}

// Solid arrow from origin o along vector d (content units).
const UP = new THREE.Vector3(0, 1, 0);
export function arrow(o, d, color, radius) {
  const len = Math.hypot(...d);
  const g = new THREE.Group();
  if (!(len > 1e-9)) return g;
  const head = Math.min(len * 0.35, radius * 6);
  const mat = material(color);
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, len - head, 10), mat);
  shaft.position.y = (len - head) / 2;
  const cone = new THREE.Mesh(new THREE.ConeGeometry(radius * 2.6, head, 16), mat);
  cone.position.y = len - head / 2;
  g.add(shaft, cone);
  g.quaternion.setFromUnitVectors(UP, new THREE.Vector3(...d).normalize());
  g.position.set(...o);
  return g;
}

// Many arrows at once (gradient fields), drawn with instancing.
export function arrowField(list, color, radius) {
  const shaftGeo = new THREE.CylinderGeometry(1, 1, 1, 6); shaftGeo.translate(0, 0.5, 0);
  const headGeo = new THREE.ConeGeometry(1, 1, 10); headGeo.translate(0, 0.5, 0);
  const mat = material(color);
  const shafts = new THREE.InstancedMesh(shaftGeo, mat, list.length);
  const heads = new THREE.InstancedMesh(headGeo, mat, list.length);
  const m = new THREE.Matrix4(); const q = new THREE.Quaternion(); const v = new THREE.Vector3();
  list.forEach(({ o, d }, k) => {
    const len = Math.hypot(...d) || 1e-9; const head = Math.min(len * 0.4, radius * 5);
    q.setFromUnitVectors(UP, v.set(...d).normalize());
    m.compose(new THREE.Vector3(...o), q, new THREE.Vector3(radius, len - head, radius));
    shafts.setMatrixAt(k, m);
    const tip = new THREE.Vector3(...d).normalize().multiplyScalar(len - head).add(new THREE.Vector3(...o));
    m.compose(tip, q, new THREE.Vector3(radius * 2.4, head, radius * 2.4));
    heads.setMatrixAt(k, m);
  });
  const g = new THREE.Group(); g.add(shafts, heads);
  return g;
}

// Riemann boxes between z = 0 and the sampled height.
export function boxes(list, color, negColor) {
  const geo = new THREE.BoxGeometry(1, 1, 1);
  // solid boxes: drawn before the see-through surface, so they show through it
  const mesh = new THREE.InstancedMesh(geo, material(0xffffff), Math.max(1, list.length));
  const m = new THREE.Matrix4(); const q = new THREE.Quaternion();
  const pos = new THREE.Color(color); const neg = new THREE.Color(negColor);
  list.forEach((b, k) => {
    const w = (b.x1 - b.x0) * 0.94; const d = (b.y1 - b.y0) * 0.94; const h = Math.abs(b.h) || 1e-6;
    m.compose(new THREE.Vector3((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, b.h / 2), q, new THREE.Vector3(w, d, h));
    mesh.setMatrixAt(k, m);
    mesh.setColorAt(k, b.h >= 0 ? pos : neg);
  });
  mesh.count = list.length;
  return mesh;
}

export function plane(corners, color, opacity) {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(corners.flat(), 3));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  geo.computeVertexNormals();
  const g = new THREE.Group();
  g.add(new THREE.Mesh(geo, material(color, { opacity })));
  g.add(polyline([...corners, corners[0]], color, 0.9));
  return g;
}

export function disposeTree(obj) {
  obj.traverse((o) => {
    if (o.geometry) o.geometry.dispose();
    if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose());
  });
}
