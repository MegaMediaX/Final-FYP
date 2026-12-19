export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;
export const sec = (s: number) => Math.round(s * FPS);

export const C = {
  bg: '#0f1a14',
  panel: '#16251d',
  panel2: '#1d3025',
  line: '#2c4638',
  text: '#eaf3ec',
  dim: '#9db5a5',
  accent: '#7fd49a',
  warn: '#f2b84b',
  bad: '#ef6a5e',
  info: '#6cb6ff',
  violet: '#b49cff',
} as const;

export const FONT =
  'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
export const MONO =
  'ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace';

/** What kind of evidence a number or claim rests on. Show one next to every result. */
export type Evidence =
  | 'SYNTHETIC' // computer-made images/logs
  | 'AI-LABELLED' // real photos, labels made by an AI, no human check
  | 'MODEL' // Python model of the code text, not the board
  | 'DESIGN' // proposed or planned, not built or not tested
  | 'CLAIMED' // written in the project files, not independently checked
  | 'HARDWARE-PASSED'; // a plan step Ameer marked passed on the bench

export const EVIDENCE_COLOR: Record<Evidence, string> = {
  SYNTHETIC: C.violet,
  'AI-LABELLED': C.warn,
  MODEL: C.info,
  DESIGN: C.dim,
  CLAIMED: C.dim,
  'HARDWARE-PASSED': C.accent,
};
