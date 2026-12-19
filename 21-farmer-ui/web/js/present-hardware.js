// Chapter 5 (bench tests) and chapter 6 (firmware check).
import { h, frag, badge, heading, segmented, reducedMotion } from './present-dom.js';

const BENCH = [
  { k: 'bench', t: 'Temperature probes', v: 'Pairs read 16.19 / 15.81, 21.38 / 18.25 and 20.06 / 17.88 °C: up to about 3 °C apart.' },
  { k: 'bench', t: 'Air humidity sensor', v: 'Room 20.2–20.3 °C at 57.8–58.3 % RH. A breath gave 28.3 °C and 100 %.' },
  { k: 'bench', t: 'CO₂ sensor', v: 'Warm-up 1232 → 998 ppm. A breath hits the 5000 ppm full scale, then 4295 → 1183 in about 3 min.' },
  { k: 'bench', t: 'Relays', v: 'Click test passed on 11 Dec.' },
  { k: 'bench', t: 'Pump', v: 'Passed on 15 Dec, on a separate 5 V supply and without its 2 A fuse.' },
  { k: 'bench', t: 'AUTO mode on USB', v: '16 Dec: the humidifier relay switched on at 66 % RH. No humidifier was wired; one probe had a loose wire.' },
  { k: 'bench', t: 'Camera self-test', v: '7 Dec: 3 of 3 captures, about 11 KB and 8 KB, with a green tint.' },
  { k: 'calc', t: 'Cooling kit', v: '“240 W” kit of 4 × TEC1-12705 with 5 cm foam insulation and a cold-side fan. Draw 15.6 A, 187 W, about 63 W of cooling at 25 °C.' },
  { k: 'calc', t: 'Heat gain', v: '25 W at 25 °C and 32 W at 18 °C through 5 cm insulation. Pull-down about 107 min (118 min with 2 cm).' },
  { k: 'calc', t: 'Condensation', v: 'The cold fins are below the dew point at every target, so water will condense: a drip tray is needed.' },
  { k: 'calc', t: 'Battery', v: 'A 7 Ah battery would run the cooler for 25–27 min if fully drained (12–13 min at 50 %).' },
  { k: 'untested', t: 'Fans and humidifier', v: 'Never run as loads.' },
  { k: 'untested', t: 'Cooler', v: 'Never powered.' },
  { k: 'untested', t: 'Long run', v: 'No multi-hour run, no pull-down test, no CO₂ zero calibration.' },
  { k: 'untested', t: 'Heater', v: 'There is none, so 18 °C cannot be held in a cold room.' },
];

export function renderBench(sec) {
  sec.append(frag(`${heading('bench', 5, 'What was tried on the bench, and what was only calculated', 'Single runs with no reference instrument. Sort the cards by how far each part got.')}
    <div class="seg-slot"></div>
    <ul class="bench-grid"></ul>`));
  const grid = sec.querySelector('.bench-grid');
  BENCH.forEach((b) => grid.append(frag(`<li class="bench-card k-${b.k}" data-k="${b.k}">${badge(b.k)}<h2>${b.t}</h2><p>${b.v}</p></li>`)));
  const pick = (v) => grid.querySelectorAll('.bench-card').forEach((c) => { c.hidden = v !== 'all' && c.dataset.k !== v; });
  sec.querySelector('.seg-slot').append(segmented('Show', [['all', 'Everything'], ['bench', '● Bench tested'], ['calc', '∑ Calculated'], ['untested', '✕ Never done']], 'all', pick));
}

/* ---------- Chapter 6 ---------- */

const PIPE = [
  { n: '85', l: 'tests', t: 'A behaviour model', v: 'The controller logic was copied into a Python behaviour model: 85 tests, 99.8 % line coverage.' },
  { n: '12', l: 'findings', t: 'Faults found', v: '12 findings and 13 patch files (each fix alone, plus all together). The patched model passes 200 tests at 99.7 %. 11 mismatches between documents and code.' },
  { n: '18', l: 'sketches', t: 'Compiled', v: '19 Dec: all 18 sketches compiled on two ESP32 core versions (2.0.17 and 4.0.0). The combined fixes compile too.' },
  { n: '94/99', l: 'checks', t: 'Simulated on a PC', v: 'The sensor board sketch ran in a host simulation: 13 scenarios, 99 checks, 94 passed and 5 failed (4 bugs).' },
];

const RISKS = [
  ['A stray serial line', 'puts the board in MANUAL with no time limit.'],
  ['After every reset', 'the pump gives a pulse.'],
  ['A dry or unplugged soil probe', 'makes the pump water every 10 minutes, for ever.'],
  ['About 2 s after boot', 'the cooler starts.'],
];

const HOURS = 6;
const PULSES = 36;
let probeTimer = null;

export function renderFirmware(sec) {
  sec.append(frag(`${heading('firmware', 6, 'Checking the firmware before it touches the box', 'The firmware was checked against a behaviour model and a simulation. Fixes were compiled and simulated on a PC, not loaded onto the board.')}
    <div class="split">
      <div class="col">
        <ol class="pipe" role="list"></ol>
        <div class="card pipe-detail" aria-live="polite"></div>
        <h2 class="sub-h">Top four risks</h2>
        <ol class="risks">${RISKS.map(([a, b]) => `<li><b>${a}</b> ${b}</li>`).join('')}</ol>
      </div>
      <figure class="card play probe">
        <div class="play-head"><h2>Replay: a soil probe is pulled out</h2>${badge('sim')}</div>
        <svg class="probe-svg" viewBox="0 0 600 190" role="img" aria-labelledby="probe-t"><title id="probe-t">Timeline of six hours. With the probe out, the pump pulses every ten minutes.</title>
          <line x1="20" y1="120" x2="580" y2="120" class="axis"/>
          <g class="probe-ticks"></g><g class="probe-pulses"></g>
          <rect class="probe-cursor" x="20" y="40" width="2" height="90"/>
        </svg>
        <div class="probe-stats"><div class="fact"><span class="fact-n" id="probe-n">0</span><span class="fact-l">pump pulses</span></div><div class="fact"><span class="fact-n" id="probe-s">0 s</span><span class="fact-l">of pumping</span></div><div class="fact"><span class="fact-n" id="probe-h">0 h</span><span class="fact-l">elapsed</span></div></div>
        <div class="play-controls"><button type="button" class="btn btn-primary" id="probe-play">▶ Replay 6 hours</button></div>
        <figcaption>Simulation result: 36 pulses and 180 s of pumping in 6 hours. Proposed fixes, ranked: 01, 02, 08, 04. Each fix has a trade-off; for example a reset loop would silently stop cooling and watering.</figcaption>
      </figure>
    </div>`));
  const pipe = sec.querySelector('.pipe');
  const detail = sec.querySelector('.pipe-detail');
  const btns = PIPE.map((p, i) => {
    const b = h('button', { type: 'button', class: 'pipe-step', 'aria-pressed': 'false' }, h('span', { class: 'pipe-n' }, p.n), h('span', { class: 'pipe-l' }, p.l), h('span', { class: 'pipe-t' }, p.t));
    b.addEventListener('click', () => pickPipe(i));
    pipe.append(h('li', {}, b));
    return b;
  });
  function pickPipe(i) {
    btns.forEach((b, j) => b.setAttribute('aria-pressed', String(i === j)));
    detail.innerHTML = `<h3>${i + 1}. ${PIPE[i].t}</h3><p>${PIPE[i].v}</p>`;
  }
  pickPipe(0);
  const ticks = sec.querySelector('.probe-ticks');
  for (let hr = 0; hr <= HOURS; hr += 1) {
    const x = 20 + (560 * hr) / HOURS;
    ticks.insertAdjacentHTML('beforeend', `<line x1="${x}" y1="120" x2="${x}" y2="128" class="axis"/><text x="${x}" y="150" text-anchor="middle" class="tick">${hr} h</text>`);
  }
  sec.querySelector('#probe-play').addEventListener('click', () => replay(sec));
}

function replay(sec) {
  clearInterval(probeTimer);
  const svg = sec.querySelector('.probe-svg');
  const g = svg.querySelector('.probe-pulses');
  const cursor = svg.querySelector('.probe-cursor');
  g.replaceChildren();
  const n = sec.querySelector('#probe-n');
  const secs = sec.querySelector('#probe-s');
  const hrs = sec.querySelector('#probe-h');
  let k = 0;
  const draw = () => {
    k += 1;
    const x = 20 + (560 * (k - 0.5)) / PULSES;
    g.insertAdjacentHTML('beforeend', `<rect x="${x - 4}" y="60" width="8" height="60" rx="3" class="pulse-bar"/>`);
    cursor.setAttribute('x', 20 + (560 * k) / PULSES);
    n.textContent = k;
    secs.textContent = `${k * 5} s`;
    hrs.textContent = `${((k * HOURS) / PULSES).toFixed(1)} h`;
  };
  if (reducedMotion()) { while (k < PULSES) draw(); return; }
  probeTimer = setInterval(() => { draw(); if (k >= PULSES) clearInterval(probeTimer); }, 110);
}

export function leaveFirmware() {
  clearInterval(probeTimer);
}
