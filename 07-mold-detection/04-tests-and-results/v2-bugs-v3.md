# molddet2 v2.1: issues found during the v3 (CAM3-5) evaluation (18 Dec 2026)

No code was edited (molddet2, synth, ground truth). Frozen config `03-code/configs/tuned-cam1.yaml`, SHA-256 `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`. Evidence paths are under `04-tests-and-results/synthetic-v3-run/`. Scores are in `synthetic-v3-evaluation.md`.

## 1. CRASH: `ValueError` in the v2.1 mushroom guard (severity high, deterministic)

Where: `03-code/molddet2/analysis.py` line 116 (inside `_white_regions`), `if reg in rejected:`. `rejected` is a list of `Region` objects (lines 103 to 108, v2.1 item 8). `Region` is a dataclass holding numpy arrays (`mask`, `support`), so `in` falls back to the generated `__eq__` and compares arrays; Python then asks for the truth value of an array: `ValueError: The truth value of an array with more than one element is ambiguous. Use a.any() or a.all()` (`File "<string>", line 28, in __eq__`).
When it triggers: the guard (`_cap_outgrows_limit`) rejects at least one region in a frame and the loop at line 115 reaches a region that is not the first element of `rejected`, or compares a region with a different one in the list. A single rejected region compared with itself short-circuits on identity, which is why the 21 v2.1 unit tests (one region at a time) never hit it.
Evidence: 6 of 32 cobweb runs crash, all CAM3, all after cobweb start: `cobweb_bare_sharp_20mm_centre` (stopped after 391 of 408 frames), `cobweb_bare_soft_20mm_corner` (390), `cobweb_bare_soft_40mm_centre` (293), `cobweb_bare_soft_40mm_centre_wB` (353), `cobweb_bare_soft_5mm_corner` (407), `cobweb_myc_soft_10mm_corner` (345). Each run folder has `engine_crash.txt` with the same traceback; the CLI exits with code 1, leaving the frame log truncated. `cobweb_bare_sharp_20mm_centre` also crashed identically in a first aborted launch (deleted), so it is reproducible. No crash on the 17 no-mold runs, 20 green runs, 4 white controls or the other 26 cobweb runs.
Consequence: the detector process dies on a growing round patch while another region exists; as built, the only mitigation is an external restart, and the same frame would crash again. Suggested fix direction (not applied): test membership by identity (`any(reg is r for r in rejected)`) or store ids/indices.

## 2. DEGRADED (RATE_STARVED) on daily watering (design limit, not a code defect)

Evidence: `CAM5/nomold_B_17d/log/CAM5_frames.csv` frames 25 to 93 (69 frames) all `DEGRADED`, message `RATE_STARVED: too few OK frames for growth rates`; `CAM3/nomold_C_17d` 62 frames (45 then 17 h), `CAM3/nomold_B_17d` 52 (40 then 12), `CAM4/nomold_B_17d` 17. Model-A runs 0 to 0.5 %. Cause (`detector.py` lines 40 to 54): fewer than `starvation.min_points` 4 OK frames in a 12 h half window for more than `starvation.degraded_hours` 24 h. With watering every day, 10 to 18 h decay and fog, the OK frames are scarce, and the first block starts right after the baseline period. Light level is not the driver (nomold_E gentle/A 0.0 %, nomold_D old/B 13.0 %).
Effect: 4 of 5 daily-watering runs exceed the pre-registered 5 % DEGRADED limit (12.7 to 17.2 %). Alarms outrank DEGRADED in `system.PRIORITY`, but whether growth-rate rules can still raise an alarm while starved was not tested here.

## 3. PROBABLE_MUSHROOM on soft cobweb (v2-bugs item 1 recurs)

13 of 28 soft cobweb runs have PROBABLE_MUSHROOM cells with true cobweb area and no cap in the cell (69 cell-frames; max 15 in `cobweb_bare_soft_10mm_edge`, 12 in `cobweb_myc_soft_20mm_corner`); 0 in the 4 sharp runs. Evidence: `CAM3/<run>/log/CAM3_cells.csv` label column against `masks.npz cell_area_mm2` and `mushroom_truth.json`. The attribution is cell-level and coarse. Effect: a region labelled mushroom is not WATCH, so the cobweb WATCH is suppressed for those frames. Item 8 of v2.1 limits the label for a growing patch only by size and growth, not by a soft edge.

## 4. Watering pause share unchanged (observation)

SUPPRESSED_WATERING is 28.9 % of the healthy model-A run (CAM3 nomold_A), 30.5 % over all runs, versus 31 to 34 % in v2b. It is now reported as PAUSED_WATERING (35.5 % of healthy-run frames) rather than DEGRADED. Within the pre-registered budget (C3 pass) but the model-A runs use 114 to 124 frames of a 126 to 134 budget. Whether it is acceptable depends on real watering.

## 5. Fog gate partial (observation)

REJECT_FOG on 286 of 660 fog-window frames (43 %). The rest of the fog-window frames are low-fog edge frames in OK or suppressed status; no re-anchor happened in any healthy run. Which of the remaining fog frames were analysed was not examined.

## 6. Harness notes (evaluate2.py, not molddet2)

- The harness used to abort the whole batch when one engine run failed; v3 now records the crash, scores the partial log, and flags it.
- In mycelium-backdrop cobweb runs 2 to 6 WATCH frames occur before the cobweb exists (white anomaly on the backdrop patch), so time-to-WATCH from the cobweb start is partly not cobweb; `watch_frames_before_start` is in the JSON and in the cobweb table.
- C4b passed vacuously (0 re-anchors in healthy runs).

---

# Addendum: molddet2 v2.2 regression check on the same v3 data (18 Dec 2026)

Re-score in `synthetic-v3-evaluation-v2.2.md` (runs `synthetic-v3-run-v2.2`, `synthetic-v3-run-nocasing-v2.2`). No code, config or ground truth edited. Status of the three bugs above on this data (regression check, not independent evidence): item 1 (crash) 0 of 69 runs crash, fixed on this data; item 3 (PROBABLE_MUSHROOM on soft cobweb) C6b 0 cell-frames, fixed by that definition; item 2 (DEGRADED/RATE_STARVED) DEGRADED max 0.5 % on healthy runs, fixed by label, see section 8. Items 4 to 6 are unchanged (paused frames identical, fog 286/660, C4b still vacuous).

## 7. WATCH shown on paused (SUPPRESSED_WATERING) frames (minor, new on this data)

Evidence: `synthetic-v3-run-v2.2/CAM3/nomold_D_17d/log/CAM3_frames.csv` lines 225 to 227 (2026-03-10 07:00 to 09:00): `frame_status=SUPPRESSED_WATERING`, `card_status=FAIL:uniformity`, `n_green_active` 47 to 50, `n_white_active` 0, `n_flagged_regions` 0, but `system_status=WATCH` with `message="paused for watering (expected, not a fault)"`. In v2.1 the same frames had no WATCH (0 WATCH lines in that log). It is a single healthy-run episode, never an alarm (`alarm_latched` 0), but the status contradicts the message, and with n_green_active > 0 it is not obvious what raised WATCH. Not investigated in code. Counted as 1 WATCH episode (0.41/wk) on nomold_D in the v2.2 tables. A WATCH tier was never pre-registered as a healthy-run criterion.

## 8. C2 pass is largely a status relabel (observation)

Healthy-run PAUSED_WATERING system share rose from 35.5 % to 39.8 % while DEGRADED fell from 6.3 % to 0.1 %; SUPPRESSED_WATERING frame counts are identical (1,279). The RATE_STARVED stretches are now reported as paused, not degraded. Whether a real operator would consider 40 to 53 % paused time on daily-watering beds acceptable was not tested, and whether growth-rate alarms can fire in those stretches remains untested.

## 9. Residual PROBABLE_MUSHROOM cell-frames in cobweb runs (observation)

32 cell-frames in 4 cobweb runs (`CAM3/cobweb_myc_sharp_5mm_centre` 18, `cobweb_bare_soft_40mm_corner` 9, `cobweb_myc_sharp_20mm_centre` 4, `cobweb_bare_soft_5mm_corner` 1), from `<run>/log/CAM3_cells.csv`, label column. C6b's cell definition does not count them (cap present in the cell or no true cobweb area in the cell); not attributed further. v2.1 had 237.
