# Code review v2: fixes applied to `molddet2`

Scope: `03-code/molddet2/` (package), `03-code/hf_check.py`, `03-code/configs/v2.yaml`, tests, `04-tests-and-results/hf-check-v2.md`. Not touched: `synth/`, `evaluate2.py`. No hardware, no network, evaluate2 not run on CAM2 data. Tuned values (`green.s_min`, `green.f_G`, `white.k_w`, `region.A_min`, `white.g_on`) unchanged. New and changed tests: `tests/test_v2_fixes.py`, `tests/test_v2_gates_rules.py`, `tests/test_v2_pipeline.py`, `tests/test_v2_hfcheck.py`, `tests/v2_helpers.py`. Result numbers (pass count, coverage) are in the last section.

Test-first note: each new test encodes the review's probe for its bug. I checked by mutation (put the old behaviour back) that the stale-rule test and the H3 unit test fail without the fix. The other tests were written against the review's reproduced behaviour but I did not keep a pre-fix copy of the code (no git), so I did not run each one red.

## Per-finding status

| Finding | Status | What changed / test |
|---|---|---|
| C1 DEGRADED hides alarm | Fixed | `system.camera_status`: a latched/active alarm outranks DEGRADED; `PRIORITY` puts alarms before DEGRADED across cameras. Degraded reason stays in `message`, new `degraded` flag in `FrameResult`, frames CSV (`degraded` column), `status.json` (top level and per camera `degraded`, `degraded_reason`). Action stays `inspect...`. Tests: `test_camera_status_alarm_outranks_degraded`, `test_latched_alarm_survives_dark_frames_in_log_and_status_json` |
| C2 logged watering blinds 24 h and wipes history | Fixed | `events.py`: `pre` falls back to the last OK frame's bed median when the short reference is missing. `framegates._watering`: bounded (new `watering.confirm_frames: 3`, tagged GUESS): a logged period ends after 3 frames when no darkening is visible (card mode) or no pre level exists. Timeout no longer empties the ring (`_reanchor` keeps the stored frames, wipes white state only). `alarm.stale_hours` 3 -> 6 (JUDGE; design said 3) so a 4 h fog run is not DEGRADED. Tests: pre fallback, no darkening (card and global), no prior frames, watering right after a gap, timeout keeps ring, 5 non-OK frames not DEGRADED. Existing global-mode watering test now asserts the bound |
| H1 card default / alarms without card | Fixed | `configs/v2.yaml` template is `card.mode: card` with placeholder rectangles (marked SITE, replace from calibration photo). `defaults.yaml` keeps `global` as the explicit fallback (needed so `load_config()` validates without rectangles) and its tag says so. Global mode: alarms are WATCH only (`FrameData.card_ok` is False), `card_status = GLOBAL_NO_CARD`, every message says "no card (global mode): alarms are WATCH only". Tests: `test_config_template_is_card_mode`, `test_global_mode_never_alarms_and_says_so`, `test_card_mode_green_alarm`. Existing pipeline alarm tests moved to card mode |
| H2 unknown stage white policy | Fixed | `analysis._label`: stage `unknown` is WATCH only like `case_run`; message says "no casing event logged". Test `test_white_without_casing_event_is_watch_only` (and fruiting still alarms) |
| H3 mushroom mask units | Fixed | `detector._normalise` returns a pixel image scaled with the same per-channel offset as `m` (`lin * exp(-o)`); gray-world image is kept only for the green hue test. Test `test_fallback_pixel_image_is_in_the_same_units_as_subcell_values` (fails with old code). Pipeline tests for sharp caps in card and global mode |
| H4 hf_check rule and text | Fixed | `hf_check.fires` uses the detector's rule (dilated support, F_G x a(s)); text no longer says growth is needed; `hf-check-v2.md` regenerated (no-mold fired 13/16 -> 9/16, green 11/11 -> 10/11 with the stricter area). Tests added |
| H5 chroma drift under AWB | Fixed | Chroma drift is checked only when `card.ae_locked`; with AWB on the tint gate guards. Test `test_chroma_drift_ignored_under_awb_checked_when_locked`, `test_awb_style_chroma_shift_does_not_fail_the_card` |
| M1 machines vanish with region | Skipped | Needs region matching by last label image and a longer-lived table; changes alarm/flag timing semantics, not a quick safe change. Latch hides it at system level |
| M2 frequent re-anchors in global mode | Partly | Global mode no longer alarms; re-anchor count is lower after C2. A fog gate without a card is a design change: skipped |
| M3 NaN reference as black | Fixed | `analysis._white_regions`: sub-cells without reference use the bed colour as background. No dedicated test (hard to isolate; covered by the existing white pipeline tests staying green) |
| M4 mixed units in ring (global mode) | Skipped | Needs storing raw mu and normalising on read through the detector and analysis; larger refactor |
| M5 silent state reset | Fixed | Unreadable existing state raises `StateError`; CLI exits 2 with a message; `--fresh` is the only way to start over. Test `test_unreadable_state_stops_the_run_instead_of_resetting` |
| M6 back-dated events after restart | Skipped | Needs event identity/hash bookkeeping in state; documented limitation |
| M7 time zone | Partly | `index_epoch` no longer has the offset subtracted (it is documented as UTC). Daylight saving (zoneinfo) skipped: needs the firmware time-stamp decision. Test `test_index_epoch_is_utc_regardless_of_offset` |
| M8 smaller departures | Partly | Comment pointing to non-existent `health.py` fixed. Others (harvest wipe scope, re-anchor at normal watering end, fallback gates, cell rate share) skipped: design-level |
| M9 test weaknesses | Mostly fixed | Ack test now applies the ack (latched without ack, cleared with ack). Added tests: white rule (D, all-channel, neutrality, excess over bed, k_w sigma, anchor latch), noise sigma, card gates (fog, tint, lighting), rate starvation, fallback to WATCH, mushroom split in the pipeline (caps and diffuse halo), DEGRADED with alarm, case-run test now requires WATCH (no `OK`). Not changed: `test_clean_bed_never_alarms` (static bed), `test_every_default_is_tagged`, the no-op override in the mushroom unit test, unused `_frame(valid_share)` argument. Still untested: linear coverage, grid-position independence (S5), green-after-white, NaN references |
| M10 hard-coded constants | Skipped | Moving 12 constants into `defaults.yaml` with tags is mechanical but touches mushroom, regions, refstore, ingest; no behaviour change, left for a separate pass so the diff stays reviewable |
| Low: no-op `state.but(... gross=state.gross)` | Fixed | removed |
| Low: out-of-range `exclude_cells` | Fixed | `ConfigError`; test added |
| Low: validation of frame counts / `cover_top_fraction` | Fixed | `region.min_points`, `starvation.min_points`, `region.cover_top_fraction` must be positive (fraction at most 1) |
| Low: JPEG with unknown name treated as `cameras[0]` by mtime | Skipped | Behaviour may be relied on by field data; needs a decision |
| Low: CSV rows written before state save (crash duplicates) | Skipped | Needs a transaction scheme or row de-duplication on resume |
| Low: sigma across long gaps | Skipped | Design question (which differences to use) |
| Low: two keys `region.min_points` / `starvation.min_points` | Partly | Both validated positive; not merged |
| Low: white `w` from brightest quarter | Skipped | Design-level |
| Low: duplicate dark frame wording | Skipped | Status wording only |

## Things to know

- Behaviour change to expect in evaluations: without a card (global mode, every synthetic scene made before the generator gets a card) the detector can no longer alarm, only WATCH. Alarm metrics need card-mode data.
- `alarm.stale_hours` is now 6 (design table 4.x said 3): [JUDGE] value revised on purpose, not tuned on data. The design text should be updated.
- `watering.confirm_frames` (3) is a new GUESS-tier key.
- `configs/v2.yaml` rectangles are placeholders; wrong rectangles show up as card health failures (uniformity or contrast), not as silent errors.

## Result

Full suite (`.venv/bin/python -m pytest`): 251 passed (205 before). Coverage of `molddet2`: 97 % (lowest module 90 %). All files under 400 lines.
