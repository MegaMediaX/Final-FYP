> SUPERSEDED (review fix L6, 2026-12-18): abandoned run on the buggy engine; replaced by `tuning-log.md`. Never quote a number from this file. Kept in place for the audit trail.

# CAM1 tuning log

**ABANDONED: ran on buggy molddet2 before fixes; do not quote.**
Stopped on coordinator instruction (Opus review found Critical molddet2 bugs: watering suppression wiping history, DEGRADED hiding latched alarms; synthetic set has no reference card or casing events). No config was frozen. CAM2 was never touched. No code, generator or ground truth was edited.

Setup: base `03-code/configs/v2.yaml`, only the five [TUNED] keys changed; driver `tuning/tune_cam1.py`, `tuning/run_grid.sh`. Scoring via evaluate2 functions, A_min 600 for onset. FA = alarm episodes (nomold = 17-day run, 2.43 camera-weeks; premold = before event start in mold runs).

| label | s_min | f_G | k_w | A_min | g_on | scenarios | nomold FA | premold FA | detected |
|---|---|---|---|---|---|---|---|---|---|
| t00 (defaults) | 0.10 | 0.15 | 4 | 600 | 400 | all CAM1 | 0 | 0 | 28/36 (green_peat 9/9, green_mycelium 9/9, teal 9/9, cobweb 1/9) |
| p1 | 0.15 | 0.15 | 3 | 600 | 400 | cobweb only | n/a | 0 | cobweb 6/9 |
| p2 | 0.15 | 0.15 | 3 | 300 | 200 | cobweb only | n/a | 0 | cobweb 7/9 |
| a1 | 0.10 | 0.15 | 3 | 600 | 400 | nomold+cobweb | 0 | 0 | cobweb 1/9 |
| a2 | 0.10 | 0.15 | 3 | 300 | 200 | nomold+cobweb | 0 | 0 | cobweb 1/9 |
| a3 | 0.15 | 0.15 | 4 | 600 | 400 | nomold+cobweb | 0 | 0 | cobweb 6/9 |
| a4 | 0.15 | 0.15 | 3 | 600 | 400 | nomold+cobweb | 0 | 0 | cobweb 6/9 |
| a5 | 0.15 | 0.15 | 3 | 300 | 200 | nomold+cobweb | 0 | 0 | cobweb 7/9 |

Grid a6-a10 was killed unfinished. Green/teal results at s_min 0.15 were never measured (only cobweb+nomold were run), so s_min 0.15 is not shown to be safe for green.

Observations (unverified, from the buggy engine):
- Defaults already gave 0 false alarms on the 17-day CAM1 run.
- Cobweb misses at default: the white rule's neutrality test (sub-cell saturation < s_min) rarely passes on a partly covered sub-cell; s_min 0.15 lifted cobweb from 1/9 to 6/9. The 1 mm/day cobweb runs stay missed (expected, per README).
- Cobweb start-position labels (centre/edge/corner) do not appear to move the cobweb (generator `setup_event` uses the mycelium patch centre), so cobweb position results would not be independent replicates.
- Design 8.2 item 5 says synthetic data must not tune the five parameters; this tuning was done at the requester's explicit instruction.
