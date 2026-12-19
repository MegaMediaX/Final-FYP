// Chapter 10: dataset cards with split bars. No dataset photos are shown, only drawn bars.
import { h, frag, badge, heading } from './present-dom.js';

const SETS = [
  {
    id: 'D-ZEN', name: 'Controlled cabin', src: 'Zenodo · CC BY 4.0',
    what: 'Button mushroom (Agaricus): healthy, bacterial blotch, cobweb, dry bubble, wet bubble. White-light part used: 3,195 photos.',
    split: [1771, 482, 942], test: '652 disease / 167 healthy groups',
    weak: 'One cabin, one light, probably one session per class, centred specimens. No green mold.',
  },
  {
    id: 'D-MEND', name: 'Mushroom bags', src: 'Mendeley · CC BY 4.0 as recorded',
    what: 'Growing bags: 299 healthy, 147 single infection, 315 mixed. 761 photos used. A different setting and camera; species not stated.',
    split: [415, 112, 234], test: '128 mold / 89 healthy groups',
    weak: 'Photos of the same bag probably cross the split.',
  },
  {
    id: 'D-HF', name: 'Phone photos', src: 'Hugging Face · Apache-2.0',
    what: 'Oyster mushroom and Trichoderma, phone photos from 28 scenes. 240 used (160 mold, 80 healthy).',
    split: [136, 23, 81], test: '4 mold / 5 healthy groups',
    weak: 'Labels were made by AI, not by a person; a spot check changed 19 of 148 (12.8 %). Far too small to conclude anything.',
  },
  {
    id: 'D-M18K', name: 'Healthy time-lapse', src: 'Image licence unconfirmed · local use only',
    what: 'Time-lapse of growing beds; a sample of 150 photos, all taken as healthy. Never shown or shared here.',
    split: [75, 30, 45], test: '0 mold / 3 healthy blocks',
    weak: '“Healthy” is assumed. Its alarm line rests on only 2 validation groups.',
  },
  {
    id: 'Synthetic', name: 'Computer-made frames', src: 'own',
    what: '69 scenarios, 25,272 frames, used for the colour rules only.',
    split: null, test: 'logic checks only',
    weak: 'Made by the same project as the detector, so it can only check the logic, not accuracy.',
  },
];

function bar(split) {
  if (!split) return '<p class="split-none">No train / test split: logic checks only.</p>';
  const total = split.reduce((a, b) => a + b, 0);
  const parts = ['Train', 'Validation', 'Test'];
  return `<div class="split-bar" role="img" aria-label="${parts.map((p, i) => `${p} ${split[i]}`).join(', ')} photos">${split.map((n, i) => `<span class="sb sb-${i}" data-w="${Math.round((n / total) * 100)}"></span>`).join('')}</div>
    <p class="split-key">${parts.map((p, i) => `<span><i class="key key-${i}" aria-hidden="true"></i>${p} ${n(split[i])}</span>`).join('')}</p>`;
}
const n = (x) => x.toLocaleString('en-US');

export function renderDatasets(sec) {
  sec.append(frag(`${heading('datasets', 10, 'Four public photo sets, and none of them shows the box', 'Photos were split 55 / 15 / 30 % into train, validation and test by a hash, keeping groups of related photos together. Click a card for its weak point.')}
    <ul class="ds-grid"></ul>`));
  const grid = sec.querySelector('.ds-grid');
  SETS.forEach((d) => {
    const card = h('li', { class: 'ds-card' });
    card.innerHTML = `<button type="button" class="ds-btn" aria-expanded="false">
        <span class="ds-id">${d.id}</span><span class="ds-name">${d.name}</span><span class="ds-src">${d.src}</span>
      </button>
      <div class="ds-body">
        <p>${d.what}</p>${bar(d.split)}<p class="ds-test"><b>Test:</b> ${d.test}</p>
        <p class="ds-weak" hidden><span aria-hidden="true">⚠</span> ${d.weak}</p>
      </div>`;
    const btn = card.querySelector('.ds-btn');
    btn.addEventListener('click', () => {
      const open = btn.getAttribute('aria-expanded') !== 'true';
      btn.setAttribute('aria-expanded', String(open));
      card.classList.toggle('is-open', open);
      card.querySelector('.ds-weak').hidden = !open;
    });
    grid.append(card);
  });
  // Widths come from data, applied through CSSOM (allowed by the CSP).
  grid.querySelectorAll('.sb').forEach((s) => { s.style.flexGrow = s.dataset.w; });
  sec.append(frag(`<p class="note ds-foot">${badge('public')} Dataset credit: “Comprehensive image dataset of <i>Agaricus bisporus</i> diseases under controlled illumination conditions”, Albayrak, Gölcük and Aktaş, Zenodo 2026, doi:10.5281/zenodo.20260929, CC BY 4.0. “Mushroom disease dataset (healthy, single infected &amp; mixed infected)”, Mazumdar, Shawon, Debnath and Abdullah, Mendeley Data V2 2025, doi:10.17632/jrbx34k77g.2, CC BY 4.0 as recorded. Trichoderma oyster-mushroom set, Sangeetha et al., Hugging Face, Apache-2.0. Only counts and scores derived from them appear here. No photo from any set is shown on this page.</p>`));
}
