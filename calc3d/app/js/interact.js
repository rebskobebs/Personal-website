// Mouse and touch on the graph: click a surface to drop point P, drag P,
// drop a tool from the Tools menu onto a surface, and move the P card.
import { TOOLS, targetOf } from './tools.js';

const $ = (s) => document.querySelector(s);

export function initInteract(app) {
  const { view, state } = app;
  const canvas = view.renderer.domElement;
  const stage = $('.stage');
  let down = null; let dragging = false;

  const pickables = () => {
    const out = [];
    for (const g of app.groups.values()) g.traverse((o) => { if (o.isMesh && o.userData.pickable) out.push(o); });
    return out;
  };

  // What is under the pointer: { rowId, x, y, target } or null
  function hitAt(e, onlyRow) {
    // 2D curves y = f(x): near enough to the curve on the floor
    if (view.flat || onlyRow) {
      const p = view.onPlane(e, 0);
      if (p) {
        let best = null;
        for (const r of state.rows) {
          const info = app.infos.get(r.id);
          if (r.hidden || !info?.curve2d || info.free?.length || (onlyRow && r.id !== onlyRow)) continue;
          const d = Math.abs(info.fn(p[0], 0, 0) - p[1]);
          if (d < view.L * 0.06 && (!best || d < best.d)) best = { d, rowId: r.id, x: p[0], y: p[1], target: 'curve' };
        }
        if (best) return best;
      }
    }
    const objs = pickables().filter((m) => !onlyRow || m.userData.rowId === onlyRow);
    const h = view.ray(e).intersectObjects(objs, false).find((q) => view.inBox(q.point));
    if (!h) return null;
    const m = view.toMath(h.point); const id = h.object.userData.rowId;
    return { rowId: id, x: m[0], y: m[1], target: targetOf(app.infos.get(id)) };
  }
  function hitHandle(e) {
    if (!app.probeGroup) return null;
    const objs = []; app.probeGroup.traverse((o) => { if (o.userData.probeHandle) objs.push(o); });
    return view.ray(e).intersectObjects(objs, false)[0];
  }

  canvas.addEventListener('pointerdown', (e) => {
    down = { x: e.clientX, y: e.clientY };
    if (hitHandle(e)) {
      dragging = true; view.controls.enabled = false; canvas.setPointerCapture(e.pointerId);
      canvas.style.cursor = 'grabbing';
    }
  });
  canvas.addEventListener('pointermove', (e) => {
    if (dragging) {
      const p = state.probe; const info = app.infos.get(p.rowId);
      if (info?.curve2d) {
        const q = view.onPlane(e, 0); if (q) p.x = q[0];
      } else {
        const h = hitAt(e, p.rowId);
        if (h) { p.x = h.x; p.y = h.y; } else {
          const z = info?.fn ? info.fn(p.x, p.y) : 0;
          const q = view.onPlane(e, Number.isFinite(z) ? z : 0); if (q) { p.x = q[0]; p.y = q[1]; }
        }
      }
      p.x = Math.max(-view.L, Math.min(view.L, p.x)); p.y = Math.max(-view.L, Math.min(view.L, p.y));
      app.refreshProbeOnly();
    } else if (!e.buttons) {
      canvas.style.cursor = hitHandle(e) ? 'grab' : '';
    }
  });
  canvas.addEventListener('pointerup', (e) => {
    if (dragging) { dragging = false; view.controls.enabled = true; canvas.style.cursor = 'grab'; app.commit(); return; }
    if (!down) return;
    const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y); down = null;
    if (moved >= 6) return;
    const h = hitAt(e);
    if (h && (h.target === 'surface' || h.target === 'curve')) app.setProbe(h.rowId, h.x, h.target === 'curve' ? 0 : h.y);
  });

  // ---------- dropping a tool on the graph ----------
  stage.addEventListener('dragover', (e) => {
    if (![...e.dataTransfer.types].includes('text/calc3d-tool')) return;
    e.preventDefault(); e.dataTransfer.dropEffect = 'copy';
    stage.classList.add('drop-over');
  });
  stage.addEventListener('dragleave', (e) => { if (!stage.contains(e.relatedTarget)) stage.classList.remove('drop-over'); });
  stage.addEventListener('drop', (e) => {
    stage.classList.remove('drop-over'); document.body.classList.remove('dragging-tool');
    const id = e.dataTransfer.getData('text/calc3d-tool');
    const tool = TOOLS.find((t) => t.id === id); if (!tool) return;
    e.preventDefault();
    let h = hitAt(e);
    if (tool.target === 'pcurve') {
      const r = state.rows.find((q) => !q.hidden && app.infos.get(q.id)?.kind === 'pcurve');
      h = r ? { rowId: r.id, target: 'pcurve' } : null;
    }
    if (h && h.target === tool.target) {
      tool.apply(app, h.rowId, h);
      app.toast(`${tool.name} added at (${h.x?.toFixed?.(2) ?? ''}${h.target === 'surface' ? `, ${h.y.toFixed(2)}` : ''})`.replace(' at ()', ''));
    } else {
      const want = { surface: 'a surface z = f(x, y)', curve: 'a curve y = f(x)', pcurve: 'a space curve' }[tool.target];
      app.addToolExample(tool);
      app.toast(`No ${want.replace(/^an? /, '')} there, so an example was added. Drop tools onto ${want}.`);
    }
  });

  // ---------- the P card: buttons, inputs, dragging ----------
  const card = $('#probeCard');
  card.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.act === 'min') { card.classList.toggle('min'); app.refreshProbeOnly(); return; }
    if (b.dataset.act === 'close') { app.clearProbe(); return; }
    if (b.dataset.show) { state.probe.show[b.dataset.show] = !state.probe.show[b.dataset.show]; app.refreshProbeOnly(); app.commit(); }
  });
  card.addEventListener('input', (e) => {
    const k = e.target.dataset.k; if (!k || !state.probe) return;
    const v = +e.target.value; if (!Number.isFinite(v)) return;
    if (k === 'theta') { state.probe.theta = (v * Math.PI) / 180; e.target.nextElementSibling.textContent = `${v}°`; } else state.probe[k] = v;
    app.refreshProbeOnly();
  });
  card.addEventListener('change', () => { app.refreshProbeOnly(); app.commit(); });

  let move = null;
  card.addEventListener('pointerdown', (e) => {
    if (!e.target.closest('[data-drag]') || e.target.closest('input, button')) return;
    const r = card.getBoundingClientRect(); const s = stage.getBoundingClientRect();
    move = { dx: e.clientX - r.left, dy: e.clientY - r.top, s };
    card.setPointerCapture(e.pointerId); card.classList.add('moving');
  });
  card.addEventListener('pointermove', (e) => {
    if (!move) return;
    const { s } = move;
    const x = Math.max(0, Math.min(s.width - card.offsetWidth, e.clientX - s.left - move.dx));
    const y = Math.max(0, Math.min(s.height - 40, e.clientY - s.top - move.dy));
    Object.assign(card.style, { left: `${x}px`, top: `${y}px`, right: 'auto', bottom: 'auto' });
  });
  card.addEventListener('pointerup', () => { move = null; card.classList.remove('moving'); });
}
