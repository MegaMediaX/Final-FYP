// Chapter 7: IoT link, server, safety rules and the farmer app.
import { h, frag, badge, heading } from './present-dom.js';

const PATH = [
  { k: 'design', t: 'MQTT studied', v: 'A message-broker option was studied. Advice: no remote commands. Not built.' },
  { k: 'sim', t: 'Read-only status page on the board', v: 'Tested with a mock: 127 tests, 99 %.' },
  { k: 'sim', t: 'Signed HTTP every 2 s', v: 'The board calls the server every 2 s; each message is signed with HMAC-SHA256. Remote commands are off in the board sketch by default.' },
];

const COMMANDS = [
  ['cooler', 'Cooler on'],
  ['humid', 'Humidifier on'],
  ['pump', 'Pump pulse'],
  ['off', 'Anything off'],
];

// Refusal rules from the server API notes (§3, §6).
function judge(cmd, v) {
  if (cmd === 'off') return [true, '“Off” is never refused.'];
  if (cmd === 'cooler') {
    if (!v.hasTemp) return [false, 'No temperature reading: the cooler is forced off.'];
    if (v.temp < 18) return [false, `Refused: ${v.temp} °C is below 18 °C.`];
    return [true, 'Allowed, with at least 3 min off between runs.'];
  }
  if (cmd === 'humid') {
    if (!v.hasRh) return [false, 'No humidity reading: the humidifier is forced off.'];
    if (v.rh >= 98) return [false, `Refused: too wet at ${v.rh} % RH (98 % or more).`];
    return [true, 'Allowed.'];
  }
  if (v.soil >= 95) return [false, `Refused: soil is too wet at ${v.soil} % (95 % or more).`];
  if (v.pulse < 1 || v.pulse > 30) return [false, `Refused: a pulse must be 1 to 30 s, not ${v.pulse} s.`];
  return [true, 'Allowed, then 60 s before the next pulse, and at most 60 s of pumping an hour.'];
}

export function renderServer(sec) {
  sec.append(frag(`${heading('server', 7, 'The server and the farmer’s app', 'Written and demonstrated with made-up data. The real board has never talked to them.')}
    <div class="split">
      <div class="col">
        <h2 class="sub-h">How the link design moved</h2>
        <ol class="timeline">${PATH.map((p) => `<li>${badge(p.k)}<h3>${p.t}</h3><p>${p.v}</p></li>`).join('')}</ol>
        <ul class="facts facts-row">
          <li class="fact"><span class="fact-n">184</span><span class="fact-l">server tests pass on a laptop</span></li>
          <li class="fact"><span class="fact-n">0</span><span class="fact-l">runs of the new board sketch on an ESP32</span></li>
        </ul>
        <p class="note">The app is phone first, in English and Arabic, with tabs Now, Settings and Controls, and a “Check now” button for the mold check (never run with a real camera). Tested in a desktop browser with demo data, not on real phones; the Arabic was not reviewed by a speaker. The public demo has no sign-in and refuses equipment control.</p>
        <p><a class="btn btn-primary" href="./">Open the live app (demo data) ↗</a></p>
      </div>
      <div class="card play guard">
        <div class="play-head"><h2>Try it: would the board accept this command?</h2>${badge('sim', 'never run on a board')}</div>
        <div class="seg cmd-seg" role="group" aria-label="Command"></div>
        <div class="sliders guard-sliders"></div>
        <div class="checks"><label class="check"><input type="checkbox" id="g-notemp"> Temperature reading missing</label>
        <label class="check"><input type="checkbox" id="g-norh"> Humidity reading missing</label></div>
        <p class="verdict" aria-live="polite"></p>
        <p class="small">Assumes the board is in MANUAL with remote commands switched on (they are off by default). In the new sketch these limits are checked on the board itself, so a wrong command from the server cannot override them. MANUAL ends after at most 900 s, after 60 s without the server, or at reboot.</p>
      </div>
    </div>`));
  const v = { temp: 20, rh: 90, soil: 70, pulse: 5, hasTemp: true, hasRh: true };
  let cmd = 'cooler';
  const verdict = sec.querySelector('.verdict');
  const seg = sec.querySelector('.cmd-seg');
  const sliders = sec.querySelector('.guard-sliders');
  const defs = [['temp', 'Temperature', '°C', 10, 30, 0.5], ['rh', 'Humidity', '%', 60, 100, 1], ['soil', 'Soil moisture', '%', 0, 100, 1], ['pulse', 'Pulse length', 's', 0, 40, 1]];
  const rows = {};
  defs.forEach(([id, label, unit, min, max, step]) => {
    const out = h('output', { class: 'sl-val' }, `${v[id]} ${unit}`);
    const input = h('input', { type: 'range', min, max, step, value: v[id], 'aria-label': label });
    input.addEventListener('input', () => { v[id] = Number(input.value); out.textContent = `${input.value} ${unit}`; update(); });
    rows[id] = h('label', { class: 'slider' }, h('span', {}, label, out), input);
    sliders.append(rows[id]);
  });
  const buttons = COMMANDS.map(([id, label]) => {
    const b = h('button', { type: 'button', class: 'seg-btn', 'aria-pressed': String(id === cmd) }, label);
    b.addEventListener('click', () => { cmd = id; buttons.forEach((x) => x.setAttribute('aria-pressed', String(x === b))); update(); });
    seg.append(b);
    return b;
  });
  const checks = sec.querySelector('.checks');
  sec.querySelector('#g-notemp').addEventListener('change', (e) => { v.hasTemp = !e.target.checked; update(); });
  sec.querySelector('#g-norh').addEventListener('change', (e) => { v.hasRh = !e.target.checked; update(); });
  function update() {
    rows.pulse.hidden = cmd !== 'pump';
    rows.soil.hidden = cmd !== 'pump';
    rows.temp.hidden = cmd !== 'cooler';
    rows.rh.hidden = cmd !== 'humid';
    checks.querySelector('#g-notemp').parentElement.hidden = cmd !== 'cooler';
    checks.querySelector('#g-norh').parentElement.hidden = cmd !== 'humid';
    const [ok, why] = judge(cmd, v);
    verdict.className = `verdict ${ok ? 'is-ok' : 'is-no'}`;
    verdict.innerHTML = `<span class="verdict-word">${ok ? '✔ Accepted' : '✕ Refused'}</span> ${why}`;
  }
  update();
}
