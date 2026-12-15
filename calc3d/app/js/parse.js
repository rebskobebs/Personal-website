// Reading a row: turns typed text into a classified, compiled object.
// Uses math.js (global `math`) for parsing, LaTeX and symbolic derivatives,
// then compiles the tree to a plain JavaScript function for speed.

const M = globalThis.math;

export const VARS = new Set(['x', 'y', 'z', 't', 'u', 'v']);
const CONSTS = new Set(['pi', 'e']);
const FUNCS = {
  sin: 1, cos: 1, tan: 1, sec: 1, csc: 1, cot: 1,
  asin: 1, acos: 1, atan: 1, sinh: 1, cosh: 1, tanh: 1,
  asinh: 1, acosh: 1, atanh: 1, sqrt: 1, cbrt: 1, exp: 1,
  log: [1, 2], log10: 1, log2: 1, abs: 1, floor: 1, ceil: 1,
  round: 1, sign: 1, atan2: 2, min: -1, max: -1, nthRoot: 2,
};
const FUNC_NAMES = Object.keys(FUNCS).concat(['ln']).sort((a, b) => b.length - a.length);

export class ParseError extends Error {}

// ---------- text clean-up ----------
function clean(text) {
  return text
    .replace(/√/g, 'sqrt').replace(/π/g, 'pi').replace(/[·×]/g, '*').replace(/[−–]/g, '-')
    .replace(/²/g, '^2').replace(/³/g, '^3').replace(/\*\*/g, '^')
    .replace(/\b(sin|cos|tan|sec|csc|cot|ln|log|exp|sqrt)\s+([a-z0-9.]+)\b(?!\s*\()/g, '$1($2)');
}

// Split at top-level commas, ignoring commas inside brackets.
function splitTop(text, sep) {
  const parts = []; let depth = 0; let start = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '(' || c === '[') depth++;
    else if (c === ')' || c === ']') depth--;
    else if (c === sep && depth === 0) { parts.push(text.slice(start, i)); start = i + 1; }
  }
  parts.push(text.slice(start));
  return parts;
}

function wrapsWhole(text) {
  if (!text.startsWith('(') || !text.endsWith(')')) return false;
  let depth = 0;
  for (let i = 0; i < text.length; i++) {
    if (text[i] === '(') depth++;
    else if (text[i] === ')') { depth--; if (depth === 0 && i < text.length - 1) return false; }
  }
  return true;
}

// ---------- tree normalisation ----------
const mul = (a, b) => new M.OperatorNode('*', 'multiply', [a, b], true);
const paren = (n) => new M.ParenthesisNode(n);

function symbolNode(name, ctx) {
  if (VARS.has(name) || CONSTS.has(name) || ctx.sliders.has(name)) return new M.SymbolNode(name);
  for (const f of FUNC_NAMES) {
    if (name.length > f.length && name.startsWith(f)) {
      return makeFunc(f, [symbolNode(name.slice(f.length), ctx)], ctx);
    }
  }
  if (/^[a-zA-Z]$/.test(name)) { ctx.free.add(name); return new M.SymbolNode(name); }
  if (/^[a-zA-Z]+$/.test(name)) {
    // "xy" means x*y, "2pix" means 2*pi*x
    const pieces = name.match(/pi|[a-zA-Z]/g).map((p) => symbolNode(p, ctx));
    return pieces.reduce((acc, p) => mul(acc, p));
  }
  throw new ParseError(`I don't know "${name}"`);
}

function makeFunc(name, args, ctx) {
  if (name === 'ln') name = 'log';
  if (FUNCS[name] !== undefined) {
    const want = FUNCS[name];
    const ok = want === -1 ? args.length >= 1 : Array.isArray(want) ? want.includes(args.length) : args.length === want;
    if (!ok) throw new ParseError(`${name} takes ${Array.isArray(want) ? want.join(' or ') : want} input(s)`);
    return new M.FunctionNode(new M.SymbolNode(name), args);
  }
  if (ctx.userFns.has(name)) {
    const def = ctx.userFns.get(name);
    if (args.length !== def.params.length) throw new ParseError(`${name} needs ${def.params.length} input(s)`);
    return paren(def.body.transform((n) => {
      const i = n.isSymbolNode ? def.params.indexOf(n.name) : -1;
      return i >= 0 ? paren(args[i]) : n;
    }));
  }
  // "x(y+1)" or "a(x-1)" is a product, "xsin(y)" is x*sin(y)
  if (args.length === 1 && /^[a-zA-Z]$/.test(name)) return mul(symbolNode(name, ctx), paren(args[0]));
  for (const f of FUNC_NAMES) {
    if (name.length > f.length && name.endsWith(f)) {
      return mul(symbolNode(name.slice(0, -f.length), ctx), makeFunc(f, args, ctx));
    }
  }
  throw new ParseError(`Unknown function "${name}"`);
}

function normalize(node, ctx) {
  switch (node.type) {
    case 'ConstantNode':
      if (typeof node.value !== 'number') throw new ParseError('Only numbers are allowed');
      return node;
    case 'ParenthesisNode': return paren(normalize(node.content, ctx));
    case 'SymbolNode': return symbolNode(node.name, ctx);
    case 'OperatorNode': {
      const allowed = ['add', 'subtract', 'multiply', 'divide', 'pow', 'unaryMinus', 'unaryPlus', 'mod'];
      if (!allowed.includes(node.fn)) throw new ParseError(`"${node.op}" isn't supported here`);
      return new M.OperatorNode(node.op, node.fn, node.args.map((a) => normalize(a, ctx)), node.implicit);
    }
    case 'FunctionNode': {
      if (!node.fn.isSymbolNode) throw new ParseError('Unsupported function call');
      return makeFunc(node.fn.name, node.args.map((a) => normalize(a, ctx)), ctx);
    }
    default:
      throw new ParseError('That kind of expression isn\'t supported');
  }
}

function parseExpr(text, ctx) {
  if (!text.trim()) throw new ParseError('Something is missing');
  let tree;
  try { tree = M.parse(text); } catch (err) { throw new ParseError(friendly(err.message)); }
  return normalize(tree, ctx);
}

// Bounds share the equation grammar, with only sliders and optionally x.
export function boundFunction(text, S, allowX = false) {
  const ctx = { sliders: new Set(Object.keys(S)), userFns: new Map(), free: new Set() };
  try {
    const node = parseExpr(clean(String(text)), ctx);
    if (!ctx.free.size && onlyUses(usedSymbols(node), allowX ? ['x'] : [])) return compile(node, S);
  } catch (err) {
    if (!(err instanceof ParseError)) throw err;
  }
  return () => NaN;
}

function friendly(msg) {
  if (/Parenthesis \) expected/.test(msg)) return 'A ")" is missing';
  if (/Unexpected end/.test(msg)) return 'The expression ends too early';
  if (/Value expected/.test(msg)) return 'Something is missing after an operator';
  return msg.replace(/\(char \d+\)/, '').trim();
}

function usedSymbols(node) {
  const s = new Set();
  node.traverse((n) => { if (n.isSymbolNode && !n.isFunctionNode) s.add(n.name); });
  // FunctionNode's own name is a SymbolNode child too: drop function names
  for (const f of FUNC_NAMES) s.delete(f);
  return s;
}

// ---------- compile to JavaScript ----------
const H = {
  sec: (a) => 1 / Math.cos(a), csc: (a) => 1 / Math.sin(a), cot: (a) => 1 / Math.tan(a),
  log: (a, b) => (b === undefined ? Math.log(a) : Math.log(a) / Math.log(b)),
  nthRoot: (a, n) => (a < 0 && n % 2 === 1 ? -Math.pow(-a, 1 / n) : Math.pow(a, 1 / n)),
  mod: (a, b) => ((a % b) + b) % b,
  pow: (a, b) => {
    if (a < 0 && !Number.isInteger(b)) {
      const q = 1 / b; const r = Math.round(q);
      if (Math.abs(q - r) < 1e-9 && Math.abs(r) % 2 === 1) return -Math.pow(-a, b);
    }
    return Math.pow(a, b);
  },
};
const JS_FN = {
  sin: 'Math.sin', cos: 'Math.cos', tan: 'Math.tan', asin: 'Math.asin', acos: 'Math.acos',
  atan: 'Math.atan', sinh: 'Math.sinh', cosh: 'Math.cosh', tanh: 'Math.tanh', asinh: 'Math.asinh',
  acosh: 'Math.acosh', atanh: 'Math.atanh', sqrt: 'Math.sqrt', cbrt: 'Math.cbrt', exp: 'Math.exp',
  log10: 'Math.log10', log2: 'Math.log2', abs: 'Math.abs', floor: 'Math.floor', ceil: 'Math.ceil',
  round: 'Math.round', sign: 'Math.sign', atan2: 'Math.atan2', min: 'Math.min', max: 'Math.max',
  sec: 'H.sec', csc: 'H.csc', cot: 'H.cot', log: 'H.log', nthRoot: 'H.nthRoot',
};

function toJS(node) {
  switch (node.type) {
    case 'ConstantNode': return `(${Number(node.value)})`;
    case 'ParenthesisNode': return `(${toJS(node.content)})`;
    case 'SymbolNode':
      if (node.name === 'pi') return 'Math.PI';
      if (node.name === 'e') return 'Math.E';
      if (VARS.has(node.name)) return node.name;
      if (/^[a-zA-Z]$/.test(node.name)) return `S.${node.name}`;
      throw new ParseError(`Can't use "${node.name}"`);
    case 'OperatorNode': {
      const a = node.args.map(toJS);
      switch (node.fn) {
        case 'add': return `(${a[0]}+${a[1]})`;
        case 'subtract': return `(${a[0]}-${a[1]})`;
        case 'multiply': return `(${a[0]}*${a[1]})`;
        case 'divide': return `(${a[0]}/${a[1]})`;
        case 'pow': return `H.pow(${a[0]},${a[1]})`;
        case 'mod': return `H.mod(${a[0]},${a[1]})`;
        case 'unaryMinus': return `(-${a[0]})`;
        case 'unaryPlus': return a[0];
        default: throw new ParseError(`"${node.op}" isn't supported`);
      }
    }
    case 'FunctionNode': {
      const f = JS_FN[node.fn.name];
      if (!f) throw new ParseError(`Unknown function "${node.fn.name}"`);
      return `${f}(${node.args.map(toJS).join(',')})`;
    }
    default: throw new ParseError('Unsupported expression');
  }
}

// The returned function reads slider values live from S, so moving a
// slider never needs a recompile.
export function compile(node, S) {
  const body = toJS(node);
  // eslint-disable-next-line no-new-func
  return new Function('H', 'S', `return function(x,y,z,t,u,v){return ${body};}`)(H, S);
}

// single letters print as plain italic variables
const texHandler = (n) => (n.isSymbolNode && /^[a-zA-Z]$/.test(n.name) ? ` ${n.name}` : undefined);
export function tex(node) {
  try { return node.toTex({ parenthesis: 'auto', implicit: 'hide', handler: texHandler }); } catch { return ''; }
}

// Derivatives for reading: simplified, constants first, "a - b" not "a + -b".
const RULES = M.simplify.rules.concat(['n1*-n2 -> -(n1*n2)', 'n*1 -> n', 'n1/1 -> n1', 'n1 + -n2 -> n1 - n2', 'n1 * -1 / n2 -> -(n1/n2)', '(-n1)/n2 -> -(n1/n2)']);
const strip = (n) => (n.isParenthesisNode ? strip(n.content) : n);
function tidy(node) {
  if (node.isParenthesisNode) return paren(tidy(node.content));
  if (!node.isOperatorNode) {
    return node.isFunctionNode ? new M.FunctionNode(node.fn, node.args.map(tidy)) : node;
  }
  const args = node.args.map(tidy);
  const [a, b] = args.map(strip);
  if (node.fn === 'multiply' && args.length === 2) {
    if (b.isConstantNode && !a.isConstantNode) return new M.OperatorNode('*', 'multiply', [args[1], args[0]], true);
    return new M.OperatorNode('*', 'multiply', args, a.isConstantNode && !b.isConstantNode);
  }
  if (node.fn === 'add' && b?.isOperatorNode && b.fn === 'unaryMinus') return new M.OperatorNode('-', 'subtract', [args[0], b.args[0]]);
  if (node.fn === 'add' && b?.isConstantNode && b.value < 0) return new M.OperatorNode('-', 'subtract', [args[0], new M.ConstantNode(-b.value)]);
  if (node.fn === 'unaryMinus' && a.isOperatorNode && a.fn === 'multiply' && strip(a.args[0]).isConstantNode) {
    return new M.OperatorNode('*', 'multiply', [new M.ConstantNode(-strip(a.args[0]).value), a.args[1]], true);
  }
  return new M.OperatorNode(node.op, node.fn, args, node.implicit);
}
// the same, as plain text: "-2x/3"
export function niceStr(d) {
  if (!d) return null;
  try {
    let t = tidy(M.simplify(d, RULES)).toString({ implicit: 'hide', parenthesis: 'auto' })
      .replace(/ \* /g, '*').replace(/ \/ /g, '/').replace(/ \^ /g, '^')
      .replace(/(\d) ([a-z(])/g, '$1$2');
    // -(2x/3) reads better as -2x/3
    const m = t.match(/^-\((.*)\)$/);
    if (m && !/[+-]/.test(m[1])) t = `-${m[1]}`;
    return t;
  } catch { return d.toString(); }
}
function niceTex(d) {
  try { return tex(tidy(M.simplify(d, RULES))); } catch { return tex(d); }
}

function derivative(node, v) {
  try {
    const d = M.derivative(node, v);
    toJS(d); // Unsupported symbolic functions can still use numerical slopes.
    return d;
  } catch { return null; }
}

// ---------- classifying a row ----------
function surfaceInfo(node, axis, S) {
  const info = { kind: 'surface', axis, node, tex: tex(node), fn: compile(node, S) };
  if (axis === 'y' && onlyUses(usedSymbols(node), ['x'])) {
    // y = f(x): a curve in 2D (a sheet standing on it in 3D)
    const d = derivative(node, 'x');
    info.curve2d = true; info.d1Tex = d ? niceTex(d) : null; info.d1Str = niceStr(d); info.f1p = d ? compile(d, S) : null;
  }
  if (axis !== 'z') return info;
  const dx = derivative(node, 'x'); const dy = derivative(node, 'y');
  info.dx = dx; info.dy = dy;
  info.dxTex = dx ? niceTex(dx) : null; info.dyTex = dy ? niceTex(dy) : null;
  info.dxStr = niceStr(dx); info.dyStr = niceStr(dy);
  info.fx = dx ? compile(dx, S) : null; info.fy = dy ? compile(dy, S) : null;
  const dxx = dx && derivative(dx, 'x'); const dxy = dx && derivative(dx, 'y'); const dyy = dy && derivative(dy, 'y');
  info.fxx = dxx ? compile(dxx, S) : null; info.fxy = dxy ? compile(dxy, S) : null; info.fyy = dyy ? compile(dyy, S) : null;
  return info;
}

function onlyUses(syms, allowed) {
  for (const s of syms) if (VARS.has(s) && !allowed.includes(s)) return false;
  return true;
}

// ctx: { sliders:Set, userFns:Map, S:{} }
export function parseRow(raw, ctx) {
  const text = clean(raw.trim());
  if (!text) return { kind: 'empty' };
  const local = { sliders: ctx.sliders, userFns: ctx.userFns, free: new Set() };
  const out = classify(text, local, ctx);
  out.free = [...local.free].filter((n) => !ctx.sliders.has(n) && n !== out.name);
  return out;
}

function classify(text, local, ctx) {
  const S = ctx.S;
  const sides = splitTop(text, '=');
  if (sides.length > 2) throw new ParseError('Use only one "="');

  if (sides.length === 1) {
    if (wrapsWhole(text) && splitTop(text.slice(1, -1), ',').length > 1) return tuple(text, local, S);
    const node = parseExpr(text, local);
    const syms = usedSymbols(node);
    if (![...syms].some((s) => VARS.has(s))) {
      return { kind: 'value', node, tex: tex(node), fn: compile(node, S) };
    }
    if (onlyUses(syms, ['x', 'y'])) return surfaceInfo(node, 'z', S);
    if (onlyUses(syms, ['x', 'y', 'z'])) throw new ParseError('Add "= a number" to draw a surface like this');
    throw new ParseError('Use t inside ( , , ) for curves, and u, v for surfaces');
  }

  const [lhs, rhs] = sides.map((s) => s.trim());
  const def = lhs.match(/^([a-zA-Z])\s*\(\s*([a-z](?:\s*,\s*[a-z])*)\s*\)$/);
  if (def && !VARS.has(def[1])) {
    const params = def[2].split(',').map((p) => p.trim());
    const body = parseExpr(rhs, local);
    params.forEach((p) => local.free.delete(p));
    const out = { kind: 'fdef', name: def[1], params, body, tex: `${def[1]}(${params.join(',')})=${tex(body)}` };
    if (params.join(',') === 'x' && onlyUses(usedSymbols(body), ['x'])) Object.assign(out, surfaceInfo(body, 'y', S), { kind: 'fdef', tex: out.tex });
    if (params.join(',') === 'x,y' && onlyUses(usedSymbols(body), ['x', 'y'])) Object.assign(out, surfaceInfo(body, 'z', S), { kind: 'fdef', tex: out.tex });
    return out;
  }

  if (/^[a-zA-Z]$/.test(lhs) && !VARS.has(lhs) && !CONSTS.has(lhs)) {
    // a = 2, or a = 2 from 0 to 5 (as in the original)
    const range = rhs.match(/^(.*?)\s+from\s+(.+?)\s+to\s+(.+)$/);
    const num = (t) => {
      const node = parseExpr(t, local);
      if ([...usedSymbols(node)].some((q) => VARS.has(q) || q === lhs)) throw new ParseError('Use z, x or y on the left to draw a surface');
      const v = compile(node, S)();
      if (!Number.isFinite(v)) throw new ParseError('That value is not a real number');
      return v;
    };
    const value = num(range ? range[1] : rhs);
    let min = -10; let max = 10;
    if (range) { min = num(range[2]); max = num(range[3]); if (!(max > min)) throw new ParseError('The slider needs from < to'); }
    return { kind: 'slider', name: lhs, value, min, max, ranged: !!range, tex: `${lhs}=${value}` };
  }

  if (rhs === 'z' && lhs !== 'z') {
    const node = parseExpr(lhs, local);
    if (onlyUses(usedSymbols(node), ['x', 'y'])) {
      const info = surfaceInfo(node, 'z', S);
      info.tex += '=z';
      return info;
    }
  }
  if (['z', 'x', 'y'].includes(lhs)) {
    const node = parseExpr(rhs, local);
    const others = { z: ['x', 'y'], x: ['y', 'z'], y: ['x', 'z'] }[lhs];
    if (onlyUses(usedSymbols(node), others)) {
      const info = surfaceInfo(node, lhs, S);
      info.tex = `${lhs}=${info.tex}`;
      return info;
    }
  }

  const left = parseExpr(lhs, local); const right = parseExpr(rhs, local);
  const node = new M.OperatorNode('-', 'subtract', [paren(left), paren(right)]);
  if (!onlyUses(usedSymbols(node), ['x', 'y', 'z'])) throw new ParseError('Equations can only use x, y and z');
  // A double-valued surface needs a branch before using z = f(x,y) tools.
  const squaredZ = s => /^z\s*\^\s*2$/.test(s);
  const branch = squaredZ(lhs) && !usedSymbols(right).has('z') ? rhs
    : squaredZ(rhs) && !usedSymbols(left).has('z') ? lhs : null;
  return { kind: 'implicit', branch, node, tex: `${tex(left)}=${tex(right)}`, fn: compile(node, S), flat: !usedSymbols(node).has('z') };
}

function tuple(text, local, S) {
  const parts = splitTop(text.slice(1, -1), ',');
  if (parts.length !== 3) throw new ParseError('Points, curves and surfaces need 3 coordinates (x, y, z)');
  const nodes = parts.map((p) => parseExpr(p, local));
  const syms = new Set(nodes.flatMap((n) => [...usedSymbols(n)]));
  const texs = nodes.map(tex);
  const fns = nodes.map((n) => compile(n, S));
  const texAll = `\\left(${texs.join(',\\;')}\\right)`;
  if (syms.has('x') || syms.has('y') || syms.has('z')) throw new ParseError('Use t for curves, u and v for surfaces');
  if (syms.has('u') || syms.has('v')) {
    if (syms.has('t')) throw new ParseError('Use either t, or u and v, not both');
    return { kind: 'psurface', fns, tex: texAll };
  }
  if (syms.has('t')) {
    const d = nodes.map((n) => derivative(n, 't'));
    const vel = d.every(Boolean) ? d.map((n) => compile(n, S)) : null;
    return { kind: 'pcurve', fns, vel, tex: texAll };
  }
  return { kind: 'point', fns, tex: texAll };
}
