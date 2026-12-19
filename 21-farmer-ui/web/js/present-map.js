// Chapter 2: "How it all fits together". Clickable system map, detail panel, scenarios.
import { h, s, frag, badge, heading, reducedMotion } from './present-dom.js';
import { STATUS, isPlanned } from './present-status.js';
import { NODES, LINKS, DETAILS, SCENARIOS, isDashed } from './present-scenarios.js';

const STEP_MS = 3600;
let timer = null;
let playing = null; // { sc, i }
let els = null;

function chamberInside(g) {
  const chip = (x, y, t) => s('g', { class: 'chip' }, s('rect', { x, y, width: 80, height: 30, rx: 9 }), s('text', { x: x + 40, y: y + 20, 'text-anchor': 'middle' }, t));
  g.append(
    s('text', { class: 'in-label', x: 90, y: 218 }, 'Sensors'),
    chip(90, 224, 'Temp ×2'), chip(176, 224, 'Air RH'), chip(90, 260, 'CO₂'), chip(176, 260, 'Soil ×2'),
    s('text', { class: 'in-label', x: 90, y: 340 }, 'Relays'),
    chip(90, 348, 'Humidifier'), chip(176, 348, 'Fans'), chip(90, 384, 'Pump'), chip(176, 384, 'Cooler'),
    s('text', { class: 'in-note', x: 90, y: 448 }, 'loop never closed'),
  );
}

function nodeEl(id) {
  const n = NODES[id];
  const st = STATUS[n.status];
  const x = n.x - n.w / 2;
  const y = n.y - n.h / 2;
  const g = s('g', { class: `node node-${id} ${isDashed0(n.status) ? 'is-dashed' : ''}`, 'data-id': id, tabindex: '0', role: 'button', 'aria-label': `${n.title}: ${st.label}. Show details.` });
  g.append(s('rect', { class: 'node-box', x, y, width: n.w, height: n.h, rx: 18 }));
  if (id === 'chamber') {
    g.append(s('text', { class: 'node-title', x: n.x, y: y + 34, 'text-anchor': 'middle' }, n.title));
    g.append(s('text', { class: 'node-st', x: n.x, y: y + 58, 'text-anchor': 'middle' }, `${st.sym} ${n.sub}, parts on the bench`));
    chamberInside(g);
    return g;
  }
  const top = n.h < 80 ? n.y + 6 : n.y - 12;
  g.append(s('text', { class: 'node-title', x: n.x, y: top, 'text-anchor': 'middle' }, n.title));
  if (n.h >= 80) {
    g.append(s('text', { class: 'node-sub', x: n.x, y: n.y + 14, 'text-anchor': 'middle' }, n.sub));
    g.append(s('text', { class: `node-st ${st.cls}-t`, x: n.x, y: n.y + 40, 'text-anchor': 'middle' }, `${st.sym} ${st.label}`));
  } else {
    g.append(s('text', { class: `node-st ${st.cls}-t`, x: n.x, y: n.y + 28, 'text-anchor': 'middle' }, `${st.sym} ${st.label}`));
  }
  return g;
}

const isDashed0 = (status) => isPlanned(status);

function linkEl(id) {
  const l = LINKS[id];
  const dashed = isDashed(id);
  const g = s('g', { class: `link ${dashed ? 'is-dashed' : `is-${l.status}`}`, 'data-id': id });
  const path = s('path', { class: 'link-base', d: l.d, 'marker-end': `url(#arrow-${dashed ? 'off' : 'on'})` });
  g.append(path);
  if (!dashed) g.append(s('path', { class: 'link-flow', d: l.d }));
  g.append(s('title', {}, `${STATUS[l.status].label}${l.label ? `: ${l.label.replace('\n', ' ')}` : ''}`));
  return g;
}

function linkLabels(svg) {
  for (const [id, l] of Object.entries(LINKS)) {
    if (!l.label) continue;
    const p = svg.querySelector(`.link[data-id="${id}"] .link-base`);
    const len = p.getTotalLength();
    const a = p.getPointAtLength(len * 0.25);
    const b = p.getPointAtLength(len * 0.75);
    const m = p.getPointAtLength(len / 2);
    const vertical = Math.abs(b.y - a.y) > Math.abs(b.x - a.x);
    const lines = l.label.split('\n');
    const t = s('text', { class: `link-label ${isDashed(id) ? 'is-off' : ''}`, x: vertical ? m.x + 12 : m.x, y: vertical ? m.y - (lines.length - 1) * 9 + 5 : m.y - 12 - (lines.length - 1) * 18, 'text-anchor': vertical ? 'start' : 'middle' });
    lines.forEach((line, i) => t.append(s('tspan', { x: vertical ? m.x + 12 : m.x, dy: i ? 18 : 0 }, line)));
    svg.querySelector('.labels').append(t);
  }
}

function buildSvg() {
  const svg = s('svg', { class: 'map', viewBox: '0 0 1190 490', role: 'group', 'aria-label': 'System map. Each part is a button that opens its details.' });
  const marker = (id, d, cls) => s('marker', { id, viewBox: '0 0 10 10', refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' }, s('path', { d, class: cls }));
  svg.append(s('defs', {}, marker('arrow-on', 'M0 0 L10 5 L0 10 z', 'arrow-on'), marker('arrow-off', 'M1 1 L9 5 L1 9', 'arrow-off')));
  const links = s('g', { class: 'links' });
  Object.keys(LINKS).forEach((id) => links.append(linkEl(id)));
  const nodes = s('g', { class: 'nodes' });
  Object.keys(NODES).forEach((id) => nodes.append(nodeEl(id)));
  svg.append(nodes, links, s('g', { class: 'labels' }), s('g', { class: 'packets' }));
  return svg;
}

function detailHtml(id) {
  const n = NODES[id];
  const d = DETAILS[id];
  const list = (items, cls) => items.length ? `<ul class="${cls}">${items.map((x) => `<li>${x}</li>`).join('')}</ul>` : '';
  return `<p class="panel-kicker">Part of the system</p>
    <h2 class="panel-title">${n.title}</h2>
    <p class="panel-badges">${d.badges.map(([k, x]) => badge(k, x || '')).join(' ')}</p>
    <p>${d.what}</p>
    ${d.done.length ? '<h3 class="panel-h">Shown</h3>' : ''}${list(d.done, 'ticks')}
    <h3 class="panel-h">Not shown</h3>${list(d.not, 'crosses')}
    ${d.link ? '<p><a class="btn btn-quiet" href="./">Open the live app (demo data) ↗</a></p>' : ''}`;
}

function select(id) {
  stop();
  clearHighlight();
  els.svg.querySelectorAll('.node').forEach((g) => g.classList.toggle('is-on', g.dataset.id === id));
  els.panel.innerHTML = detailHtml(id);
}

function clearHighlight() {
  els.svg.querySelectorAll('.is-on, .is-lit, .is-cut').forEach((e) => e.classList.remove('is-on', 'is-lit', 'is-cut'));
  els.svg.querySelector('.packets').replaceChildren();
  els.svg.classList.remove('is-playing');
}

function pulse(id) {
  const p = els.svg.querySelector(`.link[data-id="${id}"] .link-base`);
  const len = p.getTotalLength();
  const dot = s('circle', { class: `packet ${isDashed(id) ? 'is-off' : ''}`, r: 9 });
  els.svg.querySelector('.packets').append(dot);
  const place = (t) => { const pt = p.getPointAtLength(len * t); dot.setAttribute('cx', pt.x); dot.setAttribute('cy', pt.y); };
  if (reducedMotion()) { place(1); return; }
  const t0 = performance.now();
  const tick = (now) => {
    const t = Math.min(1, (now - t0) / 1100);
    place(1 - (1 - t) ** 3);
    if (t < 1 && dot.isConnected) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

function showStep() {
  const { sc, i } = playing;
  const step = sc.steps[i];
  clearHighlight();
  els.svg.classList.add('is-playing');
  (step.nodes || []).forEach((id) => els.svg.querySelector(`.node[data-id="${id}"]`).classList.add('is-on'));
  (step.links || []).forEach((id) => els.svg.querySelector(`.link[data-id="${id}"]`).classList.add('is-lit'));
  (step.cut || []).forEach((id) => els.svg.querySelector(`.link[data-id="${id}"]`).classList.add('is-cut'));
  (step.pulse || []).forEach(pulse);
  const dots = sc.steps.map((_, j) => `<li class="${j === i ? 'is-on' : j < i ? 'is-past' : ''}"><button type="button" class="step-dot" data-j="${j}" aria-label="Step ${j + 1}"${j === i ? ' aria-current="step"' : ''}>${j + 1}</button></li>`).join('');
  els.panel.innerHTML = `<p class="panel-kicker">Scenario · step ${i + 1} of ${sc.steps.length}</p>
    <h2 class="panel-title">${sc.title}</h2>
    <p class="step-text" aria-live="polite">${step.text}</p>
    <ol class="step-dots">${dots}</ol>
    <div class="step-ctl">
      <button type="button" class="btn btn-quiet" data-act="prev" ${i === 0 ? 'disabled' : ''}>← Step</button>
      <button type="button" class="btn btn-quiet" data-act="toggle">${timer ? 'Pause' : 'Play'}</button>
      <button type="button" class="btn btn-primary" data-act="next">${i === sc.steps.length - 1 ? 'Done' : 'Step →'}</button>
    </div>`;
}

function stop() {
  clearTimeout(timer);
  timer = null;
  els?.root.querySelectorAll('.sc-btn').forEach((b) => b.setAttribute('aria-pressed', 'false'));
}

function schedule() {
  clearTimeout(timer);
  timer = setTimeout(() => {
    if (!playing) return;
    if (playing.i < playing.sc.steps.length - 1) { playing.i += 1; schedule(); showStep(); } else { timer = null; showStep(); }
  }, STEP_MS);
}

function play(sc, btn) {
  stop();
  btn.setAttribute('aria-pressed', 'true');
  playing = { sc, i: 0 };
  if (!reducedMotion()) schedule();
  showStep();
}

function onPanel(e) {
  const b = e.target.closest('button');
  if (!b || !playing) return;
  if (b.dataset.j) { clearTimeout(timer); timer = null; playing.i = Number(b.dataset.j); showStep(); return; }
  const act = b.dataset.act;
  if (act === 'toggle') { if (timer) { clearTimeout(timer); timer = null; } else schedule(); showStep(); }
  if (act === 'prev') { clearTimeout(timer); timer = null; playing.i -= 1; showStep(); }
  if (act === 'next') {
    clearTimeout(timer); timer = null;
    if (playing.i < playing.sc.steps.length - 1) { playing.i += 1; showStep(); } else { stop(); playing = null; clearHighlight(); els.panel.innerHTML = introHtml(); }
  }
  els.panel.querySelector(`[data-act="${act}"]`)?.focus();
}

const introHtml = () => `<p class="panel-kicker">Explore</p>
  <h2 class="panel-title">Click a part, or play a scenario</h2>
  <p>Solid lines are links that were tried somewhere: on the bench, on a laptop or on public photos. <b>Dashed lines are not built, not connected or only planned.</b></p>
  <ul class="legend">
    <li><svg viewBox="0 0 60 12" aria-hidden="true"><path d="M2 6 H58" class="lg lg-bench"/></svg> Bench tested on hardware</li>
    <li><svg viewBox="0 0 60 12" aria-hidden="true"><path d="M2 6 H58" class="lg lg-sim"/></svg> Tested on a laptop (demo or simulation)</li>
    <li><svg viewBox="0 0 60 12" aria-hidden="true"><path d="M2 6 H58" class="lg lg-public"/></svg> Scored on public photos</li>
    <li><svg viewBox="0 0 60 12" aria-hidden="true"><path d="M2 6 H58" class="lg lg-off"/></svg> Not built, not connected or planned</li>
  </ul>`;

export function renderMap(sec) {
  sec.append(frag(`${heading('system', 2, 'How it all fits together', 'One bay, two boards, a detector, a server and the farmer’s app. Each line says how far it was taken.')}
    <div class="map-tools" role="group" aria-label="Play a scenario"><span class="map-tools-l">Play a scenario:</span></div>
    <div class="map-layout"><div class="map-frame"></div><aside class="card panel map-panel" aria-live="polite"></aside></div>
    <div class="map-parts" role="group" aria-label="Parts of the system"></div>`));
  const svg = buildSvg();
  sec.querySelector('.map-frame').append(svg);
  const panel = sec.querySelector('.map-panel');
  els = { root: sec, svg, panel };
  panel.innerHTML = introHtml();
  const tools = sec.querySelector('.map-tools');
  SCENARIOS.forEach((sc) => {
    const b = h('button', { type: 'button', class: 'btn btn-chip sc-btn', 'aria-pressed': 'false' }, h('span', { 'aria-hidden': 'true', class: 'sc-play' }, '▶'), ` ${sc.title}`);
    b.addEventListener('click', () => play(sc, b));
    tools.append(b);
  });
  const parts = sec.querySelector('.map-parts');
  Object.entries(NODES).forEach(([id, n]) => parts.append(h('button', { type: 'button', class: 'btn btn-chip', onclick: () => select(id) }, n.title)));
  svg.addEventListener('click', (e) => { const g = e.target.closest('.node'); if (g) select(g.dataset.id); });
  svg.addEventListener('keydown', (e) => {
    const g = e.target.closest('.node');
    if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); e.stopPropagation(); select(g.dataset.id); }
  });
  panel.addEventListener('click', onPanel);
  requestAnimationFrame(() => linkLabels(svg));
}

export function leaveMap() {
  stop();
}
