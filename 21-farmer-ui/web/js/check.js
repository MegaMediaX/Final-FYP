// The "Check now" flow: ask the server, then show each step as it happens.
import { TEXT } from './check-text.js';

const $ = (id) => document.getElementById(id);
let lang = 'en';
try { lang = localStorage.getItem('fyp-lang') === 'ar' ? 'ar' : 'en'; } catch { /* private mode */ }
const t = (key) => TEXT[lang][key] ?? key;

let view = { job: null, camera_online: false };
let example = false;
let timer = null;
let problem = '';

function steps(job) {
  const all = ['ask', 'camera', 'model', 'server', 'opus', 'mail'].map((id) => ({ id, state: 'waiting', text: '' }));
  if (!job) return all;
  const [ask, camera, model, server, opus, mail] = all;
  const set = (step, state, key) => Object.assign(step, { state, text: key ? t(key) : '' });
  set(ask, 'done');
  const { phase, local, outcome } = job;
  if (phase === 'waiting_camera') set(camera, 'active', view.camera_online ? 'wait_camera' : 'no_camera_yet');
  if (phase === 'capturing') set(camera, 'active', 'capturing');
  if (job.source) set(camera, 'done', `src_${job.source}`);
  if (phase === 'scoring') set(model, 'active', 'scoring');
  if (local === 'NORMAL') { set(model, 'done', 'm_ok'); set(server, 'done', 'server_ok'); set(opus, 'skipped', 'opus_skip'); set(mail, 'skipped', 'mail_skip'); }
  if (local === 'CANNOT_JUDGE') { set(model, 'skipped', 'm_unknown'); set(server, 'done', 'server_unknown'); }
  if (local === 'SUSPECT') { set(model, 'flag', 'm_bad'); set(server, 'flag', 'server_bad'); }
  if (phase === 'asking') set(opus, 'active', 'opus_wait');
  const op = job.opinion;
  if (op) {
    if (op.status === 'done') {
      set(opus, op.verdict === 'not_mold' ? 'done' : 'flag', `opus_${op.verdict}`);
      if (op.reason) opus.text += `: ${op.reason}`;
    } else set(opus, 'skipped', op.status === 'off' ? 'opus_off' : 'opus_error');
    if (outcome === 'mold') set(mail, job.email === 'sent' ? 'flag' : 'skipped', `mail_${job.email}`);
    else set(mail, 'skipped', 'mail_skip');
  }
  if (outcome === 'no_camera' || outcome === 'timeout') all.slice(1).forEach((s) => { if (s.state === 'active') s.state = 'skipped'; });
  return all;
}

function verdict(job) {
  if (!job) return ['idle', 'v_idle', 'v_idle2'];
  const { outcome, local } = job;
  if (outcome === 'healthy') return ['good', 'v_healthy', 'v_healthy2'];
  if (outcome === 'mold') return ['bad', 'v_mold', 'v_cannot2'];
  if (outcome === 'check') return ['bad', 'v_check', 'v_cannot2'];
  if (outcome === 'cannot_judge') return ['unknown', 'v_cannot_judge', 'v_cannot2'];
  if (outcome === 'no_camera') return ['unknown', 'v_no_camera', 'v_no_camera2'];
  if (outcome === 'timeout') return ['unknown', 'v_timeout', 'v_cannot2'];
  if (local === 'SUSPECT') return ['bad', 'v_flag', 'v_run'];
  return ['idle', 'v_run', null];
}

function draw() {
  const { job } = view;
  const [tone, head, sub] = verdict(job);
  const box = $('verdict');
  box.className = `verdict ${tone}`;
  const title = document.createElement('strong');
  title.textContent = problem ? t(problem) : t(head);
  const under = document.createElement('span');
  under.textContent = !problem && sub ? t(sub) : '';
  box.replaceChildren(title, under);
  $('steps').replaceChildren(...steps(job).map((step, i) => {
    const li = document.createElement('li');
    li.className = step.state;
    const dot = document.createElement('span');
    dot.className = 'dot';
    dot.textContent = step.state === 'flag' ? '!' : step.state === 'done' ? '✓' : String(i + 1);
    const words = document.createElement('div');
    const name = document.createElement('strong');
    name.textContent = t(`s_${step.id}`);
    const detail = document.createElement('small');
    detail.textContent = step.text;
    detail.dir = 'auto';
    words.append(name, detail);
    li.append(dot, words);
    return li;
  }));
  const running = Boolean(job && job.phase !== 'done');
  $('go').disabled = running;
  $('ex-ok').disabled = $('ex-bad').disabled = running;
  $('go').textContent = t(job && !running ? 'again' : 'go');
  $('sim').hidden = !(example || job?.simulated);
}

async function call(method) {
  const reply = await fetch('api/v1/check', { method, cache: 'no-store', headers: method === 'POST' ? { 'Content-Type': 'application/json' } : {}, body: method === 'POST' ? '{}' : undefined });
  if (!reply.ok) throw new Error(reply.status === 429 ? 'busy' : 'err');
  return reply.json();
}

async function poll() {
  try { view = await call('GET'); problem = ''; } catch (error) { problem = error.message === 'busy' ? 'busy' : 'err'; }
  draw();
  if (!example && (problem || (view.job && view.job.phase !== 'done'))) timer = setTimeout(poll, 800);
}

async function start() {
  clearTimeout(timer);
  example = false;
  try { view = await call('POST'); problem = ''; } catch (error) { problem = error.message === 'busy' ? 'busy' : 'err'; draw(); return; }
  draw();
  timer = setTimeout(poll, 800);
}

// A walk-through in the browser only: nothing is sent anywhere.
function play(bad) {
  clearTimeout(timer);
  example = true;
  problem = '';
  const base = { source: null, local: null, opinion: null, outcome: null, email: null, simulated: true };
  const frames = [{ phase: 'waiting_camera' }, { phase: 'capturing' }, { phase: 'scoring', source: 'simulated' }];
  frames.push(...(bad
    ? [{ phase: 'asking', local: 'SUSPECT' }, { phase: 'done', opinion: { status: 'done', verdict: 'mold' }, outcome: 'mold', email: 'off' }]
    : [{ phase: 'done', local: 'NORMAL', outcome: 'healthy' }]));
  let job = base;
  const next = () => {
    job = { ...job, ...frames.shift() };
    view = { job, camera_online: true };
    draw();
    if (frames.length) timer = setTimeout(next, 1600);
  };
  next();
}

document.documentElement.lang = lang;
document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
for (const [id, key] of [['back', 'back'], ['title', 'title'], ['ex-label', 'exLabel'], ['ex-ok', 'exOk'], ['ex-bad', 'exBad'], ['sim', 'sim'], ['note', 'note']]) $(id).textContent = t(key);
$('go').addEventListener('click', start);
$('ex-ok').addEventListener('click', () => play(false));
$('ex-bad').addEventListener('click', () => play(true));
draw();
// From the app's button: start at once, but only when a camera is there to answer.
if (new URLSearchParams(location.search).has('start')) poll().then(() => { if (view?.camera_online) start(); });
else poll();
