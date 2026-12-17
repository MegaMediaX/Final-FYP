# 09-firmware-review: fix proposals for Ameer's automatic_control_code.ino (WP2)

Recommendations only. Ameer owns the firmware. The .ino was never compiled, uploaded or run; no serial port, no network. Nothing outside this folder was edited (08-control-sim is untouched).

| Item | What |
|---|---|
| `README.md` | Short, polite ranked summary for Ameer. Ready for Marven to forward if he chooses. Nothing was sent. |
| `proposals/` | 12 proposal notes (`NN-*.md`) with matching unified diffs (`NN-*.diff`), `all-fixes.diff`, and `automatic_control_code.baseline.ino` (text copy of the original that the diffs are written against). Check: `git apply --check` on a scratch copy of the baseline (done for all 13 diffs). All diffs are UNCOMPILED. |
| `doc-corrections.md` | 11 claims in docs / header comments that do not match the code, with suggested wording. |
| `model-patched/` | Copy of 08-control-sim's model with one flag per proposal (`Patches`). Tests: `tests/baseline` (original 85 tests, patches off: still pass), `tests/normal` (thresholds and sensors, run with patches off and on), `tests/patched` (risk before/after per proposal). |
| `.venv/` | venv (`--system-site-packages`, pytest from the system). |

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (200 passed, line coverage 99.7 %, `../.venv/bin/python -I tools/linecov.py`).

Sources: the .ino, `08-control-sim/docs/findings.md`, `08-control-sim/docs/opus-fidelity-check.md` (extra risks X1-X6), `05-research-findings/03-code-analysis.md`, `04-remaining-work/software-scope-decision.md` (WP2).

Not done on purpose: no change to Ameer's files, no pin or hardware choices (float switch), no sketch restructuring, wiring-test sketches only noted as stale.
