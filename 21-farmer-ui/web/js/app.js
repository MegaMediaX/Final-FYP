// State, polling, navigation and language.

import { $ } from './dom.js';
import * as api from './api.js';
import { translate, formatAge } from './i18n.js';
import { isStale, ageSeconds } from './rules.js';
import { renderBanners, renderNow, renderBays, renderCameras } from './views.js';
import * as history from './history.js';
import * as control from './control.js';
import * as settings from './settings.js';

const POLL_MS = 5000; // well under the 15 s stale limit, and light on mobile data
const HISTORY_REFRESH_MS = 60000;
const LANG_KEY = 'fyp-lang';

const state = { data: null, receivedAt: 0, offline: false, view: 'now', lang: readLang(), needLogin: false, serverOffsetMs: null, auth: null, schedule: null, cameras: null, camerasAt: 0 };
let timer = null;
let historyAt = 0;

function readLang() {
  const wanted = new URLSearchParams(location.search).get('lang');
  if (wanted === 'ar' || wanted === 'en') return wanted;
  let saved = null;
  try { saved = localStorage.getItem(LANG_KEY); } catch { /* private mode */ }
  return saved ?? (navigator.language?.startsWith('ar') ? 'ar' : 'en');
}

const t = (key, params) => translate(state.lang, key, params);
const age = (seconds) => formatAge(state.lang, seconds);

// A day and a clock time, in the phone's own time zone.
function when(ms) {
  const locale = state.lang === 'ar' ? 'ar-LB-u-nu-latn' : 'en-GB';
  return new Intl.DateTimeFormat(locale, { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }).format(ms);
}

// Remote control exists only behind a sign-in.
const canControl = () => state.auth !== null && state.auth !== 'open' && state.data?.readOnly !== true;
const hosted = () => state.auth === 'accounts';

function context() {
  const now = Date.now();
  return {
    t, age, when,
    schedule: state.schedule,
    cameras: state.cameras,
    camerasSinceS: (now - state.camerasAt) / 1000,
    setSchedule: (schedule) => { state.schedule = schedule; },
    nowMs: now + (state.serverOffsetMs ?? 0),
    data: state.data,
    offline: state.offline,
    stale: isStale(state.data?.snapshot, state.receivedAt, now),
    ageS: state.data?.snapshot ? ageSeconds(state.data.snapshot, state.receivedAt, now) : null,
  };
}

function render() {
  const login = state.needLogin;
  $('#view-login').hidden = !login;
  $('#tabs').hidden = login;
  $('#updated').hidden = login;
  const showControl = canControl();
  if (state.view === 'control' && !showControl) state.view = 'now';
  $('#logout').hidden = login || !canControl();
  $('#tabs [data-view=control]').hidden = !showControl;
  for (const view of ['now', 'control', 'settings']) $(`#view-${view}`).hidden = login || state.view !== view;
  for (const button of document.querySelectorAll('#tabs button')) {
    if (button.dataset.view === state.view) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  if (login) {
    $('#link-banner').hidden = true;
    $('#source-banner').hidden = true;
    return;
  }
  const ctx = context();
  renderBanners(ctx);
  renderNow(ctx);
  renderCameras(ctx);
  renderBays(ctx);
  if (showControl) control.render();
  settings.render();
}

function onError(error) {
  // In open mode nothing should ask for a sign-in: the server was probably restarted differently.
  if (error.status === 401 && state.auth === 'open') {
    state.auth = null;
    detectMode();
    return;
  }
  if (error.status === 401 || error.status === 429) {
    // Only 401 ends a sign-in: a 429 on a change means "slow down", not "you are out".
    if (error.status === 429) return;
    endSession(hosted() ? 'sessionEnded' : 'loginWrong');
  } else if (error.status === 0) {
    state.offline = true;
  }
}

function endSession(messageKey) {
  api.setToken(null);
  state.needLogin = true;
  state.data = null;
  showLoginError(messageKey);
  render();
}

// Accounts: user name and password. Token: the access code. Open: no form at all.
function applyLoginMode() {
  for (const node of document.querySelectorAll('.hosted-only')) node.hidden = !hosted();
  $('#user').required = hosted();
  $('#view-login h2').dataset.t = hosted() ? 'signInTitle' : 'loginTitle';
  $('#login p').dataset.t = hosted() ? 'signInHelp' : 'loginHelp';
  $('#token').setAttribute('aria-label', t(hosted() ? 'passwordLabel' : 'loginTitle'));
}

function showLoginError(key) {
  const node = $('#login-error');
  node.textContent = key ? t(key) : '';
  node.hidden = !key;
}

async function refresh() {
  if (state.needLogin || state.auth === null) return;
  try {
    const data = await api.fetchLatest();
    if (state.needLogin) return;
    state.data = data;
    state.receivedAt = Date.now();
    state.offline = false;
    if (state.serverOffsetMs === null) state.serverOffsetMs = (await api.fetchServerTime()) - Date.now();
    state.schedule = await api.fetchSchedule();
    state.cameras = await api.fetchCameras();
    state.camerasAt = Date.now();
  } catch (error) {
    state.offline = true; // any failed poll means the numbers on screen are no longer current
    // While reading (not changing), the local server answers 429 after many wrong codes.
    if (error.status === 429 && state.auth === 'token') endSession('loginWait');
    else onError(error);
  }
  render();
}

async function poll() {
  clearTimeout(timer);
  await refresh();
  const ready = !state.needLogin && state.auth !== null;
  if (ready && state.view === 'now' && Date.now() - historyAt > HISTORY_REFRESH_MS) openHistory();
  if (ready && state.view === 'control') await control.loadSetpoints();
  clearTimeout(timer);
  // No polling while the page is in the background; coming back to it polls at once.
  if (!state.needLogin && !document.hidden) timer = setTimeout(poll, POLL_MS);
}

function openHistory() {
  historyAt = Date.now();
  history.load(t, onError);
}

function applyLanguage() {
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
  document.title = t('appName');
  applyLoginMode();
  for (const node of document.querySelectorAll('[data-t]')) node.textContent = t(node.dataset.t);
  showLoginError(null);
  history.draw(t);
  control.renderForm();
  settings.renderForm();
  render();
}

function show(view) {
  if (state.view === 'settings' && view !== 'settings') settings.reset();
  state.view = view;
  render();
  window.scrollTo(0, 0);
  if (view === 'control') control.loadSetpoints();
}

control.init({ t, getState: context, onError, refresh });
settings.init({ t, getState: context, onError, refresh });

$('#lang').addEventListener('click', () => {
  state.lang = state.lang === 'ar' ? 'en' : 'ar';
  try { localStorage.setItem(LANG_KEY, state.lang); } catch { /* private mode */ }
  applyLanguage();
});
$('#tabs').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (button) show(button.dataset.view);
});
$('#ranges').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button) return;
  history.selectRange(Number(button.dataset.hours));
  openHistory();
});
$('#login').addEventListener('submit', async (event) => {
  event.preventDefault();
  const secret = $('#token').value;
  const user = $('#user').value.trim();
  // Text copied from a chat can carry invisible direction marks, which a header cannot hold.
  let token = secret.replace(/[^\x21-\x7e]/g, '');
  if (hosted()) {
    if (!user || !secret) return;
    showLoginError(null);
    try {
      token = await api.signIn(user, secret);
    } catch (error) {
      const key = { 0: 'offlineTitle', 429: 'loginWait' }[error.status] ?? 'signInWrong';
      showLoginError(key);
      return;
    }
  }
  if (!token) return;
  $('#token').value = '';
  api.setToken(token);
  state.needLogin = false;
  showLoginError(null);
  poll();
});
// Reloading drops everything read with this code, not just the code itself.
$('#logout').addEventListener('click', async () => {
  // Best effort: with no connection the server session simply runs out by itself.
  if (hosted()) await api.signOut().catch(() => {});
  api.setToken(null);
  location.reload();
});
document.addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });

applyLanguage();
// Keeps the age and the stale warning moving even if the server stops answering.
setInterval(() => { if (!state.needLogin) render(); }, 1000);
async function detectMode() {
  const auth = await api.authMode();
  if (auth === null) {
    state.offline = true;
    render();
    setTimeout(detectMode, POLL_MS);
    return;
  }
  state.auth = auth;
  if (auth === 'open') api.setToken(null);
  state.needLogin = auth !== 'open' && !api.getToken();
  applyLanguage();
  poll();
}
detectMode();
