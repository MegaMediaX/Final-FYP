// Chapter 11: results explorer. AUC with 95 % intervals, recall, false alarms, verdicts.
// Numbers from the locked result file and the thesis tables (thesis Tables 20–22; 15-mold-v3 locked-run-1 result files).
import { h, frag, heading, segmented } from './present-dom.js';

const GATE = { auc: 0.85, aucLo: 0.75, recall: 0.75, fa: 0.20 };

// m: [value, lo, hi] or null. frac: "k/n" text.
const ROWS = {
  colour: [
    { id: 'c-hf', gate: null, set: 'Phone photos (D-HF)', auc: [0.598, 0.477, 0.693], rec: [0.081, 0.030, 0.168], recF: '6/74', fa: [0.100, 0.028, 0.237], faF: '4/40', v: ['fail', 'Could not tell mold from no mold'], note: 'Green mold alone: 2 of 57 photos flagged (3.5 %). Some of these scenes were seen while the rules were designed. A ±10 % shift in red or blue changed the number of flagged cells 2 to 4 times.' },
  ],
  v3: [
    { id: 'v-zen', gate: { auc: 0.95, recall: 0.90, fa: 0.10 }, set: 'Same site (D-ZEN)', auc: [1.0, 1.0, 1.0], rec: [1.0, 0.994, 1.0], fa: [0.066, 0.033, 0.115], v: ['mixed', 'Pass on point values; upper false-alarm bound above 0.10'], note: 'Never read this without the next row: the same network on a new site failed.', pair: 'v-mend' },
    { id: 'v-mend', set: 'New site (D-MEND)', auc: [0.625, 0.548, 0.699], rec: [0.852, 0.778, 0.908], fa: [0.820, 0.725, 0.894], v: ['fail', 'FAIL'], note: 'Recall looks high only because nearly everything raised an alarm.' },
    { id: 'v-both', set: 'Trained on bags too', auc: [0.893, 0.843, 0.937], rec: [0.711, 0.624, 0.788], fa: [0.090, 0.040, 0.169], v: ['fail', 'FAIL (recall)'], note: 'Adding the bag photos to training was not enough.' },
    { id: 'v-hf', set: 'Phone photos (D-HF)', auc: null, rec: null, fa: null, faText: 'all 5 healthy groups flagged', v: ['none', 'Inconclusive'], note: 'Too few groups to say anything.' },
    { id: 'v-m18k', gate: { fa: 0.15 }, set: 'Healthy time-lapse (M18K)', auc: null, rec: null, fa: [0.956, null, null], faText: '95.6 % of photos, 3 of 3 blocks', v: ['fail', 'FAIL'], note: 'Healthy photos only, so only false alarms can be measured.' },
  ],
  healthy: [
    { id: 'h-zen', set: 'Controlled cabin (D-ZEN)', auc: [0.999, 0.998, 1.0], rec: [0.997, 0.989, 1.0], recF: '650/652', fa: [0.036, 0.013, 0.077], faF: '6/167', v: ['pass', 'PASS'], note: 'With only 20 healthy photos (mean of 5 seeds): AUC 0.996, recall 0.986, false alarms 0.053. One room, one light, centred specimens: the easy case.', pair: 'h-mend' },
    { id: 'h-mend', set: 'Mushroom bags (D-MEND)', auc: [0.782, 0.717, 0.843], rec: [0.188, 0.124, 0.266], recF: '24/128', fa: [0.045, 0.012, 0.111], faF: '4/89', v: ['fail', 'FAIL'], note: 'It missed most of the mold. With 20 or 50 healthy photos: AUC 0.646 and 0.713.' },
    { id: 'h-hf', set: 'Phone photos (D-HF)', auc: [0.35, 0.0, 0.75], rec: [0, null, null], recF: '0/4', fa: [0, null, null], faF: '0/5', v: ['none', 'INCONCLUSIVE'], note: 'Only 4 mold and 5 healthy test groups.' },
    { id: 'h-m18k', gate: null, set: 'Healthy time-lapse (M18K)', auc: null, rec: null, fa: [0.78, null, null], faText: '35/45 photos, 2 of 3 blocks (62–84 %)', v: ['fail', 'Not met (15 % line; not a gate)'], note: '“Healthy” is assumed for this set.' },
    { id: 'h-c1', gate: null, set: 'Control C1: cabin memory on bags', auc: [0.426, 0.351, 0.504], rec: [0, 0, 0.028], recF: '0/128', fa: [0.011, 0.0003, 0.061], faF: '1/89', v: ['none', 'No better than chance'], note: 'A memory built at one site does not carry over to another. The expected outcomes of both controls were written after a validation dry run, so they are not independent foresight.', control: true },
    { id: 'h-c2', gate: null, set: 'Control C2: bag memory on cabin', auc: [0.816, 0.785, 0.844], rec: [0.661, 0.623, 0.697], recF: '431/652', fa: [0.084, 0.047, 0.137], faF: '14/167', v: ['none', 'Partly carries over'], note: 'Bacterial blotch recall only 36 of 167 (0.216).', control: true },
  ],
};

// Per-row pass marks: r.gate overrides GATE; null means the row had no pass mark.
const gateOf = (r) => (r.gate === undefined ? GATE : (r.gate || {}));

const METHODS = [['healthy', 'Healthy-only detector'], ['v3', 'Trained network v3'], ['colour', 'Colour check v2.2']];
const VSYM = { pass: '✔', fail: '✕', mixed: '◐', none: '?' };

const fx = (x) => (Math.abs(x - 1) < 1e-9 ? '1.000' : x.toFixed(3));

function meter(label, m, opts) {
  const { gate, better, text, frac } = opts;
  if (!m) return `<div class="meter is-empty"><p class="m-label">${label}</p><p class="m-none">${text || 'Not measurable on this set'}</p></div>`;
  const [v, lo, hi] = m;
  const ci = lo !== null && hi !== null && lo !== undefined;
  return `<div class="meter">
    <p class="m-label">${label} <span class="m-val">${text || fx(v)}</span>${frac ? ` <span class="m-frac">(${frac})</span>` : ''}${ci ? ` <span class="m-ci">95 % CI ${fx(lo)}–${fx(hi)}</span>` : ''}</p>
    <div class="m-track" data-v="${v}" data-lo="${ci ? lo : ''}" data-hi="${ci ? hi : ''}" data-gate="${gate ?? ''}">
      <span class="m-fill ${better === 'low' ? 'is-low' : ''}"></span>${ci ? '<span class="m-ci-bar"></span>' : ''}
      ${gate !== undefined ? `<span class="m-gate" title="Pass mark"></span>` : ''}
      ${label === 'AUC' ? '<span class="m-chance" title="Chance"></span>' : ''}
    </div>
    <p class="m-scale"><span>0</span>${gate !== undefined ? `<span class="m-gate-l">pass ${better === 'low' ? '≤' : '≥'} ${gate}</span>` : ''}<span>1</span></p>
  </div>`;
}

function place(root) {
  root.querySelectorAll('.m-track').forEach((t) => {
    const pc = (x) => `${Math.max(0, Math.min(1, Number(x))) * 100}%`;
    t.querySelector('.m-fill').style.width = pc(t.dataset.v);
    const ci = t.querySelector('.m-ci-bar');
    if (ci) { ci.style.left = pc(t.dataset.lo); ci.style.width = `calc(${pc(t.dataset.hi)} - ${pc(t.dataset.lo)})`; }
    const g = t.querySelector('.m-gate');
    if (g) g.style.left = pc(t.dataset.gate);
    const c = t.querySelector('.m-chance');
    if (c) c.style.left = '50%';
  });
}

function detail(r, all) {
  const pair = r.pair ? all.find((x) => x.id === r.pair) : null;
  const g = gateOf(r);
  return `<div class="res-head"><h2>${r.set}</h2><span class="verdict-chip v-${r.v[0]}"><span aria-hidden="true">${VSYM[r.v[0]]}</span> ${r.v[1]}</span></div>
    ${meter('AUC', r.auc, { gate: g.auc, better: 'high' })}
    ${meter('Mold or disease found (recall)', r.rec, { gate: g.recall, better: 'high', frac: r.recF })}
    ${meter('False alarms', r.fa, { gate: g.fa, better: 'low', text: r.faText, frac: r.faF })}
    <p class="res-note">${r.note}</p>
    ${pair ? `<p class="res-pair"><span aria-hidden="true">⇄</span> Beside it: <b>${pair.set}</b>, AUC ${fx(pair.auc[0])}, <b>${pair.v[1]}</b>.</p>` : ''}`;
}

export function renderResults(sec) {
  sec.append(frag(`${heading('results', 11, 'Locked test results, on public photos only', 'AUC: 1.0 separates perfectly, 0.5 is guessing. Bars show the value; the darker band is the 95 % confidence interval. Pass marks were written before scoring: AUC ≥ 0.85 (lower bound ≥ 0.75), recall ≥ 0.75, false alarms ≤ 0.20. The same-site network test had stricter marks (AUC ≥ 0.95, recall ≥ 0.90, false alarms ≤ 0.10); the colour check, the controls and the healthy time-lapse rows are drawn without a mark. On the cabin set “found” means any of four diseases, one of them bacterial; that set has no green mold.')}
    <div class="seg-slot"></div>
    <div class="res-layout">
      <div class="res-list" role="group" aria-label="Test sets"></div>
      <article class="card res-detail" aria-live="polite"></article>
    </div>`));
  const list = sec.querySelector('.res-list');
  const out = sec.querySelector('.res-detail');
  let method = 'healthy';
  function showRow(r, btn) {
    list.querySelectorAll('.res-row').forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
    out.innerHTML = detail(r, ROWS[method]);
    place(out);
  }
  function showMethod(m) {
    method = m;
    list.replaceChildren();
    const rows = ROWS[m];
    rows.forEach((r, k) => {
      if (r.control && !rows[k - 1].control) list.append(h('p', { class: 'res-sep' }, 'Controls: the memory swapped between sites'));
      const a = r.auc ? r.auc[0] : null;
      const b = h('button', { type: 'button', class: `res-row v-${r.v[0]}`, 'aria-pressed': 'false' });
      b.innerHTML = `<span class="rr-set">${r.set}</span>
        <span class="rr-bar" aria-hidden="true"><span class="rr-track" data-v="${a ?? ''}" data-lo="${r.auc ? r.auc[1] : ''}" data-hi="${r.auc ? r.auc[2] : ''}" data-gate="${gateOf(r).auc ?? ''}"><span class="rr-ci"></span><span class="rr-dot"></span><span class="rr-half"></span><span class="rr-gate"></span></span></span>
        <span class="rr-auc">${a === null ? 'no AUC' : `AUC ${fx(a)}`}</span>
        <span class="rr-v"><span aria-hidden="true">${VSYM[r.v[0]]}</span> ${r.v[1].split(' (')[0].split(';')[0]}</span>`;
      b.addEventListener('click', () => showRow(r, b));
      list.append(b);
    });
    list.querySelectorAll('.rr-track').forEach((t) => {
      const pc = (x) => `${Number(x) * 100}%`;
      if (t.dataset.v === '') { t.classList.add('is-empty'); return; }
      t.querySelector('.rr-dot').style.left = pc(t.dataset.v);
      t.querySelector('.rr-ci').style.left = pc(t.dataset.lo);
      t.querySelector('.rr-ci').style.width = `calc(${pc(t.dataset.hi)} - ${pc(t.dataset.lo)})`;
      const ga = t.dataset.gate;
      if (ga === '') t.querySelector('.rr-gate').style.display = 'none'; else t.querySelector('.rr-gate').style.left = pc(ga);
    });
    showRow(rows[0], list.querySelector('.res-row'));
  }
  sec.querySelector('.seg-slot').append(segmented('Method', METHODS, method, showMethod));
  showMethod(method);
}
