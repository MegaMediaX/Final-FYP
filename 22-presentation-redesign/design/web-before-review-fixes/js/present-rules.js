// Chapter 4: control-rule playground. Thresholds from the firmware code (thesis Tables 7–9).
import { h, frag, badge, heading } from './present-dom.js';

const SLIDERS = [
  { id: 'temp', label: 'Air temperature', unit: '°C', min: 10, max: 35, step: 0.5, value: 22 },
  { id: 'rh', label: 'Relative humidity', unit: '%', min: 50, max: 100, step: 1, value: 88 },
  { id: 'co2', label: 'CO₂', unit: 'ppm', min: 400, max: 5000, step: 50, value: 900 },
  { id: 'soil', label: 'Soil moisture', unit: '%', min: 0, max: 100, step: 1, value: 70 },
];

const PRESETS = [
  ['Normal', { temp: 22, rh: 88, co2: 900, soil: 70 }],
  ['Dry air', { temp: 22, rh: 80, co2: 900, soil: 70 }],
  ['Someone breathes in', { temp: 24, rh: 100, co2: 5000, soil: 70 }],
  ['Warm room', { temp: 27, rh: 88, co2: 900, soil: 70 }],
  ['Probe pulled out', { temp: 22, rh: 88, co2: 900, soil: 0 }],
];

// Each rule returns { on, why, gap }. `prev` is the previous state: inside the gap the output holds.
const RULES = {
  fans: {
    name: 'Fans', rule: 'On: CO₂ above 1000 ppm or RH above 95 %. Off: CO₂ below 800 and RH below 90 %. At least 30 s between switches.',
    eval: (v, prev) => {
      if (v.co2 > 1000) return { on: true, why: `CO₂ ${v.co2} ppm is above 1000` };
      if (v.rh > 95) return { on: true, why: `RH ${v.rh} % is above 95` };
      if (v.co2 < 800 && v.rh < 90) return { on: false, why: 'CO₂ below 800 and RH below 90' };
      return { on: prev, gap: true, why: 'In the gap: keeps its last state' };
    },
  },
  humid: {
    name: 'Humidifier', rule: 'On: RH below 85 %. Off: RH at 90 % or more. At least 30 s between switches.',
    eval: (v, prev) => {
      if (v.rh < 85) return { on: true, why: `RH ${v.rh} % is below 85` };
      if (v.rh >= 90) return { on: false, why: `RH ${v.rh} % is 90 or more` };
      return { on: prev, gap: true, why: 'In the gap (85–90 %): keeps its last state' };
    },
  },
  cooler: {
    name: 'Cooler', rule: 'On: above 24 °C. Off: at 21 °C or less. At least 180 s between switches.',
    eval: (v, prev) => {
      if (v.temp > 24) return { on: true, why: `${v.temp} °C is above 24` };
      if (v.temp <= 21) return { on: false, why: `${v.temp} °C is 21 or less` };
      return { on: prev, gap: true, why: 'In the gap (21–24 °C): keeps its last state' };
    },
  },
  pump: {
    name: 'Pump', rule: 'Soil below 60 %: one 5 s pulse, then a 600 s lockout. At most 144 pulses a day.',
    eval: (v) => (v.soil < 60
      ? { on: true, pulse: true, why: `Soil ${v.soil} % is below 60: 5 s pulse, then wait 10 min` }
      : { on: false, why: `Soil ${v.soil} % is 60 or more` }),
  },
};

const ICONS = {
  fans: '<path d="M24 24 C24 12 34 10 36 16 C38 22 30 24 24 24 Z M24 24 C36 24 38 34 32 36 C26 38 24 30 24 24 Z M24 24 C24 36 14 38 12 32 C10 26 18 24 24 24 Z M24 24 C12 24 10 14 16 12 C22 10 24 18 24 24 Z" class="ic-fill"/><circle cx="24" cy="24" r="3" class="ic-dot"/>',
  humid: '<path d="M24 8 C30 18 34 23 34 29 A10 10 0 0 1 14 29 C14 23 18 18 24 8 Z" class="ic-fill"/>',
  cooler: '<path d="M24 6 V42 M9 15 L39 33 M9 33 L39 15 M18 8 L24 13 L30 8 M18 40 L24 35 L30 40" class="ic-line"/>',
  pump: '<path d="M12 20 H30 V14 H36 V30 H30 V26 H12 Z" class="ic-fill"/><path d="M33 34 C31 38 31 40 33 42 C35 40 35 38 33 34 Z" class="ic-fill"/>',
};

export function renderRules(sec) {
  sec.append(frag(`${heading('control', 4, 'The control rules: simple on/off with a gap', 'Move the sliders. The tiles show which output the firmware rules would switch on, and why.')}
    <div class="rules-layout">
      <div class="card play rules-in">
        <div class="play-head"><h2>Conditions in the box</h2>${badge('sim', 'logic only')}</div>
        <div class="presets" role="group" aria-label="Presets"></div>
        <div class="sliders"></div>
      </div>
      <div class="rules-out">
        <ul class="act-grid" aria-live="polite"></ul>
        <p class="note">Between the “on” and “off” values each output keeps its last state. This gap stops the relays from chattering. The board starts in AUTO; CO₂ is ignored for the first 180 s while the sensor warms up.</p>
        <p class="small">Thresholds read from the firmware code. Only the relays and the pump were tried on the bench; the fans, the humidifier and the cooler were never run as loads.</p>
      </div>
    </div>`));
  const state = Object.fromEntries(SLIDERS.map((x) => [x.id, x.value]));
  const last = { fans: false, humid: false, cooler: false, pump: false };
  const inputs = {};
  const box = sec.querySelector('.sliders');
  SLIDERS.forEach((x) => {
    const out = h('output', { class: 'sl-val' }, `${x.value} ${x.unit}`);
    const input = h('input', { type: 'range', min: x.min, max: x.max, step: x.step, value: x.value, 'aria-label': x.label });
    input.addEventListener('input', () => { state[x.id] = Number(input.value); out.textContent = `${input.value} ${x.unit}`; update(); });
    inputs[x.id] = { input, out, unit: x.unit };
    box.append(h('label', { class: 'slider' }, h('span', {}, x.label, out), input));
  });
  const presets = sec.querySelector('.presets');
  PRESETS.forEach(([name, v]) => presets.append(h('button', { type: 'button', class: 'btn btn-chip', onclick: () => {
    Object.entries(v).forEach(([k, val]) => { state[k] = val; inputs[k].input.value = val; inputs[k].out.textContent = `${val} ${inputs[k].unit}`; });
    update();
  } }, name)));
  const grid = sec.querySelector('.act-grid');
  const tiles = {};
  Object.entries(RULES).forEach(([id, r]) => {
    const li = h('li', { class: 'act' });
    li.innerHTML = `<svg viewBox="0 0 48 48" class="act-ic" aria-hidden="true">${ICONS[id]}</svg>
      <div class="act-body"><p class="act-name">${r.name}</p><p class="act-state"></p><p class="act-why"></p><p class="act-rule">${r.rule}</p></div>`;
    grid.append(li);
    tiles[id] = li;
  });
  function update() {
    Object.entries(RULES).forEach(([id, r]) => {
      const res = r.eval(state, last[id]);
      last[id] = res.on;
      const li = tiles[id];
      li.classList.toggle('is-on', res.on);
      li.classList.toggle('is-gap', Boolean(res.gap));
      li.dataset.kind = id;
      li.querySelector('.act-state').textContent = res.on ? (res.pulse ? '● PULSE' : '● ON') : '○ OFF';
      li.querySelector('.act-why').textContent = res.why;
    });
  }
  update();
}
