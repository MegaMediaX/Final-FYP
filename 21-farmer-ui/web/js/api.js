// The only file that knows the server contract (20-iot/API.md, fyp-iot-api/1).

// Relative, so the page works from whatever address and folder the server publishes it at.
const BASE = 'api/v1';
const TIMEOUT_MS = 10000;
const TOKEN_KEY = 'fyp-token';

export class ApiError extends Error {
  constructor(status, code, message, field) {
    super(message);
    Object.assign(this, { status, code, field });
  }
}

let memoryToken = null;

export function getToken() {
  try { return sessionStorage.getItem(TOKEN_KEY) ?? memoryToken; } catch { return memoryToken; }
}

export function setToken(token) {
  memoryToken = token;
  try {
    if (token) sessionStorage.setItem(TOKEN_KEY, token);
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch { /* storage blocked: the token stays in memory for this page only */ }
}

// "open" (no sign-in), "accounts" (user and password) or "token" (access code). null = could not tell yet.
export async function authMode() {
  try {
    const { auth } = await request('/health');
    return ['open', 'accounts', 'token'].includes(auth) ? auth : null;
  } catch { return null; }
}

export const signIn = async (user, password) =>
  (await request('/login', { method: 'POST', body: { user, password } })).token;
export const signOut = () => request('/logout', { method: 'POST', body: {} });

// status 0 = we never got an answer.
async function request(path, { method = 'GET', body } = {}) {
  const headers = getToken() ? { Authorization: `Bearer ${getToken()}` } : {};
  if (body) headers['Content-Type'] = 'application/json';
  let response;
  try {
    response = await fetch(BASE + path, {
      method, headers, body: body && JSON.stringify(body), signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw new ApiError(0, 'offline', 'no answer from the server');
  }
  const data = await response.json().catch(() => null);
  // A cut-off reply, or a server failure during a change, does not say whether the change was made.
  if ((response.ok && data === null) || (method !== 'GET' && response.status >= 500)) {
    throw new ApiError(0, 'offline', 'no readable answer from the server');
  }
  if (!response.ok || data === null) {
    const error = data?.error ?? {};
    throw new ApiError(response.status, error.code ?? 'other', error.message ?? response.statusText, error.field);
  }
  return data;
}

const number = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);

// Turn GET /latest into what the screens use. Missing data stays missing, never 0 or "good".
export function normalizeLatest(body) {
  const status = body.status;
  const board = body.board ?? {};
  const sensors = status?.sensors ?? {};
  const control = status?.control ?? {};
  const ages = [status?.sample?.age_s, board.age_s].filter(Number.isFinite);
  const snapshot = status && ages.length ? {
    ageS: Math.max(...ages),
    stale: board.online !== true || status.sample?.stale === true,
  } : null;
  return {
    snapshot,
    simulated: body.demo === true || board.simulated === true || (status?.source ?? '').startsWith('mock'),
    readOnly: body.read_only === true,
    readings: {
      temp: number(sensors.airT) ?? number(sensors.tavg),
      rh: number(sensors.rh),
      co2: sensors.co2warm ? null : number(sensors.co2),
      soil: number(sensors.soil),
    },
    relays: body.actuators ?? null,
    mode: body.mode?.value ?? null,
    manualLeftS: body.mode?.manual_left_s ?? 0,
    remoteEnabled: body.mode?.remote_commands_enabled === true,
    pumpBlocked: control.pump_blocked === true,
    alerts: (body.alarms ?? []).map((a) => ({ code: String(a.code), level: ['alarm', 'warn', 'info'].includes(a.level) ? a.level : 'warn' })),
    inSync: body.setpoints_in_sync,
  };
}

export function normalizeHistory(body) {
  const points = body.points.map((p) => ({
    t: Date.parse(p.t),
    temp: number(p.airT) ?? number(p.tavg),
    rh: number(p.rh),
    co2: number(p.co2),
    soil: number(p.soil),
  }));
  return { from: Date.parse(body.from), to: Date.parse(body.to), points };
}

const utc = (ms) => `${new Date(ms).toISOString().slice(0, 19)}Z`;
const STEP_BY_HOURS = Object.freeze({ 6: 60, 24: 300, 168: 1800 });

export const fetchLatest = async () => normalizeLatest(await request('/latest'));

// "to" comes from the server clock: a phone with a wrong clock would ask for the wrong day.
export async function fetchHistory(hours, serverNowMs) {
  const query = `from=${utc(serverNowMs - hours * 3600e3)}&to=${utc(serverNowMs)}&step=${STEP_BY_HOURS[hours]}&limit=5000`;
  return normalizeHistory(await request(`/history?${query}`));
}

export async function fetchServerTime() {
  return Date.parse((await request('/health')).server_time);
}

export const fetchCameras = () => request('/mold/cameras');
export const fetchSchedule = () => request('/mold-schedule');
export const saveSchedule = (schedule) => request('/mold-schedule', { method: 'PUT', body: schedule });
export const fetchSetpoints = () => request('/setpoints');
export const saveSetpoints = (changes) => request('/setpoints', { method: 'PUT', body: changes });
export const setMode = (mode) => request('/mode', { method: 'PUT', body: mode === 'MANUAL' ? { mode, duration_s: 300 } : { mode } });
export const sendCommand = (command) => request('/commands', { method: 'POST', body: command });
export const fetchCommand = (id) => request(`/commands/${id}`);
