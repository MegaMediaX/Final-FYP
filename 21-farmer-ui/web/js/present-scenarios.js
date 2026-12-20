// System map data: nodes, links and the "play a scenario" scripts.
import { SECOND_OPINION, isPlanned } from './present-status.js';

const so = SECOND_OPINION.status;

// x, y = centre. w, h = size (viewBox units, 1120 × 540).
export const NODES = {
  chamber: { x: 140, y: 300, w: 240, h: 330, title: 'The chamber', sub: 'one bay', status: 'bench' },
  board: { x: 470, y: 405, w: 190, h: 110, title: 'Control board', sub: 'ESP32 · rules', status: 'bench' },
  camera: { x: 470, y: 175, w: 190, h: 110, title: 'Camera board', sub: 'switched off', status: 'design' },
  photos: { x: 770, y: 52, w: 190, h: 68, title: 'Public photos', sub: '', status: 'public' },
  detector: { x: 770, y: 205, w: 190, h: 110, title: 'Mold detector', sub: 'healthy-only', status: 'public' },
  opus: { x: 1070, y: 205, w: 190, h: 110, title: 'Second opinion', sub: 'flagged photos only', status: so },
  server: { x: 770, y: 405, w: 190, h: 110, title: 'Server', sub: 'signed HTTP', status: 'sim' },
  app: { x: 1070, y: 405, w: 190, h: 110, title: 'Farmer app', sub: 'demo data', status: 'sim' },
};

// d = SVG path. status decides solid (tested somewhere) or dashed (not built / not connected / planned).
export const LINKS = {
  read: { d: 'M260 380 C318 380 318 392 375 392', status: 'bench', label: 'readings' },
  relay: { d: 'M375 428 C318 428 318 440 260 440', status: 'bench', label: 'switching' },
  loop: { d: 'M150 446 C70 446 46 380 60 300', status: 'untested', label: '' },
  cmd: { d: 'M470 230 L470 350', status: 'design', label: 'camera commands\n(open design)' },
  shot: { d: 'M565 175 C620 175 620 200 675 200', status: 'untested', label: 'no camera\nconnected' },
  train: { d: 'M770 86 L770 150', status: 'public', label: 'scored on' },
  ask: { d: 'M865 205 L975 205', status: so, label: 'needs\ninternet' },
  flag: { d: 'M770 260 L770 350', status: 'coded', label: 'built, not run\nwith a camera' },
  up: { d: 'M565 405 L675 405', status: 'design', label: 'never run\non a board' },
  show: { d: 'M865 405 L975 405', status: 'sim', label: 'demo data' },
};

export const isDashed = (key) => isPlanned(LINKS[key].status);

export const DETAILS = {
  chamber: {
    what: 'An 80 L clear tub with one growing bay. Inside: two DS18B20 temperature probes, a DHT22 for air temperature and humidity, two soil moisture probes and an MH-Z14A CO₂ sensor. Four relays switch a humidifier, fans, a pump and a Peltier cooler (through a 30 A relay).',
    done: ['Sensors were read on the bench', 'Relays clicked on the bench (11 Dec); the pump ran (15 Dec)'],
    not: ['Fans and humidifier never run as loads', 'Cooler never powered: its numbers are calculated', 'The control loop was never closed'],
    badges: [['bench', 'sensors, relays'], ['calc', 'cooling'], ['untested', 'full loop']],
  },
  board: {
    what: 'A NodeMCU-32S (ESP32) reads the sensors and switches the relays with simple on/off rules that have a gap between “on” and “off”. It starts in AUTO.',
    done: ['On USB power (16 Dec) the humidifier relay switched on at 66 % RH', 'The firmware was checked against a behaviour model; 12 findings'],
    not: ['No Wi-Fi in this firmware', 'Known faults: a stray serial line switches it to MANUAL with no time limit'],
    badges: [['bench', 'in part'], ['sim', 'firmware check']],
  },
  camera: {
    what: 'Two ESP32-CAM modules (OV2640, 640 × 480) and a DS3231 clock. Switched off in the current build.',
    done: ['Self-test (7 Dec): 3 of 3 captures, about 11 KB and 8 KB, green tint'],
    not: ['Not connected to the detector', 'One or two cameras, and the command protocol (three versions), are still open'],
    badges: [['bench', 'self-test'], ['design', 'in the system']],
  },
  photos: {
    what: 'Four public photo sets, plus computer-made images for the colour rules. None of them shows this box.',
    done: ['Split 55 / 15 / 30 % by a hash, keeping related photos together'],
    not: ['No photo from the box or its camera was ever scored'],
    badges: [['public']],
  },
  detector: {
    what: 'Learns only from healthy photos. Each patch of a new photo is compared with a memory of healthy patches; the most unusual patch gives the score.',
    done: ['Locked test on public photos: PASS on one controlled cabin set', 'FAIL on mushroom bags from another source'],
    not: ['Not tested on the chamber', 'No camera connected; its link to the app is built but not run with one'],
    badges: [['public'], ['untested', 'on the chamber']],
  },
  opus: {
    what: `Part of the laptop demo and of the server behind “Check now” (switched off there today). When a photo is flagged, it and ${SECOND_OPINION.refs} labelled example photos from the public sets go to ${SECOND_OPINION.model}. It answers MOLD, NOT MOLD or UNSURE with a short reason, shown beside the local flag. The local flag stands; this is not a diagnosis.`,
    done: ['Built into the demo code; without a key the page shows “second opinion off”', 'In the code, each check would send: the flagged photo (EXIF removed, no heat map) and 8 labelled training photos: Zenodo 2 healthy, cobweb, dry bubble, wet bubble, bacterial blotch (labelled not mold); Mendeley 1 healthy bag, 1 green-mold bag (CC BY 4.0)'],
    not: [SECOND_OPINION.note, 'Needs internet. When it is on, the flagged photo leaves the laptop; the detector itself runs locally'],
    badges: [[so, SECOND_OPINION.tag]],
  },
  server: {
    what: 'Receives readings every 2 s over HTTP, signed with HMAC-SHA256. Holds safety limits, the camera timer and the log. Traffic is plain HTTP on the local network, not encrypted.',
    done: ['184 tests pass on a laptop', 'Carries the “Check now” request and result between the app and the camera laptop', 'Public demo with made-up data; equipment control is refused from the web'],
    not: ['The real board has never talked to it', 'The board sketch compiles but has never run on an ESP32'],
    badges: [['sim']],
  },
  app: {
    what: 'A phone-first web app for the farmer, in English and Arabic: Now, Settings and Controls. It shows readings, warnings and the camera timer.',
    done: ['Tested in a desktop browser with demo data', '“Check now” shows each step; tried on a laptop with public photos standing in for a camera', '320 px wide without sideways scroll'],
    not: ['Not tried on real phones or with the box', '“Check now” never run with a real camera; second opinion and e-mail are switched off', 'Arabic not reviewed by a speaker'],
    badges: [['sim', 'demo data']],
    link: true,
  },
};

const soNote = isPlanned(so) ? ` Planned: ${SECOND_OPINION.tag}.` : '';

// Each step lights nodes and links; `pulse` animates a dot along those links.
export const SCENARIOS = [
  {
    id: 'humid', title: 'Humidity drops',
    steps: [
      { nodes: ['chamber'], text: 'The air dries out. The DHT22 reads 82 % relative humidity.' },
      { nodes: ['board'], links: ['read'], pulse: ['read'], text: 'The board checks its rule: humidifier on below 85 %.' },
      { nodes: ['chamber'], links: ['relay'], pulse: ['relay'], text: 'It switches the humidifier relay on. On the bench the relay switched at 66 % RH on USB power; no humidifier was wired.' },
      { nodes: ['chamber'], links: ['loop'], pulse: ['loop'], text: 'The mist should raise the humidity until it reaches 90 %, then the relay switches off. This part was never run with a real humidifier.' },
      { nodes: ['server', 'app'], links: ['up', 'show'], pulse: ['up', 'show'], text: 'In the newer design the reading also goes to the server and the farmer app. Today the app shows demo data; the board has never sent to it.' },
    ],
  },
  {
    id: 'camera', title: 'The farmer presses “Check now”',
    steps: [
      { nodes: ['app', 'server'], links: ['show'], pulse: ['show'], text: 'The farmer presses “Check now” in the app. The server holds the request until the camera laptop picks it up.' },
      { nodes: ['detector'], links: ['shot'], pulse: ['shot'], text: 'The laptop takes a photo with its webcam and runs the detector. The ESP32-CAM is not used yet: its firmware has no web address. No camera has been connected so far.' },
      { nodes: ['detector'], links: ['train'], text: 'Each patch is compared with the memory of healthy patches. The most unusual patch gives the score; above the line, the photo is flagged.' },
      { nodes: ['server'], links: ['flag'], pulse: ['flag'], text: 'The result goes to the server. This path is built and was tried with public photos in place of a camera.' },
      { nodes: ['opus'], links: ['ask'], pulse: ['ask'], text: `If flagged, the server can ask ${SECOND_OPINION.model} for a second opinion, and e-mails the farmer only if that says mold. Both are switched off today, so the app says a person must look.${soNote}` },
      { nodes: ['app'], links: ['show'], pulse: ['show'], text: 'The app shows green or red. A mold result never switches a relay.' },
    ],
  },
  {
    id: 'offline', title: 'The internet goes down',
    steps: [
      { nodes: ['server'], links: ['up'], cut: ['up', 'ask'], text: 'The connection to the server drops.' },
      { nodes: ['board', 'chamber'], links: ['read', 'relay'], pulse: ['read', 'relay'], text: 'The board keeps running its own rules in AUTO. The bench firmware has no Wi-Fi at all, so it never depended on the server.' },
      { nodes: ['app'], links: ['show'], pulse: ['show'], text: 'After 30 s without a message the server raises a “board offline” alarm in the app.' },
      { nodes: ['board'], text: 'In the new board sketch, MANUAL mode ends after 60 s without the server, so a lost link cannot leave equipment stuck. Compiled, never run on the board.' },
      { nodes: ['opus'], cut: ['ask'], text: 'The second opinion needs internet, so it would be unavailable. The detector runs locally and does not need it.' },
    ],
  },
  {
    id: 'probe', title: 'A soil probe falls out',
    steps: [
      { nodes: ['chamber'], text: 'A soil probe comes loose. Out of the soil it reads “dry”.' },
      { nodes: ['board'], links: ['read'], pulse: ['read'], text: 'The rule says: soil below 60 % means a 5 s pump pulse, then wait 600 s.' },
      { nodes: ['chamber'], links: ['relay'], pulse: ['relay'], text: 'So the pump pulses every 10 minutes, for ever. In the simulation: 36 pulses, 180 s of pumping in 6 hours.' },
      { nodes: ['board'], text: 'This is one of the 12 findings of the firmware check. A fix was proposed, compiled and simulated on a PC, not loaded onto the board.' },
    ],
  },
];
