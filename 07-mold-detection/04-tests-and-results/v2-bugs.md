> SUPERSEDED (review fix L6): bugs found in attempt 2; fixed in v2.1/v2.2 (`05-reports/fixes-v2.1.md`, `fixes-v2.2.md`; later bugs in `v2-bugs-v3.md`). Historical.

# molddet2: issues found during the attempt-2 evaluation (17 Dec 2026)

No code was edited. Items are ranked by how much they affect the detector. Evidence paths are under `04-tests-and-results/`; run folders hold the full logs.
Frozen config used: `03-code/configs/tuned-cam1.yaml`, SHA-256 `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`.

## 1. A round cobweb patch can be labelled PROBABLE_MUSHROOM (design-level, maybe a defect)
Evidence: `synthetic-v2b-run/CAM2/moldmush_cobweb_10mm_centre/log/CAM2_regions.csv` and `CAM2_cells.csv`. At 2026-03-03 03:00, 04:00 and 05:00 UTC (frames 51 to 53) region 1 (1 sub-cell, 787 to 828 mm2) has `n_caps = 1` and label `PROBABLE_MUSHROOM`. The labelled cell is `r2c4` (x 320-400, y 160-240), which holds the cobweb centre (360, 200). `mushroom_truth.json` lists no cap in that cell (nearest caps at (387, 71) and (303, 135), others far away). So the disc test (circularity >= 0.6, 10 to 80 mm, sharp rim) accepted a cobweb disc as a cap. A real cobweb patch is usually irregular, so this may be a synthetic artefact; but the generator draws every cobweb as a clean disc, which is exactly the shape the rule is built to excuse. Effect here: the one region that could have been the cobweb alarm was suppressed for 3 h at the moment it was large enough to count. Not proven to be the cause of the cobweb misses (see 2).

## 2. The white rule almost never activates on the synthetic cobweb (sensitivity, not a code defect)
Evidence: CAM2 `moldmush_cobweb_3mm_centre`: true cobweb area grows 164 to 1,746 mm2 (onset at A_min 600 = frame 86), yet `n_white_active` in `log/CAM2_frames.csv` never exceeds 1 and the largest region ever formed is 435 mm2 (below A_min 600). `moldmush_cobweb_10mm_centre`: true area 3,765 mm2 at the end, `n_white_active` max 1, one region (see 1). 7 of 8 cobweb events (CAM1 3 of 4 missed, CAM2 4 of 4 missed) end with no alarm. Plausible causes: the cobweb alpha in the generator is low so the per-sub-cell brightness step stays below `k_w` x sigma, and the neutrality test (`s_min`) fails on partly covered sub-cells; both were swept (see `tuning-log.md`) without a setting that both detects cobweb and stays clean on the 17-day run.

## 3. Watering suppression is very frequent, and DEGRADED follows it (operational, check against real watering)
Evidence (CAM1, frozen config, `synthetic-v2b-run/CAM1/*/log/CAM1_frames.csv`): `SUPPRESSED_WATERING` is 1,088 of 3,216 frames (34 %). In `nomold_card_17d` (healthy card) `DEGRADED` is 116 of 408 frames (28 %), and each watering ends in the message "no OK frame for 7.0 h" because suppression lasts 7 h or more while `alarm.stale_hours` is 6. CAM2: 994 of 3,216 suppressed (31 %), `nomold_card_17d` 119 of 408 degraded. This is consistent with the generator (8 waterings in 17 days with 8 to 13 h decay times), but it means about a quarter of the time the system reports DEGRADED and cannot raise a new alarm. Delays of 16 to 34 h on green are partly this. Real watering schedules and the real `watering.drop` behaviour decide whether it is acceptable.
Checked and fine: in all 32 frozen runs (2 cameras x 16 scenarios) there is no frame with `alarm_latched = 1` and a status that does not start with `ALARM`, so the earlier DEGRADED-hides-alarm defect did not recur.

## 4. Scoring harness caveats (evaluate2.py, not molddet2)
- With a single event in the run the harness counts any `ALARM_*` after the event start as a detection and does not check the alarm type (`multi` is false). I checked by hand with `tuning/analyze_v2b.py`: all 17 detections (CAM1 9, CAM2 8) are the right type (GREEN for green runs, WHITE for the one cobweb) and sit on cells with true mold, none on mushrooms.
- Detection delay is measured from the A_min truth onset; negative values (-6 h, -1 h) mean the alarm came before the true area reached A_min, not that time ran backwards.
- The four no-mold runs share the v2 disturbance timeline (same fog, watering and AE steps), so their camera-weeks are not independent; the false-alarm rate is quoted on the one healthy 17-day run.

## 5. Not a defect, recorded so it is not rediscovered
At defaults and at every `s_min` of 0.12 or more, the healthy 17-day run and the shadow run raise one WHITE alarm each at the start of fruiting (frames 172 and 209, 4 to 5 of 12 caps in flagged cells, regions of 9 to 36 sub-cells). The white rule cannot tell the colour change of a fruiting bed from cobweb at the higher neutrality setting. At the frozen `s_min` 0.08 this does not happen on CAM1 or CAM2.
