// The view: renderer, an orthographic camera (so the box is a true cube,
// like the original), controls, the cube, axes and labels. 2D mode looks
// straight down at the xy-plane.
import * as THREE from '../vendor/three.bundle.min.js';
import { lines } from './geometry.js';
import { niceStep, fmt } from './calculus.js';

const START_TURN = 26; // degrees around z, from the +x axis
const START_TILT = 24; // degrees above the floor

export class View {
  constructor(host) {
    this.host = host;
    this.L = 7; this.zScale = 1; this.mode = '3D';
    this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    host.appendChild(this.renderer.domElement);
    this.labels = new THREE.CSS2DRenderer();
    this.labels.domElement.className = 'labels';
    host.appendChild(this.labels.domElement);

    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -1000, 1000);
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0xb1bed4, 1.15));
    const key = new THREE.DirectionalLight(0xffffff, 2.3);
    key.position.set(-0.85, 0.9, 0.75);
    this.camera.add(key); this.scene.add(this.camera);

    this.content = new THREE.Group(); this.scene.add(this.content);
    this.frame = new THREE.Group(); this.scene.add(this.frame);
    this.clip = [0, 1, 2].flatMap((a) => [1, -1].map((s) => new THREE.Plane(new THREE.Vector3(...[0, 1, 2].map((b) => (b === a ? -s : 0))), 0)));
    this.renderer.clippingPlanes = this.clip;

    this.needs = true;
    this.makeControls();
    // Scrolling changes the axes' range (the units). A trackpad pinch comes
    // as a scroll with Ctrl held; let that (and touch pinches) zoom the picture.
    host.addEventListener('wheel', (e) => {
      if (e.ctrlKey || !this.onRangeWheel) return;
      e.preventDefault(); e.stopPropagation();
      this.onRangeWheel(e.deltaMode === 1 ? e.deltaY * 30 : e.deltaY);
    }, { capture: true, passive: false });
    new ResizeObserver(() => this.resize()).observe(host);
    this.setTheme(document.documentElement.getAttribute('data-theme') === 'dark');
    this.resize();
    this.resetCamera();
    const loop = () => {
      requestAnimationFrame(loop);
      const moved = this.controls.update();
      if (moved || this.needs) { this.needs = false; this.draw(); }
    };
    loop();
  }

  makeControls() {
    if (this.controls) this.controls.dispose();
    const two = this.mode === '2D';
    this.camera.up.set(...(two ? [0, 1, 0] : [0, 0, 1]));
    const c = new THREE.OrbitControls(this.camera, this.renderer.domElement);
    c.enableDamping = true; c.dampingFactor = 0.14;
    c.rotateSpeed = 0.8; c.zoomSpeed = 1.0; c.minZoom = 0.3; c.maxZoom = 12;
    c.enableRotate = !two;
    if (two) c.mouseButtons = { LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN };
    if (two) c.touches = { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_PAN };
    c.addEventListener('change', () => this.request());
    this.controls = c;
  }

  request() { this.needs = true; }

  draw() {
    this.renderer.render(this.scene, this.camera);
    this.labels.render(this.scene, this.camera);
  }

  // Fit the cube (or the square in 2D) to the window.
  fit() {
    const w = this.host.clientWidth || 1; const h = this.host.clientHeight || 1;
    const aspect = w / h; const L = this.L;
    // a little smaller while the P card is open, so the cube clears it
    const need = (this.mode === '2D' ? L * 1.18 : L * 1.6) * (this.shift ? 1 + (1.6 * this.shift) / w : 1);
    const half = aspect >= 1 ? need : need / aspect;
    // leave room at the top for the Reset / 2D / 3D bar; keep the
    // frustum's shape equal to the window's so the cube stays a cube
    const bar = (2 * half * 52) / h;
    this.camera.top = half + bar; this.camera.bottom = -half;
    this.camera.left = -(half + bar / 2) * aspect; this.camera.right = (half + bar / 2) * aspect;
    // slide the graph left while the P card covers the right side
    if (this.shift) this.camera.setViewOffset(w, h, this.shift, 0, w, h); else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
  }

  setShift(px) {
    if (px === (this.shift || 0)) return;
    this.shift = px; this.fit(); this.request();
  }

  resize() {
    const w = this.host.clientWidth; const h = this.host.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h); this.labels.setSize(w, h);
    this.fit(); this.request();
  }

  setTheme(dark) {
    this.dark = dark;
    // same paper colour as the page around it (each design sets --bg)
    const bg = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim();
    this.scene.background = new THREE.Color(bg || (dark ? '#111318' : '#ffffff'));
    this.buildFrame();
  }

  resetCamera() {
    const d = this.L * 10;
    if (this.mode === '2D') this.camera.position.set(0, 0, d);
    else {
      const t = (START_TURN * Math.PI) / 180; const p = (START_TILT * Math.PI) / 180;
      this.camera.position.set(d * Math.cos(p) * Math.cos(t), d * Math.cos(p) * Math.sin(t), d * Math.sin(p));
    }
    this.camera.zoom = 1;
    this.controls.target.set(0, 0, 0);
    this.fit(); this.controls.update(); this.request();
  }

  setMode(mode) {
    if (mode === this.mode) return;
    this.mode = mode;
    this.makeControls(); this.resetCamera(); this.buildFrame();
  }

  setRange(L, zScale = this.zScale) {
    this.L = L; this.zScale = zScale;
    this.camera.position.setLength(L * 10);
    this.fit(); this.buildFrame();
  }

  get zMax() { return this.L / this.zScale; }
  get flat() { return this.mode === '2D'; }

  buildFrame() {
    const L = this.L; const f = this.frame; const two = this.flat;
    f.children.slice().forEach((c) => { f.remove(c); c.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.element) o.element.remove(); }); });
    // in 2D everything is pressed flat onto the floor
    this.content.scale.set(1, 1, two ? 1e-3 : this.zScale);
    this.clip.forEach((p) => { p.constant = L * 1.012; }); // room for the cube edges
    const dark = this.dark;
    // the original's colours: cube rgb(150,155,165), grid rgb(205,209,217) and rgb(234,236,241)
    const grid = dark ? 0x2a2e3a : 0xd6d9df; const minor = dark ? 0x1b1e28 : 0xeceef2;
    const floorZ = two ? -0.01 : 0; // the grid lies in the xy-plane, z = 0
    // the cube (or square in 2D): thin light edges, drawn as fine tubes
    const ink = dark ? 0x4a505c : 0xbfc4cc; const segs = []; // thin, light box
    if (two) segs.push([[-L, -L, 0], [L, -L, 0]], [[L, -L, 0], [L, L, 0]], [[L, L, 0], [-L, L, 0]], [[-L, L, 0], [-L, -L, 0]]);
    else for (const a of [-L, L]) for (const b of [-L, L]) segs.push([[-L, a, b], [L, a, b]], [[a, -L, b], [a, L, b]], [[a, b, -L], [a, b, L]]);
    const mat = new THREE.MeshBasicMaterial({ color: ink });
    for (const [p, q] of segs) {
      const a = new THREE.Vector3(...p); const b = new THREE.Vector3(...q);
      const cyl = new THREE.Mesh(new THREE.CylinderGeometry(L * 0.0018, L * 0.0018, a.distanceTo(b), 8), mat);
      cyl.position.copy(a).add(b).multiplyScalar(0.5);
      cyl.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
      f.add(cyl);
    }
    const step = niceStep(2 * L, 10); const g = []; const m = [];
    for (let v = Math.ceil(-L / step) * step; v <= L + 1e-9; v += step) g.push(v, -L, floorZ, v, L, floorZ, -L, v, floorZ, L, v, floorZ);
    for (let v = Math.ceil(-L / (step / 2)) * (step / 2); v <= L + 1e-9; v += step / 2) m.push(v, -L, floorZ - 0.01, v, L, floorZ - 0.01, -L, v, floorZ - 0.01, L, v, floorZ - 0.01);
    if (m.length) f.add(lines(m, minor, 1));
    f.add(lines(g, grid, 1));
    // axes: one quiet grey, a little thicker than the box, with small arrowheads
    const axisCol = dark ? 0x9aa0ab : 0x8d929b;
    const axisMat = new THREE.MeshBasicMaterial({ color: axisCol });
    const dirs = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].slice(0, two ? 2 : 3);
    const r = L * 0.005; const head = L * 0.05;
    dirs.forEach((d) => {
      const dir = new THREE.Vector3(...d);
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 2 * L - head, 8), axisMat);
      shaft.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
      shaft.position.copy(dir).multiplyScalar(-head / 2);
      const cone = new THREE.Mesh(new THREE.ConeGeometry(r * 3.2, head, 14), axisMat);
      cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
      cone.position.copy(dir).multiplyScalar(L - head / 2);
      f.add(shaft, cone);
    });
    const names = ['x', 'y', 'z'];
    dirs.forEach((d, a) => f.add(this.label(names[a], d.map((q) => q * L * 1.09), 'axis-name')));
    // numbers sit along the axes, next to them, as on graph paper
    const tickStep = niceStep(2 * L, two ? 8 : 3);
    for (let v = Math.ceil(-L / tickStep) * tickStep; v <= L + 1e-9; v += tickStep) {
      if (Math.abs(v) < 1e-9 || Math.abs(v) > L * 0.95) continue;
      f.add(this.label(fmt(v, 3), [v, 0, 0], two ? 'tick t2x' : 'tick tx'));
      f.add(this.label(fmt(v, 3), [0, v, 0], two ? 'tick t2y' : 'tick ty'));
      if (!two) f.add(this.label(fmt(v / this.zScale, 3), [0, 0, v], 'tick tz'));
    }
    f.add(this.label('0', [0, 0, 0], 'tick t0'));
    this.request();
  }

  label(text, p, cls, color) {
    const el = document.createElement('div');
    el.className = `lbl ${cls}`; el.textContent = text;
    if (color) el.style.color = color;
    const o = new THREE.CSS2DObject(el);
    o.position.set(...p);
    return o;
  }

  contentLabel(text, p, cls = 'pt') { return this.label(text, p, cls); }

  clear(group) {
    group.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose());
      if (o.element) o.element.remove();
    });
    group.parent?.remove(group);
  }

  ray(event) {
    const r = this.renderer.domElement.getBoundingClientRect();
    const v = new THREE.Vector2(((event.clientX - r.left) / r.width) * 2 - 1, -((event.clientY - r.top) / r.height) * 2 + 1);
    const ray = new THREE.Raycaster(); ray.setFromCamera(v, this.camera);
    return ray;
  }

  // Where a pointer meets the horizontal plane at math height z.
  onPlane(event, z = 0) {
    const r = this.ray(event).ray; const zw = z * this.content.scale.z;
    if (Math.abs(r.direction.z) < 1e-9) return null;
    const t = (zw - r.origin.z) / r.direction.z;
    return [r.origin.x + t * r.direction.x, r.origin.y + t * r.direction.y];
  }

  toMath(p) { return [p.x, p.y, p.z / this.content.scale.z]; }
  inBox(p) { const L = this.L * 1.001; return Math.abs(p.x) <= L && Math.abs(p.y) <= L && Math.abs(p.z) <= L; }
  png() { this.draw(); return this.renderer.domElement.toDataURL('image/png'); }
}
