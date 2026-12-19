// Status vocabulary for the walkthrough. Shown by word and symbol, never by colour alone.
export const STATUS = {
  bench:    { label: 'Bench tested',  sym: '●', cls: 'st-bench',    hint: 'Built and tried on real hardware. Single runs, no reference instrument.' },
  sim:      { label: 'Simulated',     sym: '◐', cls: 'st-sim',      hint: 'Tested on a laptop only: a model, a simulation or demo data.' },
  public:   { label: 'Public photos', sym: '◇', cls: 'st-public',   hint: 'Scored on public photo sets. Not the box, not the box camera.' },
  calc:     { label: 'Calculated',    sym: '∑', cls: 'st-calc',     hint: 'Worked out on paper. Not measured.' },
  design:   { label: 'Design only',   sym: '○', cls: 'st-design',   hint: 'Written down or coded, not built or not run.' },
  untested: { label: 'Not tested',    sym: '✕', cls: 'st-untested', hint: 'Never tried.' },
  coded:    { label: 'Built, not yet run', sym: '◔', cls: 'st-coded', hint: 'Built into the code, but never run for real.' },
  planned:  { label: 'Planned',       sym: '◌', cls: 'st-planned',  hint: 'Not done yet. Planned.' },
};

// One place to flip when the second-opinion step has been run for real.
// status: a key of STATUS. While it is not run, the map link is dashed and
// every example verdict is labelled as an illustration.
export const SECOND_OPINION = {
  status: 'planned',
  tag: 'built, not yet confirmed working',
  model: 'Claude Opus',
  refs: 8,
  note: 'Built into the laptop demo code, not yet confirmed working: no real call has been made and it has never seen a real camera photo. Tested only with a fake client and a stand-in verdict (12 tests, in a 26-test demo suite). Accuracy unmeasured; not part of the tested results.',
};

export const isPlanned = (key) => ['planned', 'design', 'untested', 'coded'].includes(key);
