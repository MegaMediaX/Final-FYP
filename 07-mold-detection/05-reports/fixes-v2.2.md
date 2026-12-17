# molddet2 v2.2 fixes (items 1-3 of v2-bugs-v3.md)

18 Dec 2026. Code in `03-code/molddet2`, tests in `03-code/tests/test_v22_fixes.py` (19 tests, written first and seen failing, then the fixes). No [TUNED] value changed. `synth/` and `evaluate2.py` untouched. No CAM1/2/3 data was run: tests use small hand-made frames fed to `detector.process_frame`; the only CAM data read was the existing v3 result logs (read-only, C2 and C6b evidence). No frozen-config rescoring was done: effects on the v3 scores (C2 DEGRADED %, C6b PROBABLE_MUSHROOM cell-frames) are NOT measured.

## Evidence

- C0: reproduced with a fast growing round patch plus a second white patch in fruiting stage: `ValueError` at `analysis.py` line 116 (`reg in rejected` falls back to dataclass `__eq__` over arrays).
- C2: `CAM5/nomold_B_17d/log/CAM5_frames.csv` shows `oooooooooo` then 21 to 30 `SUPPRESSED_WATERING` frames per day; the ring only holds OK frames, so 12 h wall-clock windows held under 4 points. Reproduced in a unit test (6 OK + 18 watered hours per day): RATE_STARVED from day 2 to the end. A first fix on the valid-time axis alone still raised it for 27 frames in the first days (under 24 analysable hours of history), hence the warm-up rule.
- C6b: `CAM3/cobweb_bare_soft_10mm_edge/log/CAM3_regions.csv`: PROBABLE_MUSHROOM regions of 1300-2900 mm2 with `n_caps` 1, growth 700-1600 mm2/day, `diffuse` near 0. Cause: the cap-history growth test of v2.1 item 8 needs 24 h of cap history that does not exist for a new patch, and the rim test (at most 6 mm) accepts soft ramps of 5-9 mm.

## Per-item status

| # | Item | Status | Where | Test (mutation: reverting the fix makes it fail) |
|---|---|---|---|---|
| C0a | Guard compared regions by array equality | done | `analysis._white_regions` (identity test) | `test_guard_handles_a_rejected_region_next_to_another_region` (2 layouts); mutation: fails |
| C0b | One bad frame killed the whole run | done | `detector.process_frame` wrapper, `_finish(fault=)`, status `REJECT_ERROR`, `logging` ERROR with traceback | `test_exception_in_one_frame_is_degraded_logged_and_the_run_continues`, `test_frame_error_never_hides_a_latched_alarm`; mutation: fails |
| C2a | Starvation test counted watering gaps | done | `detector._track_pauses/_starvation`, `state.pauses`, `regions.valid_axis` | `test_daily_watering_does_not_raise_rate_starved`, `test_real_starvation_still_goes_degraded`; mutation (wall clock): first fails |
| C2b | Region growth windows blind across a pause | done | `regions.growth/history_index(pauses)`, threaded through `analysis` | `test_growth_windows_span_watering_pauses`, `test_pause_axis_is_identity_without_pauses`; mutation: fails |
| C2c | Safety: alarm outranks starved/degraded | verified, unchanged | `system.camera_status` | `test_alarm_outranks_starved_degraded`, `test_green_alarm_is_raised_while_rate_starved_under_daily_watering` (green alarm under daily watering) |
| C6b | Soft cobweb read as PROBABLE_MUSHROOM | done | `mushroom.soft_rim_mm` (3 mm), `mushroom.persist_frames` (4), region-growth term in `analysis._cap_outgrows_limit` | `test_soft_cobweb_halo_is_never_probable_mushroom` (5/6/14/24 px ramps, 0.3 and 0.7 px/frame), `test_softest_edge_...`, `test_real_caps_are_still_suppressed_...`, `test_synth_mushroom_pins_are_still_probable_mushroom`; mutations (rim, persistence): fail |

Docs: `design-v2.md` change log 10.2 (v2.2); `defaults.yaml` tags `[v2.2 ...]` on the new keys and `starvation.min_points`.

## Deviations and caveats

- C0: the error frame uses a new frame status `REJECT_ERROR` (starts with REJECT, so logs and `outputs` treat it as rejected). It is DEGRADED for that frame only; no persistent error counter. The state before the frame is kept (not partially updated); time advances so a rerun does not retry the same frame. The whole `_finish` path is not itself guarded.
- C2: not a gate change. `starvation.min_points`, `degraded_hours`, `half_window_h` are unchanged; only the time axis changed. Consequence: no RATE_STARVED verdict in the first 24 h of analysable history, and region growth now spans pauses, so rate rules can fire after a watering gap on points measured before and after it (a patch can grow unseen during the gap; the slope is the average over it). This changes growth values (and so white WATCH timing) in watered runs; not measured.
- C6b: `soft_rim_mm` 3 mm sits between synthetic pin rims (about 1-2 mm) and synthetic soft cobweb (5-15 mm ramps, 3-9 mm measured); real caps are unmeasured, so a blurred real cap falls back to WATCH, never to an alarm. Persistence delays a real cap's PROBABLE_MUSHROOM by 3 frames. A 4 px ramp (sharper than the synthetic range) can still read as a cap for up to 6 frames (test pins this). The synth pin fixture uses the generator's cap geometry (`synth.bed.cap_radius`, 1.2 px ramp) in white, because the generator's own tan caps are not white evidence on the flat test bed.
- A mistake during work: a mutation-check restore briefly overwrote my edits in four files with a stale copy; they were re-applied and re-verified (all mutation checks were redone from a correct backup).

## Suite result

`pytest -q --cov=molddet2 tests` (venv `03-code/.venv`, whole `03-code/tests` folder): **304 passed, 0 failed** in 427 s (285 before plus 19 new). molddet2 coverage **97 %** (1740 statements, 52 missed). Largest source file: `analysis.py`, 257 lines.
