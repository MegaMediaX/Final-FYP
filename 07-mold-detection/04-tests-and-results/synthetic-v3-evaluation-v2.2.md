# Synthetic v3 (CAM3-5) re-score of molddet2 v2.2: REGRESSION CHECK, not independent evidence

18 Dec 2026. **This is a regression check on data that has already been seen.** CAM3 was scored once for v2.1 and the three v2.2 fixes were written after reading its failures, so a pass here shows that the three bugs are fixed on the data that exposed them. It does not show that v2.2 generalises: no fresh data, no new beds, no real images. Nothing was tuned and no pass here should be quoted as validation.

Setup (identical to the v2.1 run, `synthetic-v3-evaluation.md`): harness `03-code/evaluate2.py --v3` (same flags and launcher as `synthetic-v3-run_all.sh`, only the output paths differ), frozen config `03-code/configs/tuned-cam1.yaml` SHA-256 `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d` (verified unchanged, enforced with `--frozen-hash`), data `synthetic-v3-data` (manifest.csv SHA-256 `5935440a...c025b0`, same as v2.1), 69 scenarios, pre-registered criteria and tables unchanged. molddet2, synth and ground truth were not edited. Note: `evaluate2.py` has SHA-256 `da63e48e...99d63`; the v2.1 `_hashes.txt` recorded `f870631b...` before the post-launch patch described in the v2.1 report (section 3), so this is the same patched scorer v2.1 was finally scored with, not a new change (not re-verified byte for byte against a stored copy). Every scenario ran once with casing events (`synthetic-v3-run-v2.2`) and the 13 no-mold scenarios once more without casing events (`synthetic-v3-run-nocasing-v2.2`, `events_no_casing.csv`). Log `synthetic-v3-progress-v2.2.log`, raw `synthetic-v3-results-v2.2.json` and `synthetic-v3-results-nocasing-v2.2.json`, generated tables `synthetic-v3-tables-v2.2.md`. The v2.1 files were not overwritten.

## 1. Criteria, v2.1 vs v2.2 (same data, same config)

| id | criterion | v2.1 | v2.2 |
|---|---|---|---|
| C0 | no engine crash | **FAIL**, 6/69 crashed | **PASS**, 0/69 crashed, no `engine_crash.txt` anywhere, all 6 formerly crashing runs reach their last frame |
| C1 | no-mold alarms = 0 (3 independent beds) | PASS, 0 in 7.29 cw, CI [0, 0.51]/wk, upper 0.41 | PASS, identical numbers |
| C1b | alarms on all 17 non-mold runs | PASS, 0 in 41.29 cw, upper 0.07/wk | PASS, identical |
| C2 | healthy DEGRADED <= 5 %, every run | **FAIL**, 6/10 pass, max 17.2 %, mean 6.3 % | **PASS**, 10/10, max 0.5 %, mean 0.1 % |
| C3 | paused <= physical budget | PASS, 1,279 vs 1,658 | PASS, identical (paused frames per run unchanged) |
| C4a | REJECT_FOG on fog frames | PASS, 286/660 | PASS, 286/660 |
| C4b | fog re-anchors = 0 | PASS (vacuous, 0 of 0) | PASS (vacuous, 0 of 0) |
| C5a | green recall | PASS, 18/18 CI [0.81, 1.00] | PASS, 18/18 CI [0.81, 1.00] |
| C5b | green median delay < 19 h | PASS, 4 h (-5 to 21) | PASS, 4 h (-5 to 21) |
| C5c | no green on wet casing | PASS (2 runs) | PASS (2 runs) |
| C6a | cobweb WATCH recall (reported) | 27/32 (0.84) [0.67, 0.95]; primary soft 22/25 [0.69, 0.97] | 27/32 (0.84) [0.67, 0.95]; primary soft 22/25 [0.69, 0.97] |
| C6b | PROBABLE_MUSHROOM on soft cobweb = 0 | **FAIL**, 69 cell-frames in 13/28 soft runs | **PASS**, 0 cell-frames in 0/28 soft runs |
| C6c | cobweb never alarms | PASS, 0 in 32 | PASS, 0 in 32 |
| C7 | white-evaluable share (reported) | median 42.9 % (32.4 to 53.7) | identical |
| C8 | mushrooms wrongly alarmed = 0 | PASS, 0/793 | PASS, 0/793 |

The pre-registered pass/fail outcomes are 3 FAIL to 0 FAIL. The two numeric criteria that did not move (C1 false alarms, C5 green) are identical to the last digit, as expected for changes aimed at other paths.

## 2. Requested side-by-side numbers

| quantity | v2.1 | v2.2 |
|---|---|---|
| C0 crashes | 6 of 69 (all cobweb, CAM3; stopped at frames 293 to 407 of 408) | 0 of 69 |
| C2 DEGRADED, model B runs (5) | 12.7, 13.0, 15.2, 17.2, 4.2 %; mean 12.5 % | 0.0, 0.0, 0.0, 0.2, 0.0 %; mean 0.08 %, max 0.2 % |
| C2 DEGRADED, model A runs (5) | 0.0 to 0.5 %, mean 0.1 % | 0.0 to 0.5 %, mean 0.1 % (unchanged) |
| C6b PROBABLE_MUSHROOM cell-frames on soft cobweb (cobweb cell, no cap) | 69 (max 15, `bare_soft_10mm_edge`) | 0 |
| (all PROBABLE_MUSHROOM cell-frames in cobweb runs, any attribution) | 237 | 32 in 4 runs (`bare_soft_40mm_corner` 9, `bare_soft_5mm_corner` 1, `myc_sharp_20mm_centre` 4, `myc_sharp_5mm_centre` 18), none counted by C6b |
| cobweb WATCH time, soft primary, hours from true area 600 mm2 | recall 22/25, median 8 h (min -18, max 47, n=22) | recall 22/25, median 5 h (min -18, max 47, n=22) |
| by speed 5/10/20/40 mm/day (median h) | 11 / 12 / 8 / 4 | 5 / 10 / 4 / 2 |
| WATCH frame index per run | 5 crashed runs had it | identical WATCH frame on all runs that completed in v2.1; the crashed ones now produce one (`40mm_centre` attributed WATCH at 268 where v2.1 had none after crash) |
| green/teal detection, delay | 18/18, median 4 h, max 21 h | 18/18, median 4 h, max 21 h, every run identical |
| false alarms (ALARM_* on no-mold, controls, pre-event) | 0 in 41.29 cw | 0 in 41.29 cw (same without casing: 0 in 7.29 cw independent, upper 0.41/wk) |
| PAUSED share, frame_status SUPPRESSED_WATERING, healthy runs | 31.3 % | 31.3 % (all runs 30.5 -> 30.3 %) |
| PAUSED_WATERING system status, healthy runs | 35.5 % | 39.8 % (see 3) |
| mushrooms wrongly alarmed | 0 of 793 | 0 of 793 |

No-casing variant: 0 alarms on all 13 no-mold beds; DEGRADED 0.0 to 0.5 % except `nomold_card_removed`/`card_dirty`/`card_shadow` (card faults, not in C2); independent beds 0 in 7.29 cw, upper 0.41/wk (v2.1 same alarms, DEGRADED up to 17.2 %).

## 3. Differences that are not clean gains

- **Time moved, not removed.** The healthy-run PAUSED_WATERING system share rose 35.5 % to 39.8 % (model B 37.1 to 45.5 %, e.g. `nomold_C` 43.1 to 53.2 %) because the starved stretches that used to read DEGRADED now read PAUSED_WATERING. The underlying frame_status counts (SUPPRESSED_WATERING 1,279 frames) are unchanged. In plain terms, the C2 pass is a relabelling plus whatever v2.2 changed in the starvation rule; the number of frames the system cannot analyse did not fall. I did not check whether growth-rate rules could still alarm during those stretches (same open question as v2.1).
- **Card faults.** `nomold_card_removed` DEGRADED 12.3 % to 5.9 %, `card_shadow` 5.9 % to 5.6 %. Not pre-registered criteria; reported only.
- **WATCH episodes.** Healthy runs now show 3 WATCH episodes (v2.1: 2 in 24.3 cw): new one on `CAM3/nomold_D_17d` (3 frames, 10 Mar 2026 07:00 to 09:00, see `v2-bugs-v3.md` section 7). `white_fruiting` 6 to 5 episodes but 67 to 74 WATCH frames (4 caps in WATCH cells either way). Neither is an alarm.
- **C6b scope.** The criterion counts a cobweb cell with true cobweb area and no cap in the cell; 32 other PROBABLE_MUSHROOM cell-frames remain in four cobweb runs, outside that definition (cells with a cap, or no true cobweb area). They were not examined further, so C6b passes by its pre-registered definition, not necessarily by "no mushroom label near cobweb anywhere". The 5 cobweb runs with no WATCH (`bare_sharp_5mm_centre`, `bare_soft_10mm_centre`, `bare_soft_5mm_centre`, `bare_soft_5mm_centre_wB`, `myc_soft_5mm_corner`) are still missed; v2.2 did not change recall.

## 4. What this does and does not prove

Does: on the CAM3-5 streams that exposed them, v2.2 no longer crashes (0 of 69, including the 6 deterministic crashers), no longer reports DEGRADED above 0.5 % on any healthy run, and no longer labels soft cobweb as PROBABLE_MUSHROOM by the C6b definition, while the criteria that already passed (0 false alarms in 41.29 camera-weeks, 18/18 green and teal at the same 4 h median, 0/793 mushrooms alarmed, cobweb never alarms) are unchanged to the last digit.

Does not: show generalisation. The fixes were written after reading these failures on this exact data, so a pass is the minimum a fix should deliver. It is not a held-out test of v2.2, says nothing about new generator draws, other watering/lighting models, real cobweb, real mold, real cameras or hardware, and the C2 pass partly reflects a relabelling (3). A genuinely independent claim needs a fresh stream (new seeds and scenario draws) scored once, preregistered before looking.
