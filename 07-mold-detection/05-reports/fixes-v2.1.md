# molddet2 v2.1 fixes (items 1-6 and 8 of diagnosis-cobweb-suppression.md)

17 Dec 2026. Code in `03-code/molddet2`, tests in `03-code/tests/test_v21_fixes.py` (21 tests, written first, then the fixes). No [TUNED] value changed. `synth/` and `evaluate2.py` untouched. No CAM1/CAM2/v2b data was run; all tests feed small hand-made frames straight into `detector.process_frame`. No frozen-config rescoring was done: effects on recall, delay and false alarms are NOT measured.

## Per-item status

| # | Item | Status | Where | Test (mutation check: reverting the fix makes it fail) |
|---|---|---|---|---|
| 1 | `PAUSED_WATERING` status; stale timer off inside a pause up to `watering.max_hours` | done | `detector._paused/_degraded_reason`, `system.camera_status(paused=)`, PRIORITY (below WATCH, above BASELINE_BUILDING) | `test_expected_watering_pause_is_paused_not_degraded`, `test_stale_timer_...`, `test_camera_status_paused_...`; mutation: both fail |
| 2 | One-sided recovery | done | `gates.watering_recovered`; on timeout a brighter bed no longer wipes white state (it counts as recovered) | `test_recovery_is_one_sided`, `test_watering_ends_when_the_bed_brightens_...`; mutation: both fail |
| 3 | Fog before card health; no fallback frames in references | done | `framegates.fog_gate` called first in `detector.process_frame`; fallback frames analysed (WATCH only) but ring restored; global-event gate skipped on card-mode fallback frames so the re-anchor buffer never takes them | `test_fog_is_checked_before_card_health`, `test_fallback_frames_never_enter_the_references`; mutation: both fail |
| 4 | Gate reference from all valid card readings | done | new `state.card_hist` (persisted, 24 h), `refstore.gate_reference(..., hist)`, `hist_add`; ring rows only as fallback for old state | `test_gate_reference_uses_card_history_...`, `test_suppressed_frames_feed_...`, `test_lighting_swing_...`; mutation: first and third fail |
| 5 | Green rule runs during pauses | done | `analysis.analyse_green_only`, `watering.green_runs` (default true); white, ring, casing reference frozen | `test_green_alarm_is_raised_during_a_watering_pause`, `test_pause_does_not_touch_white_state_or_references`, off-switch test; mutation: fails |
| 6 | White is WATCH-only | done | `white.alarm_policy: watch_only` (default; `alarm` keeps the old stage policy), message "white anomaly: inspect ...", label stays `WATCH` | `test_flagged_white_is_watch_in_every_stage...`, `test_growing_white_patch_gives_a_white_anomaly_watch_never_an_alarm`, config validation |
| 7 | White neutrality decoupling | NOT done (as instructed) | | |
| 8 | Mushroom guard | done | `analysis._cap_outgrows_limit`; keys `mushroom.growth_max` 400, `growth_diam_mm` 30, `growth_diam_hard_mm` 50 | `test_real_caps_still_read_as_probable_mushroom` (existing sharp-disc mushrooms, still PROBABLE_MUSHROOM), `test_round_sharp_patch_that_keeps_growing_...` (at most 12 frames as mushroom, none in the last 30); mutation: fails |

Docs: `defaults.yaml` tags marked `[v2.1 item n]`; `design-v2.md` sections 3.1, 5.5 and new 10.1 change log (marked v2.1).

## Deviations and caveats

- Item 6: label is `WATCH` with the "white anomaly" message (no new label string), so logs, `status.json` and `evaluate2.py` need no change. Four older tests that expected `ALARM_WHITE` now set `white.alarm_policy: alarm` explicitly (legacy behaviour kept available).
- Item 3: the gate reference no longer includes `bed`; fog also no longer updates the card-fault timer, so a card permanently under fog shows up as DEGRADED by the stale timer, not by the 24 h card timer. In fallback frames global events are not evaluated at all (the bed-referenced normalisation hides them anyway). A long card fault lets the ring age out, after which frames become REJECT_NOCARD.
- Item 4: the lighting jump is still compared with the 24 h reference (not a 3-6 h one); only the source of readings changed. Readings from frames that fail tint/lighting are not added.
- Item 5: during a pause `status.json` flagged regions still come from the last OK frame; the alarm latch is updated. Wet-casing hue behaviour is unverified (design 3.1 notes a rung-2 check is required before claiming a green-delay gain).
- Item 8: the plan's "cap must persist several frames" was not implemented. A rejected cap is only unsubtracted (the raw cap measurement stays in the ring so the rejection is sticky); a real cap growing fast above 30 mm for a day would now be WATCH instead of PROBABLE_MUSHROOM (WATCH-only policy makes this harmless for alarms). The three new thresholds are unmeasured [JUDGE] values.

## Suite result

`pytest -q --cov=molddet2` on the whole `03-code/tests` folder (venv `03-code/.venv`): **285 passed, 0 failed** in 360 s. molddet2 coverage 97 % (1697 statements, 51 missed). An earlier run, before the CAM3 helper's `synth.scenarios_v3` existed, could not collect `test_synth_v3.py`; it is included now. Largest source file: `analysis.py`, 236 lines.
