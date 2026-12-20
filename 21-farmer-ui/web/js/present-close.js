// Chapter 12 (limits: a claim checker) and chapter 13 (next steps and close).
import { h, frag, badge, heading } from './present-dom.js';
import { SECOND_OPINION } from './present-status.js';
import { chamberArt } from './present-intro.js';

const CLAIMS = [
  ['The box grows mushrooms by itself', 'untested', 'Not shown. The control loop was never closed with real loads, there was no multi-hour run, and the cooler was never powered.'],
  ['The detector finds mold in our box', 'untested', 'Not tested. No image from the box or its camera was ever scored. All results are on public photos.'],
  ['The detector works on any mushroom farm', 'public', 'No. It passed on one controlled cabin set and failed on mushroom bags. Each site needs its own healthy photos.'],
  ['The detector test was blind', 'public', 'No. The method was chosen after the earlier network’s results had been seen. Timestamps are self-asserted; there was no drift test, and no test on mushroom beds.'],
  ['The labels are right', 'public', 'Not certain. The phone-photo labels were made by AI, not by a person, and the time-lapse “healthy” label is assumed.'],
  ['The server and app run with the board', 'sim', 'No. They run with demo data. The new board sketch compiles but never ran on an ESP32.'],
  ['The sensors are accurate', 'bench', 'Not shown. Single bench runs, no reference instrument, no calibration. Two temperature probes differed by up to about 3 °C.'],
  ['The build is within budget', 'design', 'Unknown. The current build was never costed.'],
  ['The second opinion is accurate', SECOND_OPINION.status, `Unknown. ${SECOND_OPINION.note}`],
];

export function renderLimits(sec) {
  sec.append(frag(`${heading('limits', 12, 'Limits: what is not shown', 'Nothing here shows that the box grows mushrooms or that the camera finds mold in it. Click a claim to check it.')}
    <ul class="claims"></ul>
    <p class="note">Also open: cobweb on real beds and the growth-rate logic on a real time series are untested; the phone screen was not tried on real phones and its Arabic was not reviewed; the public web page has no sign-in.</p>`));
  const ul = sec.querySelector('.claims');
  CLAIMS.forEach(([claim, k, answer]) => {
    const li = h('li', { class: 'claim' });
    li.innerHTML = `<button type="button" class="claim-btn" aria-expanded="false"><span class="claim-q">“${claim}”</span><span class="claim-cta">Check <span aria-hidden="true">→</span></span></button>
      <div class="claim-a" hidden>${badge(k, k === SECOND_OPINION.status && claim.includes('second') ? SECOND_OPINION.tag : '')}<p>${answer}</p></div>`;
    const btn = li.querySelector('button');
    btn.addEventListener('click', () => {
      const open = btn.getAttribute('aria-expanded') !== 'true';
      btn.setAttribute('aria-expanded', String(open));
      li.classList.toggle('is-open', open);
      li.querySelector('.claim-a').hidden = !open;
      btn.querySelector('.claim-cta').innerHTML = open ? 'Hide' : 'Check <span aria-hidden="true">→</span>';
    });
    ul.append(li);
  });
  const all = h('button', { type: 'button', class: 'btn btn-quiet claims-all' }, 'Check them all');
  all.addEventListener('click', () => ul.querySelectorAll('.claim-btn[aria-expanded="false"]').forEach((b) => b.click()));
  ul.before(all);
}

const NEXT = [
  ['Close the control loop on the bench', 'with real loads, safely.'],
  ['Decide the design baseline', 'brief or current build, a heater and a drip tray, and cost it.'],
  ['Apply the firmware fixes', '01, 02, 08 and 04 first; add a float switch and hot-side fan monitoring.'],
  ['Calibrate the sensors', 'against a reference.'],
  ['Read-only Wi-Fi', 'only after six bench tests. Keep the real board off the server until the safety faults are fixed.'],
  ['Run a full 17-day cycle', 'and measure.'],
];

export function renderNext(sec, nav) {
  sec.append(frag(`${heading('next', 13, 'Next steps', 'Close the loop safely, fix the known firmware faults, then measure on the real box.')}
    <div class="split">
      <ol class="next-list">${NEXT.map(([a, b]) => `<li><b>${a}</b> ${b}</li>`).join('')}</ol>
      <div class="col">
        <div class="card demo-card">
          <div class="play-head"><h2>The live demo</h2>${badge('planned')}</div>
          <p>Planned: run the detector page with a live camera on the team’s own bay and show the heat map as it updates. It has never been run with a real camera so far.</p>
          <p>The app’s “Check now” button is built for the same path (camera laptop, server, app). It too has not been run with a real camera; the second opinion and the e-mail are switched off on the public site.</p>
          <p>The second opinion from ${SECOND_OPINION.model} is in the demo code (${SECOND_OPINION.tag}).</p>
          <p class="small">The demo shows how the method works. It cannot show accuracy, and it is not a test of the chamber.</p>
        </div>
        <div class="card thanks">
          <div class="thanks-art">${chamberArt('b')}</div>
          <div><h2 class="thanks-h">Thank you. Questions?</h2>
          <p class="small">The work of the team, with the assistance of outside help.</p>
          <p class="thanks-actions"></p></div>
        </div>
      </div>
    </div>`));
  const act = sec.querySelector('.thanks-actions');
  act.append(
    h('a', { class: 'btn btn-primary', href: './' }, 'Open the live app ↗'),
    h('button', { type: 'button', class: 'btn btn-quiet', onclick: () => nav.goId('system') }, 'Back to the system map'),
  );
}
