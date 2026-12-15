// The Tools and Shapes menus. A tool can be clicked (adds a worked
// example) or dragged onto a surface or curve in the view (applies there).

const show = (o) => ({ plane: false, traces: false, grad: false, dir: false, normal: false, ...o });
const r1 = (v) => Math.round(v * 10) / 10;

export const TOOLS = [
  {
    id: 'tangentPlane', how: 'Drop it on a surface. Drag P to move the plane.', name: 'Tangent plane', icon: 'bi-square', target: 'surface',
    hint: 'z = f(x, y), at a point',
    example: { rows: [{ text: 'z = 4 - (x^2 + y^2)/3' }], probe: { x: 1.4, y: 0.9, show: show({ plane: true, normal: true }) } },
    apply: (app, id, p) => app.setProbe(id, p.x, p.y, show({ plane: true, normal: true })),
  },
  {
    id: 'partials', how: 'Drop it on a surface. The red and green slices show each slope.', name: 'Partial derivatives', icon: 'bi-bezier2', target: 'surface',
    hint: '∂f/∂x, ∂f/∂y as slopes',
    example: { rows: [{ text: 'z = sin(x) + cos(y)' }], probe: { x: 1, y: 0.8, show: show({ traces: true }) } },
    apply: (app, id, p) => app.setProbe(id, p.x, p.y, show({ traces: true })),
  },
  {
    id: 'gradient', how: 'Drop it on a surface. Arrows point uphill.', name: 'Gradient', icon: 'bi-arrow-up-right', target: 'surface',
    hint: '∇f and the gradient field',
    example: { rows: [{ text: 'z = 3x exp(-(x^2 + y^2)/6)', opts: { gradField: true, contours: true } }], probe: { x: -1.2, y: 1.6, show: show({ grad: true }) } },
    apply: (app, id, p) => { app.setOpt(id, 'gradField', true); app.setProbe(id, p.x, p.y, show({ grad: true })); },
  },
  {
    id: 'directional', how: 'Drop it on a surface, then turn the direction in the card.', name: 'Directional derivative', icon: 'bi-compass', target: 'surface',
    hint: 'slope in any direction u',
    example: { rows: [{ text: 'z = xy/4' }], probe: { x: 1.5, y: 1, theta: 0.8, show: show({ plane: true, dir: true, grad: true }) }, L: 4 },
    apply: (app, id, p) => app.setProbe(id, p.x, p.y, show({ plane: true, dir: true, grad: true })),
  },
  {
    id: 'level', how: 'Drop it on a surface. Curves appear on it and on the floor.', name: 'Level curves', icon: 'bi-layers', target: 'surface',
    hint: 'contours on the surface and floor',
    example: { rows: [{ text: 'z = x^2/4 - y^2/6', opts: { contours: true } }] },
    apply: (app, id) => app.setOpt(id, 'contours', true),
  },
  {
    id: 'critical', how: 'Drop it on a surface. Points in view are labelled.', name: 'Critical points', icon: 'bi-geo', target: 'surface',
    hint: 'max, min and saddle points',
    example: { rows: [{ text: 'z = x^3/8 - 3x/2 + 1.5cos(y)', opts: { crit: true } }] },
    apply: (app, id) => app.setOpt(id, 'crit', true),
  },
  {
    id: 'volume', how: 'Drop it on a surface. Set the region and the box count under the row.', name: 'Double integral', icon: 'bi-box', target: 'surface',
    hint: 'volume, with Riemann boxes',
    example: { rows: [{ text: 'z = 4 - x^2/4 - y^2/4', opts: { opacity: 0.35, integral: { a: '0', b: '2', c: '0', d: 'x', n: 6, rule: 'mid' } } }], L: 3 },
    apply: (app, id, p) => {
      app.setOpt(id, 'opacity', 0.35);
      app.setOpt(id, 'integral', { a: String(r1(p.x - 1)), b: String(r1(p.x + 1)), c: String(r1(p.y - 1)), d: String(r1(p.y + 1)), n: 6, rule: 'mid' });
    },
  },
  {
    id: 'tangentLine', how: 'Drop it on a curve y = f(x). Drag P along the curve.', name: 'Tangent line (2D)', icon: 'bi-slash-lg', target: 'curve',
    hint: 'y = f(x), at a point',
    example: { rows: [{ text: 'y = x^2/2 - 1' }], probe: { x: 1 }, mode: '2D' },
    apply: (app, id, p) => app.setProbe(id, p.x, 0, show({})),
  },
  {
    id: 'area', how: 'Drop it on a curve y = f(x). Set a, b and the rectangles under the row.', name: 'Area under a curve (2D)', icon: 'bi-bar-chart', target: 'curve',
    hint: '∫ f(x) dx with rectangles',
    example: { rows: [{ text: 'y = x^2/2', opts: { area: { a: '0', b: '2', n: 8, rule: 'mid' } } }], mode: '2D' },
    apply: (app, id, p) => app.setOpt(id, 'area', { a: String(r1(p.x - 1)), b: String(r1(p.x + 1)), n: 8, rule: 'mid' }),
  },
  {
    id: 'velocity', how: 'Drop it anywhere with a space curve. Set t under the row.', name: 'Velocity on a curve', icon: 'bi-arrow-repeat', target: 'pcurve',
    hint: 'r(t) and r′(t) on a space curve',
    example: { rows: [{ text: 's = 2 from 0 to 12.5' }, { text: '(3cos(t), 3sin(t), t/2 - 3)', opts: { tmin: '0', tmax: '4pi', tpoint: 's' } }] },
    apply: (app, id) => app.setOpt(id, 'tpoint', '1'),
  },
];

export const SHAPES = [
  { name: 'Sphere', text: 'x^2 + y^2 + z^2 = 9' },
  { name: 'Ellipsoid', text: 'x^2/16 + y^2/9 + z^2/4 = 1' },
  { name: 'Paraboloid', text: 'z = (x^2 + y^2)/4 - 3' },
  { name: 'Saddle', text: 'z = (x^2 - y^2)/4' },
  { name: 'Cone', text: 'z^2 = x^2 + y^2' },
  { name: 'Cylinder', text: 'x^2 + y^2 = 4' },
  { name: 'Plane', text: 'z = 1 + x/2 - y/3' },
  { name: 'Hyperboloid', text: 'x^2 + y^2 - z^2 = 1' },
  { name: 'Torus', text: '(cos(u)(3 + cos(v)), sin(u)(3 + cos(v)), sin(v))' },
  { name: 'Helix', text: '(3cos(t), 3sin(t), t/3 - 3)', opts: { tmin: '0', tmax: '6pi' } },
  { name: 'Ripple', text: 'z = 2sin(sqrt(x^2 + y^2))' },
  { name: 'Parabola (2D)', text: 'y = x^2/2 - 2' },
  { name: 'Circle (2D)', text: 'x^2 + y^2 = 9' },
  { name: 'Sine wave (2D)', text: 'y = 2sin(x)' },
];

// Which tool targets fit a parsed row
export function targetOf(info) {
  if (!info) return null;
  if (info.curve2d) return 'curve';
  if ((info.kind === 'surface' && info.axis === 'z') || (info.kind === 'fdef' && info.fn)) return 'surface';
  if (info.kind === 'pcurve') return 'pcurve';
  return null;
}
