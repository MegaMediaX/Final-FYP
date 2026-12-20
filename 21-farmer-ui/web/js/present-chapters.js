// Chapter list. Each chapter: id (URL hash), short (rail label), render(section, nav).
import { renderCover, renderProblem, renderRequirements } from './present-intro.js';
import { renderObjectives, renderConclusion } from './present-frame.js';
import { renderMap, leaveMap } from './present-map.js';
import { renderRules } from './present-rules.js';
import { renderBench, renderFirmware, leaveFirmware } from './present-hardware.js';
import { renderServer } from './present-server.js';
import { renderPath } from './present-path.js';
import { renderDetector, leaveDetector } from './present-detector.js';
import { renderDatasets } from './present-datasets.js';
import { renderResults } from './present-results.js';
import { renderLimits, renderNext } from './present-close.js';

export const CHAPTERS = [
  { id: 'start', short: 'Title', render: renderCover },
  { id: 'problem', short: 'The problem', render: renderProblem },
  { id: 'objectives', short: 'Objectives and method', render: renderObjectives },
  { id: 'system', short: 'How it fits together', render: renderMap, leave: leaveMap },
  { id: 'requirements', short: 'Requirements', render: renderRequirements },
  { id: 'control', short: 'Control rules', render: renderRules },
  { id: 'bench', short: 'Bench tests', render: renderBench },
  { id: 'firmware', short: 'Firmware check', render: renderFirmware, leave: leaveFirmware },
  { id: 'server', short: 'Server and app', render: renderServer },
  { id: 'mold-path', short: 'Mold: the path', render: renderPath },
  { id: 'detector', short: 'The detector', render: renderDetector, leave: leaveDetector },
  { id: 'datasets', short: 'Datasets', render: renderDatasets },
  { id: 'results', short: 'Test results', render: renderResults },
  { id: 'limits', short: 'Limits', render: renderLimits },
  { id: 'conclusion', short: 'Conclusion', render: renderConclusion },
  { id: 'next', short: 'Next steps', render: renderNext },
];

