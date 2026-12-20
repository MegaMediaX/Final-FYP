// Title screen, chapter 1 (the problem) and chapter 3 (requirements).
import { h, frag, badge, heading, segmented } from './present-dom.js';

const mushroom = (x, y, r) => `
  <g class="mush" transform="translate(${x} ${y})">
    <path class="mush-stem" d="M${-r * 0.32} 0 L${-r * 0.26} ${-r * 0.9} L${r * 0.26} ${-r * 0.9} L${r * 0.32} 0 Z"/>
    <path class="mush-cap" d="M${-r} ${-r * 0.82} C${-r} ${-r * 1.75} ${r} ${-r * 1.75} ${r} ${-r * 0.82} Z"/>
    <path class="mush-gill" d="M${-r * 0.8} ${-r * 0.86} H${r * 0.8}"/>
  </g>`;

export const chamberArt = (k = 'a') => `
<svg class="cover-art" viewBox="0 0 640 460" role="img" aria-labelledby="cover-art-t-${k}">
  <title id="cover-art-t-${k}">Drawing of the growing box: a clear tub with a bed of casing soil, button mushrooms, air moving inside, a camera on the lid and threads of mycelium in the compost.</title>
  <defs>
    <linearGradient id="g-wall-${k}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" class="gs-wall-a"/><stop offset="1" class="gs-wall-b"/></linearGradient>
    <linearGradient id="g-soil-${k}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" class="gs-soil-a"/><stop offset="1" class="gs-soil-b"/></linearGradient>
  </defs>
  <ellipse class="shadow-ell" cx="320" cy="430" rx="260" ry="16"/>
  <rect class="box-wall" x="70" y="90" width="500" height="330" rx="26" fill="url(#g-wall-${k})"/>
  <rect class="box-lid" x="56" y="70" width="528" height="34" rx="14"/>
  <g class="cam-mount"><rect x="296" y="98" width="48" height="26" rx="7"/><circle cx="320" cy="111" r="7" class="cam-lens"/></g>
  <path class="cam-view" d="M300 126 L170 300 H470 L340 126 Z"/>
  <path class="flow" d="M110 190 C200 140 260 230 360 180 S520 170 540 210"/>
  <path class="flow flow-2" d="M110 236 C190 200 300 268 400 226 S510 220 540 250"/>
  <rect class="soil" x="88" y="300" width="464" height="100" rx="14" fill="url(#g-soil-${k})"/>
  <path class="casing" d="M88 312 C160 300 230 318 320 306 S470 300 552 312"/>
  <g class="threads">
    <path d="M130 360 C170 340 190 380 240 356 S310 370 350 350"/>
    <path d="M260 384 C300 360 360 392 400 366 S470 380 520 356"/>
    <path d="M150 386 C190 376 220 392 260 384"/>
    <path d="M380 340 C410 352 440 334 470 346"/>
  </g>
  ${mushroom(180, 308, 34)}${mushroom(262, 306, 24)}${mushroom(336, 309, 40)}${mushroom(430, 307, 28)}${mushroom(492, 309, 20)}
  <g class="sensor"><rect x="512" y="140" width="34" height="46" rx="8"/><circle cx="529" cy="158" r="5"/><path d="M520 174 H538"/></g>
  <path class="box-glint" d="M92 120 C92 108 100 104 112 104"/>
</svg>`;

export function renderCover(sec, nav) {
  sec.classList.add('cover');
  sec.append(frag(`
    <div class="cover-text">
      <p class="kicker">Final year project · interactive walkthrough</p>
      <h1 id="h-start" tabindex="-1">Design and proof of concept: a small box to grow mushrooms and watch for mold</h1>
      <p class="cover-lead">A mushroom growing chamber: sensors and relays, a control board, a camera, a mold detector, a server and a web app for the farmer. This is how the parts fit together, what was tested, and what was not.</p>
      <div class="cover-actions"></div>
      <p class="cover-credit">The work of the team, with the assistance of outside help.</p>
      <p class="cover-hint">Use <kbd>→</kbd> or <kbd>space</kbd> to move on, <kbd>←</kbd> to go back. Everything with a border can be clicked.</p>
    </div>
    <div class="cover-figure">${chamberArt()}</div>`));
  const actions = sec.querySelector('.cover-actions');
  actions.append(
    h('button', { type: 'button', class: 'btn btn-primary btn-big', onclick: () => nav.go(1) }, 'Start the walkthrough ', h('span', { 'aria-hidden': 'true' }, '→')),
    h('button', { type: 'button', class: 'btn btn-quiet btn-big', onclick: () => nav.goId('system') }, 'Jump to the system map'),
  );
}

/* ---------- Chapter 1: the problem ---------- */

const MOLD_STAGES = [
  { d: 0, text: 'Day 0. A healthy bed. Nothing to see.' },
  { d: 1, text: 'Green mold starts as white threads. To a colour rule it looks like healthy mycelium.' },
  { d: 2, text: 'Still white. The patch grows, but its colour does not change yet.' },
  { d: 3, text: 'Around day 3 to 5 the mold makes spores and turns green. Only now does a colour rule see it.' },
  { d: 4, text: 'Green and spreading. A warning based on colour comes days late.' },
  { d: 5, text: 'By now the spores spread to the rest of the crop.' },
];

function bedArt() {
  return `<svg class="bed-art" viewBox="0 0 520 260" role="img" aria-labelledby="bed-t">
    <title id="bed-t">Drawing of a casing bed with mushrooms and a patch of mold that grows and changes colour as the day slider moves.</title>
    <rect class="bed-soil" x="10" y="120" width="500" height="130" rx="16"/>
    <path class="casing" d="M10 136 C120 124 240 142 360 130 S470 128 510 136"/>
    ${mushroom(80, 140, 30)}${mushroom(150, 136, 20)}${mushroom(420, 140, 34)}${mushroom(480, 138, 18)}
    <g class="mold" id="bed-mold">
      <ellipse class="mold-patch" cx="290" cy="186" rx="80" ry="34"/>
      <g class="mold-threads"><path d="M220 186 C250 170 270 200 300 180 S350 196 366 182"/><path d="M236 200 C262 190 300 210 340 196"/><path d="M250 172 C270 164 296 176 320 168"/></g>
      <g class="mold-spores"><circle cx="262" cy="184" r="5"/><circle cx="290" cy="176" r="6"/><circle cx="318" cy="192" r="5"/><circle cx="280" cy="200" r="4"/><circle cx="340" cy="184" r="4"/><circle cx="244" cy="194" r="4"/></g>
    </g>
    <g class="cobweb" id="bed-cobweb"><ellipse cx="290" cy="186" rx="78" ry="32"/><path d="M220 186 C260 160 320 210 360 180 M232 170 C270 200 320 160 352 200"/></g>
  </svg>`;
}

export function renderProblem(sec) {
  sec.append(frag(`
    ${heading('problem', 1, 'Grow button mushrooms in a small, cheap box, and warn the farmer early if mold appears', 'A design and a proof of concept, not a finished product.')}
    <div class="split">
      <div class="col">
        <div class="facts">
          <div class="fact"><span class="fact-n">80 L</span><span class="fact-l">clear tub, 680 × 465 × 360 mm</span></div>
          <div class="fact"><span class="fact-n">≈ 17</span><span class="fact-l">days in one growing cycle</span></div>
          <div class="fact"><span class="fact-n">400 $</span><span class="fact-l">budget cap (USD)</span></div>
          <div class="fact"><span class="fact-n">1 bay</span><span class="fact-l">one growing bay, harvested by hand</span></div>
        </div>
        <p>The crop is the button mushroom, <i>Agaricus bisporus</i>. The box should hold temperature, humidity, CO₂ and soil moisture by itself, and a camera should warn about mold.</p>
        <p class="note">Why mold is hard: green mold (<i>Trichoderma aggressivum</i>) is white at first and turns green only when it makes spores, about 3 to 5 days later. Cobweb (<i>Cladobotryum</i>) is white growth on a white crop.</p>
      </div>
      <figure class="card play">
        <div class="play-head"><h2>Try it: why colour is not enough</h2>${badge('design', 'drawing')}</div>
        <div class="bed-wrap">${bedArt()}</div>
        <div class="play-controls">
          <label class="slider"><span>Day <output id="bed-day">0</output></span><input type="range" id="bed-range" min="0" max="5" step="1" value="0"></label>
          <div class="seg-slot"></div>
        </div>
        <figcaption id="bed-text" aria-live="polite">${MOLD_STAGES[0].text}</figcaption>
      </figure>
    </div>`));
  const range = sec.querySelector('#bed-range');
  const out = sec.querySelector('#bed-day');
  const cap = sec.querySelector('#bed-text');
  const fig = sec.querySelector('.bed-art');
  let kind = 'green';
  const update = () => {
    const d = Number(range.value);
    out.textContent = d;
    fig.dataset.day = d;
    fig.dataset.kind = kind;
    cap.textContent = kind === 'green' ? MOLD_STAGES[d].text
      : d === 0 ? 'Day 0. A healthy bed.' : 'Cobweb: white growth on a white crop. There is no colour change to wait for, so a colour rule struggles on every day.';
  };
  sec.querySelector('.seg-slot').append(segmented('Kind of mold', [['green', 'Green mold'], ['cobweb', 'Cobweb']], 'green', (v) => { kind = v; update(); }));
  range.addEventListener('input', update);
  update();
}

/* ---------- Chapter 3: requirements ---------- */

const REQS = [
  ['R1', 'Air temperature 18 to 25 °C', 'not'],
  ['R2', 'Relative humidity 85 to 90 %', 'not'],
  ['R3', 'CO₂ below 1000 ppm', 'not'],
  ['R4', 'Pump pulses when soil is below 60 %', 'part'],
  ['R5', 'Works offline', 'not'],
  ['R6', 'Mold warning from colour grid cells, no trained network, advisory only', 'unmet'],
  ['R7', 'Data logging', 'part'],
  ['R8', 'Wi-Fi', 'none'],
  ['R9', 'Budget', 'not'],
  ['R10', 'Safety', 'part'],
];
const VERDICT = { not: ['Not shown', '○'], part: ['Partly shown', '◐'], unmet: ['Not met for the box', '✕'], none: ['Not implemented', '–'] };

export function renderRequirements(sec) {
  sec.append(frag(`
    ${heading('requirements', 3, 'Ten requirements. Most are still “not shown”', 'The full box was never run as one system, so most targets could not be shown. These are the thesis verdicts.')}
    <div class="split split-wide">
      <div class="col">
        <div class="seg-slot"></div>
        <ul class="req-grid" id="req-grid"></ul>
      </div>
      <div class="card brief">
        <div class="play-head"><h2>The plan changed</h2>${badge('design')}</div>
        <div class="seg-slot2"></div>
        <div id="brief-body" aria-live="polite"></div>
        <p class="note">Who changed the plan, and why, was not recorded. The thesis keeps it as an open decision.</p>
      </div>
    </div>`));
  const grid = sec.querySelector('#req-grid');
  REQS.forEach(([id, text, v]) => grid.append(frag(`<li class="req v-${v}" data-v="${v}"><span class="req-id">${id}</span><span class="req-text">${text}</span><span class="req-v"><span aria-hidden="true">${VERDICT[v][1]}</span> ${VERDICT[v][0]}</span></li>`)));
  const filter = (v) => grid.querySelectorAll('.req').forEach((li) => li.classList.toggle('is-dim', v !== 'all' && li.dataset.v !== v));
  sec.querySelector('.seg-slot').append(segmented('Show requirements', [['all', 'All 10'], ['not', 'Not shown'], ['part', 'Partly'], ['unmet', 'Not met'], ['none', 'Not built']], 'all', filter));
  const body = sec.querySelector('#brief-body');
  const views = {
    brief: `<p>A design brief of 4 December proposed:</p>
      <ul class="ticks"><li>one ESP32 board and a Wi-Fi camera</li><li>a PTC heater, no Peltier cooler</li><li>separate targets for each growing stage</li></ul>
      <table class="mini"><thead><tr><th>Stage</th><th>Temp °C</th><th>RH %</th><th>CO₂ ppm</th></tr></thead><tbody>
      <tr><td>Case, days 0–7</td><td>24–25</td><td>90–95</td><td>5000–15000</td></tr>
      <tr><td>Pinning, 7–10</td><td>16–18</td><td>85–95</td><td>&lt; 1000</td></tr>
      <tr><td>Fruiting, 10–17</td><td>16–22</td><td>85–92</td><td>800–1500</td></tr></tbody></table>
      <p class="small">Not implemented.</p>`,
    build: `<p>The current build:</p>
      <ul class="ticks"><li>two boards: a sensor and relay board, and a camera board</li><li>a Peltier cooler, and no heater, so 18 °C cannot be held in a cold room</li><li>one target range for the whole cycle</li></ul>`,
  };
  const pick = (v) => { body.innerHTML = views[v]; };
  sec.querySelector('.seg-slot2').append(segmented('Compare designs', [['brief', 'Design brief'], ['build', 'Current build']], 'build', pick));
  pick('build');
}
