# CAM1 tuning log (attempt 2: fixed molddet2, v2b data)

Date 17 Dec 2026. Supersedes `tuning-log-abandoned.md` (buggy engine, never quote).
Data: `synthetic-v2b-data/CAM1` ONLY (seed 101; 4 no-mold runs + 12 mold-plus-mushroom runs). CAM2 was not opened, run or read at any point in tuning.
Engine: `molddet2` after the code-review-v2 fixes, not edited. Generator, ground truth, scoring rules: not edited.

## Changes made to the harness (evaluate2.py only; original saved by diff, behaviour of the metrics untouched)
1. Defaults now point at `synthetic-v2b-data` / `synthetic-v2b-run` / `synthetic-v2b-harness-report.md`.
2. `--card-rects card_rects.yaml` (default): for each camera, `DATA/CAMn/card_rects.yaml` (same key names as the config: `grid.exclude_cells`, `card.mode`, `card.white_rect`, `card.black_rect`) is merged into a derived per-camera config together with `input.cameras`. The SHA-256 is taken on the original frozen file, never on the derived copy. CAM1 and CAM2 have different card pixels, so this is required.
3. `--events-name` (default `events.csv`; `events_no_casing.csv` = casing-missing variant) is passed to the engine as `--events` per scenario.
4. `--jobs N` runs scenarios in parallel; v1-compare off by default (v1 data has no card; v1 is compared on the v2b data instead, see the evaluation).
5. `config_for_camera` and `evaluate_camera` got the arguments for 2 to 4. No change to `score_sequence`, the statistics, or the report layout.
Tuning driver: `tuning/tune_v2b_cam1.py` (calls the same `evaluate_camera`, CAM1 only, changes only the five keys on top of `configs/v2.yaml`). Raw one-line results: `tuning/tune-runs.log`.

## Protocol
Only five keys vary: `green.s_min`, `green.f_G`, `white.k_w`, `region.A_min`, `white.g_on`. Everything else is `configs/v2.yaml` (with the CAM1 card). Goal as given: fewest false-alarm episodes on the 17-day no-mold run and the three card-fault runs first, then as many mold events detected as possible. Detection counts any alarm after the event start (the harness rule); false alarm = alarm episode before event start in a no-mold run, or any episode in a no-mold run. With 12 mold events (4 per substrate) one event is 8 percentage points: the detection numbers are coarse.
Columns: FA = alarm episodes in that no-mold run (17 d, 408 frames each; the four runs together are 9.7 camera-weeks). Pre-onset FA = alarm episodes before frame 24 in the 12 mold-plus-mushroom runs (all 0). Detection counts are events detected / 4 for each substrate (2 speeds x 2 positions).

| label | s_min | f_G | k_w | A_min | g_on | FA 17d | FA dirty | FA removed | FA shadow | pre-onset FA (12 mold runs) | green_peat | green_mycelium | cobweb | all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| t00 | 0.1 | 0.15 | 4 | 600 | 400 | 0 | 0 | 1 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s15 | 0.15 | 0.15 | 4 | 600 | 400 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s20 | 0.2 | 0.15 | 4 | 600 | 400 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 2/4 | 10/12 |
| k3 | 0.1 | 0.15 | 3 | 600 | 400 | 0 | 0 | 1 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| a300g200 | 0.1 | 0.15 | 4 | 300 | 200 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 1/4 | 9/12 |
| s15k3 | 0.15 | 0.15 | 3 | 600 | 400 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| f10 | 0.1 | 0.1 | 4 | 600 | 400 | 0 | 0 | 1 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| f20 | 0.1 | 0.2 | 4 | 600 | 400 | 0 | 0 | 1 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s15a300g200 | 0.15 | 0.15 | 4 | 300 | 200 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 1/4 | 9/12 |
| s12 | 0.12 | 0.15 | 4 | 600 | 400 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s25 | 0.25 | 0.15 | 4 | 600 | 400 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 2/4 | 10/12 |
| s20k6 | 0.2 | 0.15 | 6 | 600 | 400 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s20g800 | 0.2 | 0.15 | 4 | 600 | 800 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 1/4 | 9/12 |
| s20A1200 | 0.2 | 0.15 | 4 | 1200 | 400 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s20k6g800 | 0.2 | 0.15 | 6 | 600 | 800 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s20k6g800A1200 | 0.2 | 0.15 | 6 | 1200 | 800 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s15k6g800 | 0.15 | 0.15 | 6 | 600 | 800 | 1 | 0 | 1 | 1 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| g800 | 0.1 | 0.15 | 4 | 600 | 800 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| A1200 | 0.1 | 0.15 | 4 | 1200 | 400 | 0 | 0 | 1 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| k6g800A1200 | 0.1 | 0.15 | 6 | 1200 | 800 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s08 | 0.08 | 0.15 | 4 | 600 | 400 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 1/4 | 9/12 |
| s08g800 | 0.08 | 0.15 | 4 | 600 | 800 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s06g800 | 0.06 | 0.15 | 4 | 600 | 800 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s08g800k3 | 0.08 | 0.15 | 3 | 600 | 800 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s08g800A300 | 0.08 | 0.15 | 4 | 300 | 800 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s05g800 | 0.05 | 0.15 | 4 | 600 | 800 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s08g200 | 0.08 | 0.15 | 4 | 600 | 200 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 1/4 | 9/12 |
| s08g300 | 0.08 | 0.15 | 4 | 600 | 300 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 1/4 | 9/12 |
| s08A300 | 0.08 | 0.15 | 4 | 300 | 400 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 1/4 | 9/12 |
| s08k3 | 0.08 | 0.15 | 3 | 600 | 400 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |
| s07 | 0.07 | 0.15 | 4 | 600 | 400 | 0 | 0 | 0 | 0 | 0 | 4/4 | 4/4 | 0/4 | 8/12 |

## What the sweeps show
- Defaults (t00): 0 false alarms on the clean 17-day run, dirty-card and shadow runs; 1 on the card-removed run (a white alarm about 1.5 days after the card returns, day 11, at fruiting; mushroom-class, see the evaluation). Green 8/8, cobweb 0/4.
- Raising `s_min` (the earlier hint) does lift cobweb (0.20 and 0.25: 2/4) but green is unaffected (4/4 and 4/4 from 0.05 to 0.25) and it costs false alarms: from 0.12 upward the clean 17-day run and the shadow run each get a white alarm (days 8 to 9, large regions of 9 to 36 sub-cells whitening at the start of fruiting). So the earlier hint holds for cobweb recall and is wrong as a free lunch: it trades a white false alarm for the cobweb events. At 0.15/0.20/0.25 the false alarms on the 17-day run are 1 each.
- `f_G` 0.10 / 0.15 / 0.20: no effect on any CAM1 number (green events are large and strongly green).
- `k_w` 3 / 4 / 6, `A_min` 300 / 600 / 1200: no useful movement on their own; `k_w` 6 or `g_on` 800 removes cobweb detection (0/4 or 1/4).
- `s_min` 0.08 is the only setting with 0 false alarms in all four no-mold runs AND any cobweb detection (1/4). It is fragile: 0.07 gives 0/4 cobweb, 0.10 gives 0/4 cobweb and 1 false alarm in the removed-card run, 0.12 gives 3 false alarms. One cobweb event separates 0.08 from 0.07 (the neighbours 0.07 and 0.10 both lose it). Do not read this as a robust optimum.
- `g_on` 800 with `s_min` 0.10 also cleans the removed-card run (0 FA everywhere) but loses the cobweb event (g800: 0/4); `g_on` 200/300 at `s_min` 0.08 detect the same single cobweb event as 400.
- Ties at 0 FA and 9/12: s08, s08g200, s08g300, s08A300. The choice among them is arbitrary; I took the one that changes only one key and stays at the design defaults for the other four (smallest departure from the design).

## FREEZE (before CAM2 was touched)
Final tuned values: `green.s_min = 0.08`, `green.f_G = 0.15`, `white.k_w = 4`, `region.A_min = 600`, `white.g_on = 400`.
File: `03-code/configs/tuned-cam1.yaml` (= `configs/v2.yaml` with the CAM1 card rectangles and `exclude_cells: [r5c3]` filled in and the five values above; diff against v2.yaml shows only those lines).
SHA-256: `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`
CAM2 has been neither run nor read at this point. After this line nothing in the config changes.

## After the freeze
CAM1 final scoring (tune stream, same frozen file, `--frozen-hash` enforced): 0 alarm episodes in the four no-mold runs, 9/12 mold events detected. CAM2 (test stream, run once with the frozen hash, both event variants): see `synthetic-v2-evaluation.md`. No value was changed after seeing CAM2. Final-run driver: `tuning/final_runs.sh`; per-camera raw reports `synthetic-v2b-harness-report-CAM{1,2}[-nocasing].md` and JSON `synthetic-v2b-results-*.json`.
