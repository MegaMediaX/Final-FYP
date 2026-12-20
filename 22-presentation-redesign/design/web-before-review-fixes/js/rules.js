// Pure display rules: no DOM, no network. Display only; nothing here drives a relay.

// Ranges follow the control targets in 00-inbox-raw/software.md (18-25 C, 85-90 % RH,
// 1000 ppm CO2, soil 60 %). The width of the "warning" band is a UI choice.
export const DEFAULT_RANGES = Object.freeze({
  temp: Object.freeze({ badLow: 16, warnLow: 18, warnHigh: 25, badHigh: 28 }),
  rh: Object.freeze({ badLow: 75, warnLow: 85, warnHigh: 95, badHigh: 101 }),
  co2: Object.freeze({ badLow: -1, warnLow: -1, warnHigh: 1000, badHigh: 1500 }),
  soil: Object.freeze({ badLow: 40, warnLow: 60, warnHigh: 101, badHigh: 101 }),
});

export const STALE_AFTER_S = 15;

export function classify(value, range) {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return { state: 'unknown', side: null };
  }
  if (value < range.badLow) return { state: 'bad', side: 'low' };
  if (value > range.badHigh) return { state: 'bad', side: 'high' };
  if (value < range.warnLow) return { state: 'warn', side: 'low' };
  if (value > range.warnHigh) return { state: 'warn', side: 'high' };
  return { state: 'good', side: null };
}

export function isStale(snapshot, receivedAtMs, nowMs, limitS = STALE_AFTER_S) {
  if (!snapshot) return true;
  return snapshot.stale === true || ageSeconds(snapshot, receivedAtMs, nowMs) > limitS;
}

export function ageSeconds(snapshot, receivedAtMs, nowMs) {
  return Math.max(0, snapshot.ageS + (nowMs - receivedAtMs) / 1000);
}

const LEVEL_ORDER = Object.freeze({ alarm: 0, warn: 1, info: 2 });

export function sortAlerts(alerts) {
  return [...alerts].sort((a, b) => LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level]);
}

// One overall word for the top of the screen. Stale or missing data is never "good".
export function overallState({ stale, offline, readings, alerts }) {
  if (offline || stale) return 'unknown';
  const states = Object.values(readings).map((r) => r.state);
  if (states.includes('bad') || alerts.some((a) => a.level === 'alarm')) return 'bad';
  if (states.includes('warn') || alerts.some((a) => a.level === 'warn')) return 'warn';
  if (states.includes('unknown')) return 'warn';
  return 'good';
}

// limits: {key: [min, max]} from the server. gaps: [higher, lower, minimum difference].
export const SETPOINT_GAPS = Object.freeze([
  ['co2_fan_on', 'co2_fan_off', 100],
  ['rh_fan_on', 'rh_fan_off', 2],
  ['rh_hum_off', 'rh_hum_on', 2],
  ['t_cool_on', 't_cool_off', 2],
]);

export function validateSetpoints(values, limits, gaps = SETPOINT_GAPS) {
  const errors = [];
  for (const [key, [min, max]] of Object.entries(limits)) {
    const v = values[key];
    if (!Number.isInteger(v)) errors.push({ key, code: 'number' });
    else if (v < min || v > max) errors.push({ key, code: 'range', min, max });
  }
  for (const [high, low, gap] of gaps) {
    if (values[high] - values[low] < gap) errors.push({ key: high, code: 'gap', other: low, gap });
  }
  return errors;
}

// limits: [min, max] hours from the server. A bay is needed only while the timer is on.
export function validateSchedule({ enabled, hours, bays }, { limits: [min, max], bayCount }) {
  const errors = [];
  if (!Number.isInteger(hours) || hours < min || hours > max) errors.push({ code: 'hours', min, max });
  const real = bays.every((b) => Number.isInteger(b) && b >= 1 && b <= bayCount);
  if (!real || (enabled && !bays.length)) errors.push({ code: 'bays' });
  return errors;
}

// A check this long past its time was not merely "about to run".
const MISSED_AFTER_MS = 15 * 60e3;

// Worked out from the last check: the server's next_check never lies in the past, so it cannot show a missed one.
export function checkDue(lastMs, intervalHours, nowMs) {
  if (!Number.isFinite(lastMs)) return { state: 'first', at: null };
  const at = lastMs + intervalHours * 3600e3;
  if (at > nowMs) return { state: 'coming', at };
  return { state: nowMs - at > MISSED_AFTER_MS ? 'missed' : 'due', at };
}
