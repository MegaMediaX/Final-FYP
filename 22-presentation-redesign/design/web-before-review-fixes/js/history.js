// History screen.

import { $, h } from './dom.js';
import { fetchHistory, fetchServerTime } from './api.js';
import { lineChart, medianStep } from './charts.js';
import { DEFAULT_RANGES } from './rules.js';

const UNITS = Object.freeze({ temp: '°C', rh: '%', co2: 'ppm', soil: '%' });
let hours = 24;
let ticket = 0;
let cached = null;

export function draw(t) {
  const box = $('#charts');
  if (!cached) return;
  const rtl = document.documentElement.dir === 'rtl'; // the language now, not when loading began
  const cards = Object.keys(UNITS).map((key) => {
    const points = cached.points.map((p) => ({ t: p.t, v: p[key] }));
    const values = points.map((p) => p.v).filter((v) => v !== null);
    const card = h('article', { class: 'chart-card' }, h('h3', {}, `${t(key)} (\u2066${UNITS[key]}\u2069)`));
    if (!values.length) {
      card.append(h('p', {}, t('noHistory')));
      return card;
    }
    // "latest" means near the end of the chart; an older value must not pass for it.
    const latest = points.findLast((p) => p.v !== null);
    const recent = cached.to - latest.t <= Math.max(medianStep(points) * 3, 5 * 60e3);
    const fmt = (v) => h('bdi', { dir: 'ltr' }, key === 'temp' ? v.toFixed(1) : String(Math.round(v))).textContent;
    const summary = t('chartSummary', { min: fmt(Math.min(...values)), max: fmt(Math.max(...values)), last: recent ? fmt(latest.v) : t('noRecent') });
    card.append(h('p', {}, summary),
      lineChart({ points, from: cached.from, to: cached.to, range: DEFAULT_RANGES[key], rtl, label: `${t(key)}. ${summary}` }),
      // The page direction puts "older" on the same side as the chart's oldest point.
      h('div', { class: 'timescale' }, h('span', {}, `${t('older')} (${t(`range_${hours}`)})`), h('span', {}, t('nowWord'))));
    return card;
  });
  box.replaceChildren(...cards);
}

export async function load(t, onError) {
  const mine = ++ticket;
  if (!cached) $('#charts').replaceChildren(h('p', {}, t('loading')));
  try {
    const attempt = async () => fetchHistory(hours, await fetchServerTime());
    // One retry when no answer came at all: a single stalled connection should not blank the charts.
    const result = await attempt().catch((error) => {
      if (error.status !== 0) throw error;
      return attempt();
    });
    if (mine !== ticket) return;
    cached = result;
    draw(t);
  } catch (error) {
    if (mine !== ticket) return;
    cached = null;
    $('#charts').replaceChildren(h('p', { class: 'banner lost' }, t('historyFailed')));
    onError(error);
  }
}

export function selectRange(value) {
  hours = value;
  cached = null;
  for (const button of document.querySelectorAll('#ranges button')) {
    button.setAttribute('aria-pressed', String(Number(button.dataset.hours) === hours));
  }
}
