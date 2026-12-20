// Small DOM helpers for the walkthrough. Content strings are authored in this
// repository (no user input), so template HTML is safe here.
import { STATUS } from './present-status.js';

const SVG_NS = 'http://www.w3.org/2000/svg';

export function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  setAttrs(el, attrs);
  append(el, kids);
  return el;
}

export function s(tag, attrs = {}, ...kids) {
  const el = document.createElementNS(SVG_NS, tag);
  setAttrs(el, attrs);
  append(el, kids);
  return el;
}

function setAttrs(el, attrs) {
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'text') el.textContent = v;
    else if (k === 'html') el.innerHTML = v;
    else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
}

function append(el, kids) {
  for (const k of kids.flat()) {
    if (k === null || k === undefined || k === false) continue;
    el.append(k instanceof Node ? k : document.createTextNode(String(k)));
  }
}

export function frag(html) {
  const t = document.createElement('template');
  t.innerHTML = html.trim();
  return t.content;
}

export function badge(key, extra = '') {
  const st = STATUS[key];
  return `<span class="badge ${st.cls}" title="${st.hint}"><span aria-hidden="true">${st.sym}</span> ${st.label}${extra ? ` · ${extra}` : ''}</span>`;
}

export function badgeEl(key, extra = '') {
  return frag(badge(key, extra)).firstElementChild;
}

export const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export const wait = (ms) => new Promise((r) => setTimeout(r, reducedMotion() ? Math.min(ms, 60) : ms));

// Segmented control: buttons with aria-pressed. Returns the group element.
export function segmented(label, options, current, onPick) {
  const group = h('div', { class: 'seg', role: 'group', 'aria-label': label });
  const buttons = options.map(([value, text]) => {
    const b = h('button', { type: 'button', class: 'seg-btn', 'aria-pressed': String(value === current), 'data-v': value }, text);
    b.addEventListener('click', () => {
      buttons.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      onPick(value);
    });
    return b;
  });
  group.append(...buttons);
  return group;
}

export const pct = (x, d = 1) => `${(x * 100).toFixed(d)} %`;

// Shared chapter heading. n = chapter number.
export function heading(id, n, title, lead) {
  return `<header class="ch-head">
    <p class="kicker">Chapter ${n}</p>
    <h1 id="h-${id}" tabindex="-1">${title}</h1>
    ${lead ? `<p class="lead">${lead}</p>` : ''}
  </header>`;
}
