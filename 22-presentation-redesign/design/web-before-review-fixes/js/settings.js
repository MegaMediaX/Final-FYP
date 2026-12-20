// Settings screen: the camera (mold) check timer. The only thing this page can change in open mode.

import { $, h } from './dom.js';
import * as api from './api.js';
import { validateSchedule } from './rules.js';

const PRESETS = Object.freeze([6, 12, 24, 48]);
const CUSTOM = 'custom';

let env = null; // { t, getState, onError, refresh }
let draft = null; // what the farmer is editing
let dirty = false;
let busy = false;
let message = null; // { key, tone }
let shownFor = '';

const saved = () => env.getState().schedule;

export function init(environment) {
  env = environment;
  const form = $('#schedule');
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    submit();
  });
  form.addEventListener('input', () => {
    draft = readForm();
    dirty = true;
    message = null;
    render();
  });
}

const fromSaved = (s) => ({
  enabled: s.enabled,
  choice: PRESETS.includes(s.interval_hours) ? String(s.interval_hours) : CUSTOM,
  custom: String(s.interval_hours),
  // With a single bay there is nothing to choose: the hidden box stays ticked.
  bays: s.bay_count === 1 ? [1] : [...s.selected_bays],
});

function readForm() {
  const form = $('#schedule');
  return {
    enabled: form.querySelector('[name=enabled]:checked')?.value === 'on',
    choice: form.querySelector('[name=every]:checked')?.value ?? CUSTOM,
    custom: form.querySelector('[name=custom]').value.trim(),
    bays: [...form.querySelectorAll('[name=bay]:checked')].map((n) => Number(n.value)),
  };
}

const hoursOf = (d) => (d.choice === CUSTOM ? (d.custom === '' ? NaN : Number(d.custom)) : Number(d.choice));

// Built only when the language, the number of bays or the saved values change, never over an edit.
export function renderForm() {
  const form = $('#schedule');
  const { t } = env;
  const s = saved();
  if (!s) {
    shownFor = '';
    form.replaceChildren(h('p', {}, t('loading')));
    return;
  }
  if (!dirty) draft = fromSaved(s);
  shownFor = key(s);
  const help = $('#view-settings > .hint');
  help.dataset.t = s.bay_count === 1 ? 'settingsHelpOne' : 'settingsHelp';
  help.textContent = t(help.dataset.t);
  const option = (type, name, value, label, checked) => h('label', { class: 'choice' },
    h('input', { type, name, value, checked }), h('span', {}, label));
  form.replaceChildren(
    h('fieldset', {}, h('legend', {}, t('setEnabled')),
      h('div', { class: 'choices' },
        option('radio', 'enabled', 'on', t('setOn'), draft.enabled),
        option('radio', 'enabled', 'off', t('setOff'), !draft.enabled))),
    h('fieldset', {}, h('legend', {}, t('setEvery')),
      h('div', { class: 'choices' },
        ...PRESETS.map((n) => option('radio', 'every', String(n), t('hoursOption', { n }), draft.choice === String(n))),
        option('radio', 'every', CUSTOM, t('setCustom'), draft.choice === CUSTOM)),
      h('div', { class: 'field', id: 'custom-field' },
        h('label', { for: 'custom' }, t('setCustomLabel', { min: s.limits.interval_hours[0], max: s.limits.interval_hours[1] })),
        h('input', { id: 'custom', name: 'custom', type: 'number', inputmode: 'numeric', step: 1, value: draft.custom, dir: 'ltr' }))),
    h('fieldset', { hidden: s.bay_count === 1 }, h('legend', {}, t('setBays')),
      h('div', { class: 'choices' },
        ...Array.from({ length: s.bay_count }, (_, i) => i + 1)
          .map((n) => option('checkbox', 'bay', String(n), t('bay', { n }), draft.bays.includes(n))))),
    h('p', { class: 'error', id: 'schedule-error', role: 'alert', hidden: true }),
    h('button', { class: 'primary', id: 'save-schedule' }, t('setSave')));
  render();
}

const key = (s) => JSON.stringify([s.enabled, s.interval_hours, s.selected_bays, s.bay_count]);

export function render() {
  if (!env) return;
  const s = saved();
  if (s && shownFor !== key(s) && !dirty && !busy) renderForm();
  const off = !s || env.getState().offline || busy;
  for (const node of document.querySelectorAll('#schedule input, #schedule button')) node.disabled = off;
  const custom = $('#custom-field');
  if (custom) custom.hidden = draft?.choice !== CUSTOM;
  const box = $('#schedule-result');
  box.hidden = !message;
  if (message) {
    box.className = `result state-${message.tone}`;
    box.textContent = env.t(message.key);
  }
}

// Forget a half-made edit, for instance when the farmer leaves the page.
export function reset() {
  dirty = false;
  message = null;
  shownFor = '';
  renderForm();
}

function confirm(lines) {
  const dialog = $('#confirm');
  $('#confirm-body').replaceChildren(h('p', { class: 'big' }, env.t('setConfirm')),
    ...lines.map((line) => h('p', {}, line)));
  dialog.returnValue = '';
  dialog.showModal();
  return new Promise((resolve) => {
    dialog.addEventListener('close', () => resolve(dialog.returnValue === 'ok'), { once: true });
  });
}

function summary({ enabled, interval_hours: n, selected_bays: bays }) {
  const { t } = env;
  return [
    `${t('setEnabled')}: ${t(enabled ? 'setOn' : 'setOff')}`,
    `${t('setEvery')}: ${t('everyHours', { n })}`,
    `${t('setBays')}: ${bays.length ? bays.map((b) => t('bay', { n: b })).join(' · ') : t('noBay')}`,
  ];
}

function say(messageKey, tone) {
  message = { key: messageKey, tone };
  render();
}

async function submit() {
  const s = saved();
  if (!s || busy || env.getState().offline) return;
  draft = readForm();
  const value = { enabled: draft.enabled, hours: hoursOf(draft), bays: draft.bays };
  // A hidden, unused box must not block turning the timer on or off.
  const errors = validateSchedule(value, { limits: s.limits.interval_hours, bayCount: s.bay_count });
  const error = $('#schedule-error');
  error.hidden = !errors.length;
  if (errors.length) {
    const [first] = errors;
    error.textContent = env.t(first.code === 'hours' ? 'errHours' : 'errBays', first);
    return;
  }
  const next = { enabled: value.enabled, interval_hours: value.hours, selected_bays: value.bays };
  if (key({ ...next, bay_count: s.bay_count }) === key(s)) {
    dirty = false;
    say('noChanges', 'unknown');
    return;
  }
  message = null;
  render();
  if (!(await confirm(summary(next)))) return;
  if (env.getState().offline) {
    say('cmd_notSent', 'bad');
    return;
  }
  busy = true;
  say('sending', 'unknown');
  try {
    const result = await api.saveSchedule(next);
    dirty = false;
    env.getState().setSchedule(result);
    say('setDone', 'good');
  } catch (failure) {
    env.onError(failure);
    // No answer does not mean nothing was saved.
    const why = { 0: 'setUnknown', 429: 'why_rate_limited' }[failure.status] ?? 'setFailed';
    say(why, failure.status === 0 ? 'warn' : 'bad');
  } finally {
    busy = false;
    shownFor = '';
    await env.refresh();
    renderForm();
  }
}
