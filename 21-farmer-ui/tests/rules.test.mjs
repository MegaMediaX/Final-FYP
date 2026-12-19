import test from 'node:test';
import assert from 'node:assert/strict';
import {
  classify, isStale, sortAlerts, overallState, validateSetpoints, DEFAULT_RANGES,
  validateSchedule, checkDue,
} from '../web/js/rules.js';

test('classifies temperature as good, warning and bad on both sides', () => {
  const r = DEFAULT_RANGES.temp;
  assert.deepEqual(classify(22, r), { state: 'good', side: null });
  assert.deepEqual(classify(26, r), { state: 'warn', side: 'high' });
  assert.deepEqual(classify(17, r), { state: 'warn', side: 'low' });
  assert.deepEqual(classify(31, r), { state: 'bad', side: 'high' });
  assert.deepEqual(classify(10, r), { state: 'bad', side: 'low' });
});

test('treats a missing reading as unknown, never good or zero', () => {
  for (const v of [null, undefined, NaN]) {
    assert.equal(classify(v, DEFAULT_RANGES.co2).state, 'unknown');
  }
});

test('marks data stale when it is old, flagged by the server, or absent', () => {
  assert.equal(isStale({ ageS: 3, stale: false }, 0, 1000), false);
  assert.equal(isStale({ ageS: 3, stale: false }, 0, 20000), true);
  assert.equal(isStale({ ageS: 1, stale: true }, 0, 0), true);
  assert.equal(isStale(null, 0, 0), true);
});

test('puts alarms before warnings before information', () => {
  const out = sortAlerts([{ level: 'info' }, { level: 'alarm' }, { level: 'warn' }]);
  assert.deepEqual(out.map((a) => a.level), ['alarm', 'warn', 'info']);
});

test('never reports good overall when offline, stale or a sensor is missing', () => {
  const good = { temp: { state: 'good' } };
  const base = { stale: false, offline: false, readings: good, alerts: [] };
  assert.equal(overallState(base), 'good');
  assert.equal(overallState({ ...base, offline: true }), 'unknown');
  assert.equal(overallState({ ...base, stale: true }), 'unknown');
  assert.equal(overallState({ ...base, readings: { temp: { state: 'unknown' } } }), 'warn');
  assert.equal(overallState({ ...base, alerts: [{ level: 'alarm' }] }), 'bad');
});

test('rejects set-points that are blank, not whole, out of range or too close together', () => {
  const limits = { t_cool_on: [20, 25], t_cool_off: [18, 23] };
  const code = (on, off) => validateSetpoints({ t_cool_on: on, t_cool_off: off }, limits)[0]?.code;
  assert.equal(code(24, 21), undefined);
  assert.equal(code(NaN, 21), 'number');
  assert.equal(code(23.5, 21), 'number');
  assert.equal(code(26, 21), 'range');
  assert.equal(code(22, 21), 'gap');
});

test('accepts only whole hours in range and at least one real bay when the timer is on', () => {
  const rules = { limits: [1, 168], bayCount: 2 };
  const code = (enabled, hours, bays) => validateSchedule({ enabled, hours, bays }, rules)[0]?.code;
  assert.equal(code(true, 12, [1]), undefined);
  assert.equal(code(false, 12, []), undefined);
  assert.equal(code(true, 12, []), 'bays');
  assert.equal(code(true, 0, [1]), 'hours');
  assert.equal(code(true, 169, [1]), 'hours');
  assert.equal(code(true, 1.5, [1]), 'hours');
  assert.equal(code(false, NaN, [1]), 'hours');
  assert.equal(code(true, 12, [3]), 'bays');
});

test('dates the next check from the last one, so a camera that stopped is noticed', () => {
  const now = 100 * 3600e3;
  const at = (hoursAgo) => checkDue(now - hoursAgo * 3600e3, 12, now);
  assert.deepEqual(at(1), { state: 'coming', at: now + 11 * 3600e3 });
  assert.equal(at(12).state, 'due');
  assert.equal(at(72).state, 'missed');
  assert.deepEqual(checkDue(NaN, 12, now), { state: 'first', at: null });
});
