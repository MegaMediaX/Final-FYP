// The main screen. ctx = { t, age, when, data, schedule, nowMs, offline, stale, ageS }.

import { $, h, patch, SYMBOL } from './dom.js';
import { icon, gauge, glideGauges } from './art.js';
import { classify, sortAlerts, overallState, checkDue, DEFAULT_RANGES } from './rules.js';

const UNITS = Object.freeze({ temp: '°C', rh: '%', co2: 'ppm', soil: '%' });
const DEVICES = Object.freeze(['fan', 'hum', 'cool', 'heat', 'pump']);

export function renderBanners({ t, age, data, offline, stale, ageS }) {
  const source = $('#source-banner');
  source.hidden = !data?.simulated;
  source.textContent = data?.simulated ? t('simBanner') : '';

  const link = $('#link-banner');
  const title = offline ? t('offline') : t('staleTitle');
  const hint = offline ? t('offlineHint') : t('staleHint');
  link.hidden = !offline && !(data && stale);
  if (!link.hidden && link.dataset.text !== title) {
    // Rewrite only on change so screen readers do not repeat the alert every poll.
    link.replaceChildren(title, h('small', {}, hint));
  }
  link.dataset.text = link.hidden ? '' : title;
  $('#updated').textContent = data?.snapshot ? t('lastUpdate', { age: age(ageS) }) : t('never');
}

function alertList({ t, data, stale, offline }) {
  const alerts = [...(data?.alerts ?? [])];
  if (data && stale && !offline && !alerts.some((a) => a.code === 'BOARD_OFFLINE' || a.code === 'STALE')) {
    alerts.push({ code: 'STALE', level: 'alarm' });
  }
  return sortAlerts(alerts);
}

function renderAlerts(ctx) {
  const { t, data, offline } = ctx;
  const items = alertList(ctx).map((a) => {
    const key = `alert_${a.code}`;
    const text = t(key) === key ? t('alert_OTHER', { code: a.code }) : t(key);
    return h('li', { class: `level-${a.level}` }, `${a.level === 'alarm' ? '✖' : a.level === 'warn' ? '▲' : 'ℹ'} ${t(`level_${a.level}`)}: ${text}`);
  });
  if (!items.length) items.push(h('li', { class: 'none' }, offline || !data ? t('overall_unknown') : t('noAlerts')));
  patch($('#alerts'), items);
}

function readingCard(t, key, value, result, old) {
  const range = DEFAULT_RANGES[key];
  const state = old ? 'unknown' : result.state;
  const word = old ? t('overall_unknown') : `${t(`state_${result.state}`)}${result.side ? ` – ${t(result.side)}` : ''}`;
  const shown = value === null ? '—' : key === 'temp' ? value.toFixed(1) : String(Math.round(value));
  const target = t(`target_${key}`, { a: range.warnLow, b: range.warnHigh });
  return h('article', { class: `reading state-${state}` },
    h('h3', {}, icon(key), h('span', {}, t(key))),
    h('div', { class: 'value' }, h('bdi', { dir: 'ltr' }, shown, h('small', {}, value === null ? '' : UNITS[key]))),
    h('div', { class: `state state-${state}` }, `${SYMBOL[state]} ${word}`),
    gauge(key, old ? null : value, range, state),
    h('div', { class: 'target' }, target));
}

export function renderNow(ctx) {
  const { t, data, offline, stale } = ctx;
  const old = offline || stale;
  const readings = Object.fromEntries(Object.keys(DEFAULT_RANGES).map(
    (key) => [key, classify(data?.readings[key] ?? null, DEFAULT_RANGES[key])]));
  const overall = data ? overallState({ stale, offline, readings, alerts: data.alerts }) : 'unknown';

  const box = $('#overall');
  box.className = `overall state-${overall}`;
  box.textContent = `${SYMBOL[overall]} ${t(`overall_${overall}`)}`;
  renderAlerts(ctx);

  const grid = $('#readings');
  grid.classList.toggle('old', Boolean(data) && old);
  patch(grid, Object.keys(DEFAULT_RANGES).map(
    (key) => readingCard(t, key, data?.readings[key] ?? null, readings[key], old)));
  glideGauges(grid);

  // The heater row only appears for a box that reports one.
  const rows = DEVICES.filter((name) => name !== 'heat' || typeof data?.relays?.heat === 'boolean').map((name) => {
    const on = data?.relays?.[name];
    const known = !old && typeof on === 'boolean';
    return h('li', { class: known && on ? 'is-on' : '' }, icon(name), h('span', {}, t(name)),
      h('strong', {}, known ? t(on ? 'on' : 'off') : '?'));
  });
  const mode = !old && data?.mode ? data.mode : 'unknown';
  rows.push(h('li', { class: 'wide' }, h('span', {}, t('modeNow')), h('strong', {}, t(`mode_${mode}`))));
  patch($('#devices'), rows);
}

const VERDICTS = Object.freeze(['SUSPECT', 'NORMAL', 'CANNOT_JUDGE']);

// The verdict is only ever worded as "please look". No score, no detector note, no diagnosis.
function bayCard({ t, when, schedule, nowMs, offline }, bay) {
  const result = bay.last_result;
  const verdict = VERDICTS.includes(result?.verdict) ? result.verdict : null;
  const tone = verdict === 'SUSPECT' && !offline ? 'warn' : 'unknown';
  const parts = [h('h3', {}, t('bay', { n: bay.bay })),
    h('p', { class: `camera-state state-${tone}` }, verdict ? t(`cam_${verdict}`) : t('cam_none'))];
  if (result?.detector === 'demo') parts.push(h('p', { class: 'banner demo' }, t('bayDemo')));
  else if (result?.simulated) parts.push(h('p', { class: 'banner demo' }, t('camDemo')));
  if (verdict === 'SUSPECT') parts.push(h('p', {}, t('camAdvice')));

  const last = Date.parse(bay.last_check);
  const next = checkDue(last, schedule.interval_hours, nowMs);
  // Without the server the camera may well have run since, so nothing is said about the next check.
  let nextText;
  if (offline) nextText = t('overall_unknown');
  else if (!schedule.enabled) nextText = t('nextOff');
  else if (!bay.selected) nextText = t('nextNotSelected');
  else if (next.state === 'first') nextText = t('nextFirst');
  else if (next.state === 'coming') nextText = when(next.at);
  else if (next.state === 'due') nextText = t('nextDue');
  else nextText = t('nextMissed', { time: when(next.at) });
  const missed = !offline && schedule.enabled && bay.selected && next.state === 'missed';
  if (offline) parts.splice(1, 0, h('p', { class: 'danger' }, t('bayOld')));
  parts.push(h('dl', {},
    h('dt', {}, t('lastCheck')), h('dd', {}, Number.isFinite(last) ? when(last) : t('neverChecked')),
    h('dt', {}, t('nextCheck')), h('dd', { class: missed ? 'danger' : '' }, nextText)));
  return h('article', { class: offline ? 'bay card old' : 'bay card' }, ...parts);
}

const CAMERAS = Object.freeze(['CAM1', 'CAM2']);

// Green or red only while the laptop check is running and we can hear the server. Otherwise grey.
export function renderCameras({ t, when, cameras, camerasSinceS, offline }) {
  patch($('#mold-cams'), CAMERAS.map((name, i) => {
    const entry = cameras?.cameras.find((c) => c.camera === name);
    const fresh = !offline && entry?.age_s !== null && entry?.age_s !== undefined
      && entry.age_s + camerasSinceS <= cameras.fresh_s;
    const state = fresh && entry.verdict === 'NORMAL' ? 'good' : fresh && entry.verdict === 'SUSPECT' ? 'bad' : 'unknown';
    const word = { good: 'moldNormal', bad: 'moldDifferent', unknown: 'moldIdle' }[state];
    const at = Date.parse(entry?.checked_at);
    return h('li', { class: `mold-cam mold-${state}` },
      h('h3', {}, t('moldCamera', { n: i + 1 })),
      h('p', {}, `${SYMBOL[state]} ${t(word)}`),
      h('small', {}, Number.isFinite(at) ? `${t('lastCheck')}: ${when(at)}` : `${t('lastCheck')}: ${t('neverChecked')}`));
  }));
}

export function renderBays(ctx) {
  const { t, schedule, offline } = ctx;
  const state = $('#timer-state');
  if (!schedule) {
    state.textContent = '';
    patch($('#bays'), [h('p', {}, offline ? t('overall_unknown') : t('loading'))]);
    return;
  }
  state.textContent = offline ? t('timerUnknown') : schedule.enabled ? t('timerOn', { n: schedule.interval_hours }) : '';
  // A bay with no result and no timer has nothing to say next to the camera cards above.
  patch($('#bays'), schedule.bays.filter((bay) => schedule.enabled || bay.last_result).map((bay) => bayCard(ctx, bay)));
}
