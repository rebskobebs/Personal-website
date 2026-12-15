// Ready-made starting points, one per idea in a multivariable course.
const show = (o = {}) => ({ plane: true, traces: true, grad: true, dir: false, normal: false, ...o });

export const EXAMPLES = [
  {
    id: 'tangent', title: 'Partial derivatives & tangent plane',
    blurb: 'Drag the point P. The red and green slices are ∂f/∂x and ∂f/∂y as slopes.',
    rows: [{ text: 'z = 4 - (x^2 + y^2)/3' }],
    probe: { row: 0, x: 1.4, y: 0.9, theta: 0.6, show: show() },
  },
  {
    id: 'gradient', title: 'Gradient field & level curves',
    blurb: 'Arrows on the floor point uphill and cross every level curve at a right angle.',
    rows: [{ text: 'z = 3x exp(-(x^2 + y^2)/6)', opts: { contours: true, gradField: true } }],
    probe: { row: 0, x: -1.2, y: 1.6, theta: 0, show: show({ plane: false, traces: false }) },
  },
  {
    id: 'critical', title: 'Critical points',
    blurb: 'Maxima, minima and saddles, found with Newton’s method and sorted by the second-derivative test.',
    rows: [{ text: 'z = x^3/8 - 3x/2 + 1.5cos(y)', opts: { crit: true, contours: true } }],
  },
  {
    id: 'integral', title: 'Double integral & Riemann sums',
    blurb: 'Volume under z over the triangle 0 ≤ y ≤ x ≤ 2. Slide the box count and watch the sum close in.',
    rows: [{ text: 'z = 4 - x^2/4 - y^2/4', opts: { opacity: 0.35, integral: { a: '0', b: '2', c: '0', d: 'x', n: 6, rule: 'mid' } } }],
    view: { L: 3 },
  },
  {
    id: 'directional', title: 'Directional derivative',
    blurb: 'Turn the direction u. The slope along u is ∇f · u, largest along ∇f.',
    rows: [{ text: 'z = xy/4' }],
    probe: { row: 0, x: 1.5, y: 1, theta: 0.8, show: show({ traces: false, dir: true }) },
    view: { L: 4 },
  },
  {
    id: 'tangentline', title: 'Tangent line (2D)',
    blurb: 'Drag P along the curve. The orange line’s slope is f′(x).',
    rows: [{ text: 'y = x^3/6 - x' }],
    probe: { row: 0, x: 1.5, y: 0 }, mode: '2D',
  },
  {
    id: 'area', title: 'Area under a curve (2D)',
    blurb: 'More rectangles bring the Riemann sum closer to the integral.',
    rows: [{ text: 'y = 2 + sin(x)', opts: { area: { a: '-2', b: '3', n: 8, rule: 'mid' } } }], mode: '2D',
  },
  {
    id: 'sliders', title: 'Sliders',
    blurb: 'Any new letter can become a slider. Press ▶ to animate.',
    rows: [
      { text: 'a = 2 from -3 to 3' },
      { text: 'b = 1.5 from 0.2 to 4' },
      { text: 'z = a cos(b sqrt(x^2 + y^2)) exp(-(x^2 + y^2)/20)' },
    ],
  },
  {
    id: 'implicit', title: 'Implicit surfaces',
    blurb: 'Move c through 0: two sheets become a cone, then one sheet.',
    rows: [{ text: 'c = 1 from -3 to 3' }, { text: 'x^2 + y^2 - z^2 = c' }],
  },
  {
    id: 'curve', title: 'Space curve & velocity',
    blurb: 'A helix r(t) with its velocity vector r′(t). Press ▶ on s to move along it.',
    rows: [
      { text: 's = 2 from 0 to 12.5' },
      { text: '(3cos(t), 3sin(t), t/2 - 3)', opts: { tmin: '0', tmax: '4pi', tpoint: 's' } },
    ],
  },
  {
    id: 'torus', title: 'Parametric surface',
    blurb: 'A torus from (u, v). Change the ranges to cut it open.',
    rows: [{ text: '(cos(u)(3 + cos(v)), sin(u)(3 + cos(v)), sin(v))', opts: { umin: '0', umax: '2pi', vmin: '0', vmax: '2pi' } }],
  },
  {
    id: 'sphere', title: 'Sphere meets plane',
    blurb: 'An implicit sphere cut by a tilted plane.',
    rows: [{ text: 'x^2 + y^2 + z^2 = 9' }, { text: 'z = 0.4x + 0.3y + 1', opts: { opacity: 0.7 } }],
  },
];
