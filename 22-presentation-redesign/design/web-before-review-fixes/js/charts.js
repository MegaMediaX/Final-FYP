// Small SVG line chart. Gaps in time or null values break the line.

const W = 340;
const H = 150;
const PAD = Object.freeze({ top: 8, bottom: 8, side: 6, label: 40 });
const NS = 'http://www.w3.org/2000/svg';

export function segments(points, maxGapMs) {
  const out = [];
  let current = [];
  let lastT = null;
  for (const p of points) {
    const broken = p.v === null || (lastT !== null && p.t - lastT > maxGapMs);
    if (broken && current.length) {
      out.push(current);
      current = [];
    }
    if (p.v !== null) current.push(p);
    lastT = p.t;
  }
  if (current.length) out.push(current);
  return out;
}

export function medianStep(points) {
  const steps = points.slice(1).map((p, i) => p.t - points[i].t).sort((a, b) => a - b);
  return steps.length ? steps[Math.floor(steps.length / 2)] : 0;
}

function el(name, attrs, text) {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}

// A monotone curve through the readings: smooth, and it never goes above or below the data.
function curve(pts) {
  const slope = pts.slice(1).map((p, i) => (p[1] - pts[i][1]) / (p[0] - pts[i][0] || 1));
  const tangent = pts.map((_, i) => {
    const a = slope[i - 1] ?? slope[i];
    const b = slope[i] ?? slope[i - 1];
    return a * b <= 0 ? 0 : (2 * a * b) / (a + b);
  });
  const n = (v) => v.toFixed(1);
  return pts.slice(1).reduce((d, [x, y], i) => {
    const [px, py] = pts[i];
    const third = (x - px) / 3;
    return `${d}C${n(px + third)},${n(py + tangent[i] * third)} ${n(x - third)},${n(y - tangent[i + 1] * third)} ${n(x)},${n(y)}`;
  }, `M${n(pts[0][0])},${n(pts[0][1])}`);
}

// The good band, clipped to the plotted area.
function band(range, min, max, y, x0, width) {
  const top = Math.min(max, range.warnHigh);
  const bottom = Math.max(min, range.warnLow);
  if (top <= bottom) return null;
  return el('rect', { x: x0, width, y: y(top), height: y(bottom) - y(top), class: 'band' });
}

// rtl: time runs right-to-left and the value labels move to the right side.
export function lineChart({ points, from, to, range, rtl, label }) {
  const values = points.filter((p) => p.v !== null).map((p) => p.v);
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const spread = hi - lo || 1;
  const min = lo - spread * 0.15;
  const max = hi + spread * 0.15;
  const plotW = W - PAD.side * 2 - PAD.label;
  const x0 = rtl ? PAD.side : PAD.side + PAD.label;
  const x = (t) => {
    const f = (t - from) / (to - from || 1);
    return x0 + plotW * (rtl ? 1 - f : f);
  };
  const y = (v) => PAD.top + (H - PAD.top - PAD.bottom) * (1 - (v - min) / (max - min));

  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': label, class: 'chart' });
  const good = band(range, min, max, y, x0, plotW);
  if (good) svg.append(good);
  for (const v of new Set([hi, lo])) {
    svg.append(el('line', { x1: x0, x2: x0 + plotW, y1: y(v), y2: y(v), class: 'grid' }));
    svg.append(el('text', {
      x: rtl ? W - PAD.side : PAD.side, y: y(v) + 4, class: 'axis',
      'text-anchor': rtl ? 'end' : 'start', direction: 'ltr',
    }, String(Math.round(v))));
  }
  for (const seg of segments(points, medianStep(points) * 3)) {
    // A lone point has no line, so draw a dot.
    if (seg.length === 1) {
      svg.append(el('circle', { cx: x(seg[0].t), cy: y(seg[0].v), r: 3, class: 'dot' }));
      continue;
    }
    const d = curve(seg.map((p) => [x(p.t), y(p.v)]));
    const base = H - PAD.bottom;
    svg.append(el('path', { d: `${d}L${x(seg.at(-1).t).toFixed(1)},${base}L${x(seg[0].t).toFixed(1)},${base}Z`, class: 'area' }),
      el('path', { d, class: 'line' }));
  }
  return svg;
}
