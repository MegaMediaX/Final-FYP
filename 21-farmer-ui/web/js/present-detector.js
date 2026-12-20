// Chapter 9: animated walk through the healthy-only detector, plus the second opinion step.
import { h, frag, badge, heading, segmented, reducedMotion } from './present-dom.js';
import { SECOND_OPINION } from './present-status.js';

const GAP = 180;
const CX = (i) => 90 + i * GAP;
const STEP_MS = 3400;
let timer = null;

const STEPS = [
  { t: 'Photo', text: 'Take a photo of the bed. The detector needs healthy photos from the same place, camera and light.' },
  { t: 'Patches', text: 'The photo (256 × 256 pixels) is cut into small patches.' },
  { t: 'Features', text: 'A ResNet50 network, already trained on everyday images and not retrained, turns each patch into a list of numbers.' },
  { t: 'Memory', text: 'The memory holds patch features from healthy photos only; 10 % are kept as the reference. No diseased photo is ever used to set it up.' },
  { t: 'Distance', text: 'Each new patch is matched to its closest healthy patch. The most unusual patch gives the photo its score. The distances can be drawn as a heat map.' },
  { t: 'The line', text: 'The line is set from other healthy photos, not in the memory, for about 5 % false alarms. The live demo waits for 3 photos in a row before raising the alarm. “Check now” in the app scores a single photo.' },
  { t: 'Second opinion', text: `Only when a photo is flagged: the photo and ${SECOND_OPINION.refs} labelled example photos go to ${SECOND_OPINION.model}, which answers MOLD, NOT MOLD or UNSURE with a short reason. The local flag stands either way. Planned: ${SECOND_OPINION.tag}.` },
];

const bed = (cx, grid) => {
  const x = cx - 70;
  let g = `<rect class="ph" x="${x}" y="50" width="140" height="140" rx="12"/>
    <circle class="ph-cap" cx="${x + 38}" cy="88" r="20"/><circle class="ph-cap" cx="${x + 100}" cy="76" r="15"/><circle class="ph-cap" cx="${x + 92}" cy="146" r="22"/><circle class="ph-cap" cx="${x + 34}" cy="154" r="11"/>
    <ellipse class="ph-mold" cx="${x + 52}" cy="122" rx="20" ry="14"/>`;
  if (grid) {
    for (let i = 1; i < 4; i += 1) g += `<path class="ph-grid" d="M${x + i * 35} 50 V190 M${x} ${50 + i * 35} H${x + 140}"/>`;
    g += `<rect class="ph-heat" x="${x + 35}" y="${50 + 70}" width="35" height="35"/>`;
    g += `<rect class="ph-scan" x="${x}" y="50" width="35" height="35"/>`;
  }
  return g;
};

const cloud = (cx) => {
  const pts = [[-40, -20], [-22, -34], [-6, -12], [12, -30], [26, -8], [-30, 4], [-12, 14], [8, 6], [30, 18], [-20, 30], [2, 32], [20, 36], [-44, 20], [40, -24]];
  return pts.map(([dx, dy]) => `<circle class="mem-dot" cx="${cx + dx}" cy="${120 + dy}" r="6"/>`).join('');
};

function art() {
  let s = `<svg class="det" viewBox="0 0 1260 300" role="img" aria-labelledby="det-t"><title id="det-t">Illustration of the detector pipeline: photo, patches, features, memory of healthy patches, distance, the alarm line and the second opinion.</title>`;
  for (let i = 0; i < 6; i += 1) s += `<path class="det-arrow" d="M${CX(i) + 78} 120 H${CX(i + 1) - 78}"/>`;
  s += `<g class="det-st" data-i="0">${bed(CX(0), false)}</g>`;
  s += `<g class="det-st" data-i="1">${bed(CX(1), true)}</g>`;
  const fx = CX(2);
  s += `<g class="det-st" data-i="2"><rect class="ph" x="${fx - 70}" y="96" width="44" height="44" rx="6"/><path class="det-arrow thin" d="M${fx - 20} 118 H${fx + 4}"/>
    ${[34, 58, 20, 46, 64, 28, 52, 40].map((w, k) => `<rect class="feat" x="${fx + 12}" y="${62 + k * 14}" width="${w}" height="9" rx="3"/>`).join('')}</g>`;
  s += `<g class="det-st" data-i="3"><ellipse class="mem-ring" cx="${CX(3)}" cy="120" rx="66" ry="56"/>${cloud(CX(3))}</g>`;
  const dx = CX(4);
  s += `<g class="det-st" data-i="4">${cloud(dx).replaceAll('mem-dot', 'mem-dot faint')}
    <path class="dist-line" d="M${dx + 8} 126 L${dx + 8} 126"/><circle class="new-dot" cx="${dx + 8}" cy="126" r="8"/></g>`;
  const tx = CX(5);
  s += `<g class="det-st" data-i="5"><path class="axis" d="M${tx - 78} 170 H${tx + 78}"/>
    ${[12, 30, 52, 44, 26, 12, 5].map((v, k) => `<rect class="hist" x="${tx - 74 + k * 14}" y="${170 - v * 1.6}" width="12" height="${v * 1.6}" rx="2"/>`).join('')}
    <path class="th-line" d="M${tx + 30} 60 V180"/><text class="tiny" x="${tx + 30}" y="52" text-anchor="middle">line</text>
    <path class="score-mark" d="M0 0 l-9 -16 h18 z"/></g>`;
  const ox = CX(6);
  s += `<g class="det-st det-so" data-i="6"><rect class="so-box" x="${ox - 72}" y="62" width="144" height="116" rx="16"/>
    <text class="so-q" x="${ox}" y="112" text-anchor="middle">?</text><text class="tiny" x="${ox}" y="150" text-anchor="middle">mold · not mold</text><text class="tiny" x="${ox}" y="168" text-anchor="middle">· unsure</text></g>`;
  STEPS.forEach((st, i) => { s += `<text class="det-label" data-i="${i}" x="${CX(i)}" y="236" text-anchor="middle">${i + 1}. ${st.t}</text>`; });
  s += `<text class="det-label so-tag" x="${CX(6)}" y="264" text-anchor="middle">planned</text></svg>`;
  return s;
}

export function renderDetector(sec) {
  sec.append(frag(`${heading('detector', 9, 'How the healthy-only detector works', 'It learns what healthy looks like, then flags anything unusual. It does not name a disease.')}
    <div class="det-tools">
      <div class="seg-slot"></div>
      <div class="det-ctl"><button type="button" class="btn btn-quiet" data-a="prev">← Step</button><button type="button" class="btn btn-primary" data-a="play">▶ Play</button><button type="button" class="btn btn-quiet" data-a="next">Step →</button></div>
    </div>
    <figure class="card det-fig">
      <div class="det-frame">${art()}</div>
      <ol class="det-steps" role="list"></ol>
      <figcaption><span class="det-text" aria-live="polite"></span> <span class="det-result" aria-live="polite"></span></figcaption>
      <p class="small illus">Illustration: drawn, not a real photo and not a real score.</p>
    </figure>
    <div class="det-so-card card" hidden></div>
    <p class="dashed-note"><span class="dash-sample" aria-hidden="true"></span> Not run for real: “Check now” in the app is built to reach the detector, but no camera has been connected and the camera timer does not start it.</p>`));
  const fig = sec.querySelector('.det-fig');
  const svg = sec.querySelector('.det');
  const list = sec.querySelector('.det-steps');
  const text = sec.querySelector('.det-text');
  const result = sec.querySelector('.det-result');
  const soCard = sec.querySelector('.det-so-card');
  const playBtn = sec.querySelector('[data-a="play"]');
  let i = 0;
  let mode = 'healthy';
  const dots = STEPS.map((st, k) => {
    const b = h('button', { type: 'button', class: 'det-dot', 'aria-label': `Step ${k + 1}: ${st.t}` }, String(k + 1));
    b.addEventListener('click', () => { pause(); go(k); });
    list.append(h('li', {}, b));
    return b;
  });
  const narrow = window.matchMedia('(max-width: 760px)');
  function go(k) {
    i = k;
    fig.dataset.step = i;
    fig.dataset.mode = mode;
    svg.querySelectorAll('.det-st, .det-label').forEach((g) => g.classList.toggle('is-on', Number(g.dataset.i) === i));
    svg.querySelectorAll('.det-st').forEach((g) => g.classList.toggle('is-past', Number(g.dataset.i) < i));
    dots.forEach((b, j) => { b.classList.toggle('is-on', j === i); if (j === i) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
    svg.setAttribute('viewBox', narrow.matches ? `${CX(i) - 110} 30 220 250` : '0 0 1260 300');
    placeScore();
    text.textContent = STEPS[i].text;
    const flagged = mode === 'mold';
    result.textContent = i < 4 ? '' : flagged ? (i === 6 ? '' : 'Result: above the line → flagged, go and look.') : (i === 6 ? 'This photo was not flagged, so no second opinion is asked for.' : 'Result: below the line → looks like the healthy photos.');
    soCard.hidden = !(i === 6 && flagged);
    if (!soCard.hidden) requestAnimationFrame(() => soCard.scrollIntoView({ block: 'nearest', behavior: reducedMotion() ? 'auto' : 'smooth' }));
  }
  function placeScore() {
    const dx = CX(4);
    const far = mode === 'mold';
    const end = far ? [dx + 64, 64] : [dx + 16, 106];
    svg.querySelector('.new-dot').setAttribute('cx', end[0]);
    svg.querySelector('.new-dot').setAttribute('cy', end[1]);
    svg.querySelector('.dist-line').setAttribute('d', `M${dx + 8} ${far ? 98 : 110} L${end[0]} ${end[1]}`);
    const tx = CX(5) + (far ? 58 : -14);
    svg.querySelector('.score-mark').setAttribute('transform', `translate(${tx} 196) rotate(180)`);
  }
  function pause() { clearInterval(timer); timer = null; playBtn.textContent = '▶ Play'; }
  sec.querySelector('.det-ctl').addEventListener('click', (e) => {
    const a = e.target.closest('button')?.dataset.a;
    if (a === 'prev') { pause(); go(Math.max(0, i - 1)); }
    if (a === 'next') { pause(); go(Math.min(STEPS.length - 1, i + 1)); }
    if (a === 'play') {
      if (timer) { pause(); return; }
      if (reducedMotion()) { go(Math.min(STEPS.length - 1, i + 1)); return; }
      if (i === STEPS.length - 1) go(0);
      playBtn.textContent = '❚❚ Pause';
      timer = setInterval(() => { if (i >= STEPS.length - 1) pause(); else go(i + 1); }, STEP_MS);
    }
  });
  sec.querySelector('.seg-slot').append(segmented('Photo to test', [['healthy', 'A healthy bed'], ['mold', 'A bed with an unusual patch']], mode, (v) => { mode = v; go(i); }));
  soCard.innerHTML = `<div class="play-head"><h2>How the demo page shows a second opinion</h2>${badge(SECOND_OPINION.status, SECOND_OPINION.tag)}</div>
    <p class="illus-tag">Illustration of the layout only. Not a real result: no real call has been made.</p>
    <div class="so-show">
      <p class="so-flag"><span aria-hidden="true">⚠</span> Detector: unusual, go and look <span class="small">(this local flag stands)</span></p>
      <div class="so-verdicts" role="group" aria-label="Possible second-opinion answers"></div>
      <p class="so-reason">Second opinion: <b class="so-word">MOLD</b> · <i>‹a short reason from the model would appear here›</i></p>
    </div>
    <p class="small">${SECOND_OPINION.note} When it is on, the flagged photo leaves the laptop; the detector itself runs locally. It is in the laptop demo and in the server behind “Check now”, where it is switched off today.</p>`;
  const word = soCard.querySelector('.so-word');
  soCard.querySelector('.so-verdicts').append(segmented('Possible answers', [['MOLD', 'MOLD'], ['NOT MOLD', 'NOT MOLD'], ['UNSURE', 'UNSURE']], 'MOLD', (v) => { word.textContent = v; }));
  narrow.addEventListener('change', () => go(i));
  go(0);
}

export function leaveDetector() {
  clearInterval(timer);
  timer = null;
  document.querySelectorAll('.ch-detector [data-a="play"]').forEach((b) => { b.textContent = '▶ Play'; });
}
