// Objectives and method (after the problem) and the conclusion (before next steps).
// Source: thesis sections 1.3 and 11.1.
import { frag, heading } from './present-dom.js';

const OBJECTIVES = [
  ['Derive measurable requirements', 'met', 'Done', 'Ten requirements, each traced. Two are still contested between the brief and the build.'],
  ['Build and bench-test the sensor board and each actuator', 'part', 'Partly', 'Sensors, relays and pump tried in single runs. Fans, humidifier and cooler not tested as loads.'],
  ['Closed-loop control with hysteresis and fail-safes', 'part', 'Partly', 'Written in the firmware and run on USB power; never run with its actuators.'],
  ['Detect mold on a laptop from RGB photographs', 'unmet', 'Not for the box', 'Passed on one controlled public set, failed on another. No photo from the box was scored.'],
  ['Log data and report status over read-only Wi-Fi', 'part', 'Partly', 'Tools and a specification tested on a laptop; not used with a real board.'],
  ['A multi-hour run of the complete system', 'none', 'Not done', 'The full box was never run as one system.'],
];
const MARK = { met: '✔', part: '◐', unmet: '✕', none: '–' };

const objective = ([goal, v, word, why]) => `<li class="obj v-${v}"><div><b>${goal}</b><p>${why}</p></div><span class="obj-v"><span aria-hidden="true">${MARK[v]}</span> ${word}</span></li>`;

export function renderObjectives(sec) {
  sec.append(frag(`${heading('objectives', 2, 'Aim, six objectives and the method', 'The aim: design, build and verify an automated growing box with mold warning on a laptop.')}
    <div class="split split-wide">
      <ol class="obj-list">${OBJECTIVES.map(([goal]) => `<li class="obj"><div><b>${goal}</b></div></li>`).join('')}</ol>
      <div class="card">
        <h2 class="sub-h">How the work was done</h2>
        <ol class="method">
          <li>Turn the design brief and hardware plan into requirements.</li>
          <li>Test each part alone on the bench.</li>
          <li>Check what cannot yet be run with models, simulation and demo data.</li>
          <li>Write the pass marks before scoring a detector, then score the locked test once.</li>
          <li>Label every result with how far it was taken, and keep the failures.</li>
        </ol>
        <p class="note">How each objective ended is on the conclusion screen.</p>
      </div>
    </div>`));
}

export function renderConclusion(sec) {
  sec.append(frag(`${heading('conclusion', 14, 'Conclusion', 'A design with tested parts and a proof of concept, not yet a working growing box.')}
    <div class="split split-wide">
      <ol class="obj-list">${OBJECTIVES.map(objective).join('')}</ol>
      <div class="card">
        <h2 class="sub-h">What was learned</h2>
        <ul class="ticks">
          <li>The cooling choice is the largest design risk: power, condensation and no heating.</li>
          <li>Small firmware faults, not hardware, are the likeliest cause of failure when left unattended.</li>
          <li>Computer-made tests cannot show that a detector works. On real photos the colour rules failed.</li>
        </ul>
        <p class="note">Decisive next steps: a multi-hour closed-loop run with every actuator, and one evaluation of the frozen detector on photos from the box camera labelled by a person. References are listed in the report.</p>
      </div>
    </div>`));
}
