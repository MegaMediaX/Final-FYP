// Walkthrough shell: chapter rail, next/back, keys, progress, URL hash per chapter.
import { CHAPTERS } from './present-chapters.js';
import { h, reducedMotion } from './present-dom.js';

const stage = document.getElementById('stage');
const railList = document.getElementById('pz-rail-list');
const rail = document.getElementById('pz-rail');
const menu = document.getElementById('pz-menu');
const where = document.getElementById('pz-where');
const bar = document.getElementById('pz-bar');
const count = document.getElementById('pz-count');
const prev = document.getElementById('pz-prev');
const next = document.getElementById('pz-next');

const sections = new Map();
let current = -1;

function indexFromHash() {
  const id = decodeURIComponent(location.hash.slice(1));
  const i = CHAPTERS.findIndex((c) => c.id === id);
  return i < 0 ? 0 : i;
}

function buildRail() {
  CHAPTERS.forEach((c, i) => {
    const a = h('a', { href: `#${c.id}`, class: 'rail-link', 'data-i': i },
      h('span', { class: 'rail-num', 'aria-hidden': 'true' }, i === 0 ? '·' : String(i)),
      h('span', { class: 'rail-label' }, c.short));
    railList.append(h('li', {}, a));
  });
  railList.addEventListener('click', (e) => {
    if (e.target.closest('a')) setMenu(false);
  });
}

function sectionFor(i) {
  if (sections.has(i)) return sections.get(i);
  const c = CHAPTERS[i];
  const sec = h('section', { class: `chapter ch-${c.id}`, 'aria-labelledby': `h-${c.id}`, hidden: true });
  c.render(sec, { go: goTo, goId });
  stage.append(sec);
  sections.set(i, sec);
  return sec;
}

function show(i, { focus = true } = {}) {
  if (i === current) return;
  const old = sections.get(current);
  if (old) {
    old.hidden = true;
    CHAPTERS[current].leave?.(old);
  }
  current = i;
  const c = CHAPTERS[i];
  const sec = sectionFor(i);
  sec.hidden = false;
  sec.classList.remove('enter');
  if (!reducedMotion()) {
    void sec.offsetWidth;
    sec.classList.add('enter');
  }
  stage.scrollTop = 0;
  window.scrollTo(0, 0);
  c.enter?.(sec);
  document.body.classList.toggle('is-cover', i === 0);
  document.title = i === 0 ? 'The mushroom chamber: a guided walkthrough' : `${c.short} · The mushroom chamber`;
  where.textContent = i === 0 ? '' : `${i} · ${c.short}`;
  const total = CHAPTERS.length - 1;
  bar.style.transform = `scaleX(${i / total})`;
  count.textContent = i === 0 ? `${total} chapters` : `${i} / ${total}`;
  prev.disabled = i === 0;
  next.disabled = i === CHAPTERS.length - 1;
  next.innerHTML = i === 0 ? 'Start <span aria-hidden="true">→</span>' : 'Next <span aria-hidden="true">→</span>';
  railList.querySelectorAll('a').forEach((a) => {
    const on = Number(a.dataset.i) === i;
    a.classList.toggle('is-on', on);
    a.classList.toggle('is-past', Number(a.dataset.i) < i);
    if (on) a.setAttribute('aria-current', 'step'); else a.removeAttribute('aria-current');
  });
  if (focus) {
    const head = sec.querySelector(`#h-${c.id}`);
    (head || stage).focus({ preventScroll: true });
  }
}

export function goTo(i) {
  const j = Math.max(0, Math.min(CHAPTERS.length - 1, i));
  const id = CHAPTERS[j].id;
  if (location.hash !== `#${id}`) location.hash = id;
  else show(j);
}

export function goId(id) {
  const i = CHAPTERS.findIndex((c) => c.id === id);
  if (i >= 0) goTo(i);
}

function setMenu(open) {
  rail.classList.toggle('is-open', open);
  menu.setAttribute('aria-expanded', String(open));
}

function isTyping(t) {
  return t.closest('input, select, textarea, [contenteditable]');
}

function onKey(e) {
  if (e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === 'Escape') { setMenu(false); return; }
  if (isTyping(e.target)) return;
  const onControl = e.target.closest('button, a, [role="tab"], [role="radio"]');
  if (e.key === 'ArrowRight' || e.key === 'PageDown') goTo(current + 1);
  else if (e.key === 'ArrowLeft' || e.key === 'PageUp') goTo(current - 1);
  else if (e.key === ' ' && !onControl) goTo(current + (e.shiftKey ? -1 : 1));
  else if (e.key === 'Home' && !onControl) goTo(0);
  else if (e.key === 'End' && !onControl) goTo(CHAPTERS.length - 1);
  else return;
  e.preventDefault();
}

buildRail();
prev.addEventListener('click', () => goTo(current - 1));
next.addEventListener('click', () => goTo(current + 1));
menu.addEventListener('click', () => setMenu(!rail.classList.contains('is-open')));
document.addEventListener('keydown', onKey);
window.addEventListener('hashchange', () => show(indexFromHash()));
show(indexFromHash(), { focus: false });
