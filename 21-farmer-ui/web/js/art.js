// Original line drawings and the range bar under each reading. Decoration only: the words next
// to them carry the meaning, so all of it is hidden from screen readers.

const NS = 'http://www.w3.org/2000/svg';

const ICONS = Object.freeze({
  temp: 'M10 13.5V5a2 2 0 0 1 4 0v8.5a4 4 0 1 1-4 0zM12 9v7',
  rh: 'M12 3.5c3 4 6 7 6 10.5a6 6 0 0 1-12 0c0-3.5 3-6.5 6-10.5z',
  co2: 'M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h6',
  soil: 'M3 17c3-2 6 2 9 0s6-2 9 0M3 21c3-2 6 2 9 0s6-2 9 0M12 14V9m0 0c0-3 2-5 5-5 0 3-2 5-5 5zm0 2c0-2-2-4-5-4 0 3 2 4 5 4z',
  fan: 'M12 12c-1-4 0-8 3-8s3 5-3 8zm0 0c4-1 8 0 8 3s-5 3-8-3zm0 0c1 4 0 8-3 8s-3-5 3-8zm0 0c-4 1-8 0-8-3s5-3 8 3z',
  hum: 'M7 21h10l1-7H6zM9 10c-2-2 2-3 0-6m6 6c-2-2 2-3 0-6',
  cool: 'M12 3v18M4.200 7.500l15.600 9M19.800 7.500l-15.600 9M9.500 4.500 12 6.500l2.500-2M9.500 19.500 12 17.500l2.500 2',
  heat: 'M7 4c-2 3 2 5 0 8s2 5 0 8M12 4c-2 3 2 5 0 8s2 5 0 8M17 4c-2 3 2 5 0 8s2 5 0 8',
  pump: 'M4 20h16M7 20v-8h7a3 3 0 0 1 3 3v1M10 12V7M7 7h6M19 18.500v.5',
});

// The span each bar covers. Readings outside it sit at the end; the number stays exact.
const SCALES = Object.freeze({ temp: [10, 34], rh: [60, 100], co2: [300, 2000], soil: [20, 100] });

function el(name, attrs) {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

export function icon(name) {
  const svg = el('svg', { viewBox: '0 0 24 24', class: `icon icon-${name}`, 'aria-hidden': 'true', focusable: 'false' });
  svg.append(el('path', { d: ICONS[name] }));
  return svg;
}

// The bar runs right-to-left in Arabic, like the charts.
export function gauge(key, value, range, state) {
  const [min, max] = SCALES[key];
  const rtl = document.documentElement.dir === 'rtl';
  const at = (v) => Math.round(Math.min(1, Math.max(0, (v - min) / (max - min))) * 1000) / 10;
  const from = at(range.warnLow);
  const to = at(range.warnHigh);
  const svg = el('svg', { class: 'gauge', 'aria-hidden': 'true', focusable: 'false', 'data-key': key });
  svg.append(el('rect', { class: 'track', x: 0, y: 4, width: '100%', height: 6, rx: 3 }),
    el('rect', { class: 'zone', x: `${rtl ? 100 - to : from}%`, y: 4, width: `${to - from}%`, height: 6, rx: 3 }));
  if (value !== null && Number.isFinite(value)) {
    // Kept a little inside the ends so the dot is never cut off.
    const p = 3 + at(value) * 0.94;
    svg.append(el('circle', { class: `mark-${state}`, cx: `${rtl ? 100 - p : p}%`, cy: 7, r: 6 }));
  }
  return svg;
}

const last = new Map();

// Slides each dot from where it was. Nodes are redrawn by polling, so this cannot be a CSS transition.
export function glideGauges(container) {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  for (const svg of container.querySelectorAll('.gauge')) {
    const dot = svg.querySelector('circle');
    if (!dot) continue;
    const now = dot.getAttribute('cx');
    const before = last.get(svg.dataset.key);
    last.set(svg.dataset.key, now);
    if (before && before !== now && !still) {
      dot.animate([{ cx: before }, { cx: now }], { duration: 600, easing: 'cubic-bezier(.22,.7,.25,1)' });
    }
  }
}
