// Chapter 8: the mold detection attempts as a clickable decision path with dead ends.
import { h, frag, badge, heading } from './present-dom.js';
import { SECOND_OPINION } from './present-status.js';

const STEPS = [
  {
    t: 'Colour rules v1', k: 'sim', out: ['dead', '✕ Dead end'],
    done: 'The image was split into 48 cells (1,200 sub-cells) and compared with a first “baseline” photo. Growth over time raises a warning.',
    got: 'On computer-made images, after tuning: precision 0.98, recall 0.73, cobweb recall 0.42, about 3.7 false alarms a week. On 291 public phone photos it fired on 67; cell AUC 0.64 against a stand-in label.',
    why: 'An adversarial review found 3 critical and 7 high problems: the baseline hides anything already there at the start, and fixed cells cut growing patches apart.',
  },
  {
    t: 'Colour rules v2 – v2.2', k: 'public', out: ['dead', '✕ Failed on real photos'],
    done: 'Colour correction with a reference card, rolling references, a green hue rule (80–200°) and white growth in mm² a day. Settings were tuned on computer-made images, then frozen. 338 tests; 97 % line coverage on the detector package.',
    got: 'Logic checks on computer-made images looked fine (green 18 of 18). On real public photos it could not tell mold from no mold: AUC 0.598, and only 8.1 % of mold photos flagged.',
    why: 'Colour alone did not separate mold from healthy. A trained network was then allowed, as a declared departure from requirement R6.',
  },
  {
    t: 'Trained network v3', k: 'public', out: ['dead', '✕ Failed on a new site'],
    done: '8 candidate networks, 5-fold cross-validation that keeps related photos together, pass marks written before the test set was scored once. All 8 scored AUC 0.9991–0.9999, so the pre-set tie rule picked the smallest: EfficientNet-B0.',
    got: 'Same site: AUC 1.000. New site (mushroom bags): AUC 0.625 with 82 % false alarms. Not passed.',
    why: 'A mistake seen in hindsight: scores per source did separate the candidates, and the warning was visible before the test, but the tie rule did not use it. 8 protocol deviations are documented.',
  },
  {
    t: 'Research step', k: 'public', out: ['turn', '↪ Change of approach'],
    done: 'Options for a detector on the box’s own camera were ranked. Recommended: learn from healthy photos only, with a memory of healthy patches.',
    got: 'A quick prototype on validation photos (bags): AUC 0.78 with 164 healthy photos, 0.70 with 50, 0.62 with 20. A memory from another camera: 0.38.',
    why: 'Healthy photos are easy to collect at the site; mold photos are not. One comparison claim was later withdrawn as not like-for-like.',
    dead: ['Fine-tune the network', 'Test-time augmentation', 'More public training data', 'Zero-shot CLIP', 'SAM2 segmentation', 'More colour tuning'],
  },
  {
    t: 'Healthy-only detector', k: 'public', out: ['mixed', '◐ Pass on one set, fail on another'],
    done: 'A frozen ResNet50 describes patches; a memory keeps 10 % of the healthy patches; the most unusual patch gives the score. No diseased photo is used to set it up. Pass rule written beforehand. Locked test on public photos.',
    got: 'Controlled cabin set: PASS (AUC 0.999). Mushroom bags: FAIL, it found only 19 % of the mold. Phone photos: inconclusive. Healthy time-lapse: 78 % false alarms.',
    why: 'It was chosen after the network’s test results had been seen, so it is not a blind test. Each site needs its own healthy photos.',
  },
  {
    t: 'Tuesday demo', k: 'planned', out: ['next', '◌ Planned'],
    done: `A live page with a heat map. Planned for Tuesday: run it with a live camera on the team’s own bay. A second opinion from ${SECOND_OPINION.model} is built into the demo code (${SECOND_OPINION.tag}).`,
    got: 'So far the demo has never been run with a real camera. It can show how the method works; it cannot measure accuracy.',
    why: 'A planned blind check was not run. The second opinion has made no real call yet.',
  },
];

export function renderPath(sec) {
  sec.append(frag(`${heading('mold-path', 8, 'Finding a mold detector: the path, with its dead ends', 'Five attempts in order, then the demo. Click a step to see what was done, what happened and why the next step followed.')}
    <ol class="path" role="list"></ol>
    <div class="deadends" aria-label="Options advised against"></div>
    <article class="card path-detail" aria-live="polite"></article>`));
  const path = sec.querySelector('.path');
  const detail = sec.querySelector('.path-detail');
  const dead = sec.querySelector('.deadends');
  const btns = STEPS.map((st, i) => {
    const b = h('button', { type: 'button', class: `stone o-${st.out[0]}`, 'aria-pressed': 'false' },
      h('span', { class: 'stone-n' }, String(i + 1)),
      h('span', { class: 'stone-t' }, st.t),
      h('span', { class: 'stone-o' }, st.out[1]));
    b.addEventListener('click', () => pick(i));
    path.append(h('li', {}, b));
    return b;
  });
  function pick(i) {
    const st = STEPS[i];
    btns.forEach((b, j) => b.setAttribute('aria-pressed', String(i === j)));
    detail.innerHTML = `<div class="path-head"><h2>${i + 1}. ${st.t}</h2>${badge(st.k)}</div>
      <div class="path-cols">
        <section><h3>What was done</h3><p>${st.done}</p></section>
        <section><h3>What happened</h3><p>${st.got}</p></section>
        <section><h3>${i === STEPS.length - 1 ? 'Still open' : 'Why the next step'}</h3><p>${st.why}</p></section>
      </div>`;
    dead.innerHTML = st.dead ? `<span class="dead-l">Advised against at this step:</span> ${st.dead.map((d) => `<span class="dead-chip"><span aria-hidden="true">✕</span> ${d}</span>`).join('')}` : '';
    dead.hidden = !st.dead;
  }
  pick(0);
}
