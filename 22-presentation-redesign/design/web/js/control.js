// Controls screen: mode, manual equipment, targets. Nothing is shown as done until the box says so.

import { $, h, patch } from './dom.js';
import * as api from './api.js';
import { validateSetpoints } from './rules.js';

const PUMP_SECONDS = 5;
const POLL_MS = 1000;
const FOLLOW_LIMIT_MS = 45000;
const FINAL = Object.freeze(['applied', 'refused', 'expired', 'unconfirmed']);
const ORDER = Object.freeze(['t_cool_on', 't_cool_off', 'rh_hum_on', 'rh_hum_off', 'rh_fan_on', 'rh_fan_off',
  'co2_fan_on', 'co2_fan_off', 'soil_pump_on']);

let env = null; // { t, getState, onError, refresh }
let setpoints = null;
let busy = false;
let message = null; // { key, params, tone }

export function init(environment) {
  env = environment;
  $('#setpoints').addEventListener('submit', (event) => {
    event.preventDefault();
    submitSetpoints();
  });
}

function confirm(text, warning) {
  const dialog = $('#confirm');
  $('#confirm-body').replaceChildren(h('p', { class: 'big' }, text), warning ? h('p', { class: 'danger' }, warning) : '');
  dialog.returnValue = '';
  dialog.showModal();
  return new Promise((resolve) => {
    dialog.addEventListener('close', () => resolve(dialog.returnValue === 'ok'), { once: true });
  });
}

function reason(code) {
  const key = `why_${code}`;
  return env.t(key) === key ? env.t('why_other', { code }) : env.t(key);
}

// Parameters are functions so a language switch re-words the message.
function say(key, params, tone = 'unknown') {
  message = { key, params, tone };
  renderMessage();
}

function renderMessage() {
  const box = $('#command-result');
  box.hidden = !message;
  if (!message) return;
  box.className = `result state-${message.tone}`;
  box.textContent = env.t(message.key, message.params?.() ?? {});
}

async function follow(command) {
  const until = Date.now() + FOLLOW_LIMIT_MS;
  let current = command;
  while (!FINAL.includes(current.state) && Date.now() < until) {
    say(`cmd_${current.state}`, null, 'warn');
    await new Promise((resolve) => setTimeout(resolve, POLL_MS));
    try {
      current = (await api.fetchCommand(command.id)).command;
    } catch (error) {
      env.onError(error);
    }
  }
  const state = FINAL.includes(current.state) ? current.state : 'unconfirmed';
  const tone = { applied: 'good', refused: 'bad', expired: 'bad', unconfirmed: 'warn' }[state];
  say(`cmd_${state}`, () => ({ reason: reason(current.result) }), tone);
}

async function run(question, warning, action) {
  if (busy) return;
  // An earlier "done" must not read as the answer to this new action.
  message = null;
  renderMessage();
  if (!(await confirm(question, warning))) return;
  if (blocked()) { // the link may have died while the dialog was open
    say('cmd_notSent', null, 'bad');
    return;
  }
  busy = true;
  say('sending', null);
  render();
  try {
    await action();
  } catch (error) {
    env.onError(error);
    // No answer does not mean nothing happened.
    if (error.status === 0) say('cmd_unconfirmed', null, 'warn');
    else say('cmd_failed', () => ({ reason: reason(error.code) }), 'bad');
  } finally {
    busy = false;
    await env.refresh();
    render();
  }
}

function blocked() {
  const { data, offline, stale } = env.getState();
  if (!data || offline || stale) return 'controlsOff';
  if (!data.remoteEnabled) return 'remoteDisabled';
  return null;
}

function renderMode(isBlocked) {
  const { data } = env.getState();
  const { t } = env;
  const manual = data?.mode === 'MANUAL';
  const shown = !isBlocked && data?.mode ? data.mode : 'unknown';
  const panel = [h('p', { class: 'big' }, t(`mode_${shown}`))];
  if (shown !== 'unknown') panel.push(h('p', {}, t(`modeHelp_${shown}`)));
  if (manual && !isBlocked) {
    const left = Math.max(0, data.manualLeftS);
    const clock = `${Math.floor(left / 60)}:${String(Math.floor(left % 60)).padStart(2, '0')}`;
    panel.push(h('p', { class: 'big' }, t('manualLeft', { time: clock })));
  }
  const next = manual ? 'AUTO' : 'MANUAL';
  panel.push(h('button', {
    type: 'button', class: 'primary', disabled: Boolean(isBlocked) || busy,
    onclick: () => run(t(next === 'MANUAL' ? 'switchManual' : 'switchAuto'),
      t(next === 'MANUAL' ? 'confirmManual' : 'confirmAuto'),
      async () => follow((await api.setMode(next)).command)),
  }, t(next === 'MANUAL' ? 'switchManual' : 'switchAuto')));
  patch($('#mode-panel'), panel);
}

function renderManual(isBlocked) {
  const { data } = env.getState();
  const { t } = env;
  const show = !isBlocked && data?.mode === 'MANUAL';
  $('#manual-title').hidden = !show;
  $('#manual-panel').hidden = !show;
  if (!show) return;
  const button = (label, command) => h('button', {
    type: 'button', disabled: busy,
    onclick: () => run(t('confirmCommand', { action: label }), null,
      async () => follow((await api.sendCommand(command)).command)),
  }, label);
  const rows = ['fan', 'hum', 'cool'].map((name) => h('div', { class: 'pair' },
    button(t('turnOn', { device: t(name) }), { actuator: name, action: 'on' }),
    button(t('turnOff', { device: t(name) }), { actuator: name, action: 'off' })));
  rows.push(h('div', { class: 'pair' },
    button(t('pulse', { n: PUMP_SECONDS }), { actuator: 'pump', action: 'pulse', seconds: PUMP_SECONDS }),
    button(t('pumpStop'), { actuator: 'pump', action: 'off' })));
  patch($('#manual-panel'), rows);
}

// The form is rebuilt only when the data or language changes, so typing is never wiped by a poll.
export function renderForm() {
  const form = $('#setpoints');
  const { t } = env;
  if (!setpoints) {
    form.replaceChildren(h('p', {}, t('loading')));
    return;
  }
  const fields = ORDER.filter((key) => key in setpoints.desired).map((key) => {
    const [min, max] = setpoints.limits[key];
    return h('div', { class: 'field' },
      h('label', { for: `sp-${key}` }, t(`sp_${key}`)),
      h('input', { id: `sp-${key}`, name: key, type: 'number', inputmode: 'numeric', step: 1, min, max, value: setpoints.desired[key], dir: 'ltr' }),
      h('div', { class: 'hint' }, t('allowed', { min, max })),
      h('p', { class: 'error', id: `err-${key}`, hidden: true }));
  });
  form.replaceChildren(...fields, h('button', { class: 'primary', id: 'save' }, t('save')));
  updateEnabled();
}

function updateEnabled() {
  const off = Boolean(blocked()) || busy;
  for (const node of document.querySelectorAll('#setpoints input, #setpoints button')) node.disabled = off;
}

function showErrors(errors) {
  const { t } = env;
  for (const node of document.querySelectorAll('#setpoints .error')) node.hidden = true;
  for (const node of document.querySelectorAll('#setpoints input')) node.removeAttribute('aria-invalid');
  for (const e of errors) {
    const node = $(`#err-${e.key}`);
    if (!node || !node.hidden) continue;
    node.textContent = t(`err_${e.code}`, { ...e, other: e.other ? t(`sp_${e.other}`) : '' });
    node.hidden = false;
    $(`#sp-${e.key}`).setAttribute('aria-invalid', 'true');
  }
  $('#setpoints [aria-invalid]')?.focus();
}

async function submitSetpoints() {
  if (!setpoints || busy || blocked()) return;
  const values = Object.fromEntries([...document.querySelectorAll('#setpoints input')]
    .map((input) => [input.name, input.value.trim() === '' ? NaN : Number(input.value)]));
  const errors = validateSetpoints(values, setpoints.limits);
  showErrors(errors);
  if (errors.length) return;
  const changes = Object.fromEntries(Object.entries(values).filter(([k, v]) => v !== setpoints.desired[k]));
  if (!Object.keys(changes).length) {
    say('noChanges', null);
    return;
  }
  const list = Object.entries(changes).map(([k, v]) => `${env.t(`sp_${k}`)}: ${env.t('fromTo', { old: setpoints.desired[k], new: v })}`).join('\n');
  await run(env.t('confirmSetpoints'), list, async () => {
    setpoints = await api.saveSetpoints(changes);
    say('setSaved', null, 'good');
    renderForm();
  });
}

export async function loadSetpoints() {
  try {
    const fresh = await api.fetchSetpoints();
    const changed = JSON.stringify(fresh.desired) !== JSON.stringify(setpoints?.desired);
    setpoints = fresh;
    if (changed) renderForm();
  } catch (error) {
    env.onError(error);
  }
}

export function render() {
  if (!env) return;
  const isBlocked = blocked();
  const note = $('#control-blocked');
  note.hidden = !isBlocked;
  note.textContent = isBlocked ? env.t(isBlocked) : '';
  const { data, offline, stale } = env.getState();
  $('#sync-state').textContent = data && !offline && !stale && typeof data.inSync === 'boolean'
    ? env.t(data.inSync ? 'inSync' : 'notInSync') : '';
  renderMode(isBlocked);
  renderManual(isBlocked);
  renderMessage();
  updateEnabled();
}
