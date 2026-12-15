// Runs the original CMU Graphics term project in the page: Pyodide runs
// the unchanged Python files, our cmu_graphics.py stand-in collects the
// shapes, and this file draws them on a canvas and sends events back.

const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const FILES = ['main.py', 'graphView.py', 'graphTools.py', 'graphMath.py'];
const KEYS = {
  Enter: 'enter', Backspace: 'backspace', Delete: 'delete', ArrowLeft: 'left', ArrowRight: 'right',
  ArrowUp: 'up', ArrowDown: 'down', Tab: 'tab', Escape: 'escape', ' ': 'space',
};

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = src; s.onload = resolve; s.onerror = () => reject(new Error(`Couldn't load ${src}`));
    document.head.appendChild(s);
  });
}

export async function runOriginal({ canvas, status, base }) {
  const ctx = canvas.getContext('2d');
  let W = 1200; let H = 700; let event = null; let busy = false; let pending = null; let stepTimer = null;
  const say = (t) => { status.textContent = t; };

  // ---------- drawing ----------
  function size() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = W * dpr; canvas.height = H * dpr;
    canvas.style.aspectRatio = `${W} / ${H}`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function paint(fill, stroke, width) {
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(); }
  }
  function arrow(x1, y1, x2, y2, w) {
    const a = Math.atan2(y2 - y1, x2 - x1); const s = 6 + w * 2.5;
    ctx.beginPath(); ctx.moveTo(x2, y2);
    ctx.lineTo(x2 - s * Math.cos(a - 0.45), y2 - s * Math.sin(a - 0.45));
    ctx.lineTo(x2 - s * Math.cos(a + 0.45), y2 - s * Math.sin(a + 0.45));
    ctx.closePath(); ctx.fill();
  }
  window.cmuDraw = (json) => {
    const shapes = JSON.parse(json);
    ctx.globalAlpha = 1; ctx.fillStyle = 'white'; ctx.fillRect(0, 0, W, H);
    ctx.lineJoin = 'round'; ctx.lineCap = 'butt';
    for (const s of shapes) {
      const k = s[0];
      if (k === 'R') {
        const [, x, y, w, h, fill, border, bw, op] = s;
        ctx.globalAlpha = op / 100; ctx.beginPath(); ctx.rect(x, y, w, h); paint(fill, border, bw);
      } else if (k === 'C') {
        const [, x, y, r, fill, border, bw, op] = s;
        ctx.globalAlpha = op / 100; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); paint(fill, border, bw);
      } else if (k === 'L') {
        const [, x1, y1, x2, y2, fill, lw, op, start, end] = s;
        ctx.globalAlpha = op / 100; ctx.strokeStyle = fill; ctx.fillStyle = fill; ctx.lineWidth = lw;
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        if (end) arrow(x1, y1, x2, y2, lw);
        if (start) arrow(x2, y2, x1, y1, lw);
      } else if (k === 'P') {
        const [, pts, fill, border, bw, op] = s;
        if (pts.length < 6) continue;
        ctx.globalAlpha = op / 100; ctx.beginPath(); ctx.moveTo(pts[0], pts[1]);
        for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]);
        ctx.closePath(); paint(fill, border, bw);
      } else if (k === 'T') {
        const [, text, x, y, fill, size, bold, italic, align, op] = s;
        ctx.globalAlpha = op / 100; ctx.fillStyle = fill || 'black';
        ctx.font = `${italic ? 'italic ' : ''}${bold ? 'bold ' : ''}${size}px Arial, Helvetica, sans-serif`;
        ctx.textAlign = align.includes('left') ? 'left' : align.includes('right') ? 'right' : 'center';
        ctx.textBaseline = align.includes('top') ? 'top' : align.includes('bottom') ? 'bottom' : 'middle';
        ctx.fillText(text, x, y);
      }
    }
    ctx.globalAlpha = 1;
  };
  window.cmuReady = (w, h, steps) => {
    W = w; H = h; size();
    clearInterval(stepTimer);
    stepTimer = setInterval(() => { if (!document.hidden && visible) send('step'); }, 1000 / Math.max(1, steps));
  };
  window.cmuError = (text) => { console.error(text); say('The program hit an error. See the console for details.'); };

  // ---------- events: one at a time, newest mouse move wins ----------
  function send(kind, a = null, b = null, button = 0) {
    if (!event) return;
    if (busy) { if (kind === 'move' || kind === 'drag' || kind === 'step') { pending = [kind, a, b, button]; return; } }
    busy = true;
    try { event(kind, a, b, button); } finally { busy = false; }
    if (pending) { const p = pending; pending = null; requestAnimationFrame(() => send(...p)); }
  }
  const at = (e) => {
    const r = canvas.getBoundingClientRect();
    return [Math.round(((e.clientX - r.left) / r.width) * W), Math.round(((e.clientY - r.top) / r.height) * H)];
  };
  let down = false; let visible = true;
  new IntersectionObserver(([en]) => { visible = en.isIntersecting; }).observe(canvas);
  canvas.addEventListener('pointerdown', (e) => {
    canvas.focus(); canvas.setPointerCapture(e.pointerId); down = true;
    send('press', ...at(e), e.button);
  });
  canvas.addEventListener('pointermove', (e) => send(down ? 'drag' : 'move', ...at(e), e.button));
  canvas.addEventListener('pointerup', (e) => { down = false; send('release', ...at(e), e.button); });
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    send('wheel', e.deltaY < 0 ? 1 : -1);
  }, { passive: false });
  canvas.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const key = KEYS[e.key] ?? (e.key.length === 1 ? e.key : null);
    if (!key) return;
    e.preventDefault();
    send('key', key);
  });

  // ---------- start ----------
  say('Loading Python (Pyodide)…');
  if (!window.loadPyodide) await loadScript(`${PYODIDE}pyodide.js`);
  const py = await window.loadPyodide({ indexURL: PYODIDE });
  say('Loading the term project files…');
  py.FS.mkdirTree('/tp');
  const all = [...FILES.map((f) => [`${base}tp/${f}`, f]), [`${base}cmu_graphics.py`, 'cmu_graphics.py']];
  await Promise.all(all.map(async ([url, name]) => {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Couldn't load ${name}`);
    py.FS.writeFile(`/tp/${name}`, await res.text());
  }));
  say('Starting…');
  size();
  await py.runPythonAsync(`
import sys, os
sys.path.insert(0, '/tp')
os.chdir('/tp')
_g = {'__name__': '__main__', '__file__': '/tp/main.py'}
exec(compile(open('/tp/main.py').read(), '/tp/main.py', 'exec'), _g)
`);
  event = py.pyimport('cmu_graphics')._event;
  window.cmuPy = py; // handy for debugging in the console
  say('');
  canvas.focus();
}
