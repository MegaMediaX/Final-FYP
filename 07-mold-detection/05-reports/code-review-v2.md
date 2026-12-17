# Code review: molddet2 against design v2

Reviewer: independent code review, 17 Dec 2026. Read only: no code was edited and no hardware was touched.
Scope: `03-code/molddet2/` (19 modules + `defaults.yaml`), `03-code/tests/test_v2_*.py` + `v2_helpers.py`, `03-code/hf_check.py`, against `02-design/design-v2.md` and `02-design/design-review.md`.

What was run (all outputs in a scratch folder, nothing written to the project except this file):
- `pytest tests/test_v2_*.py`: **58 passed** (3 min 27 s).
- `python -m molddet2.run` with packaged defaults on synthetic-v2 `CAM1/nomold_17d` (408 frames), `mold_green_peat_10mm_centre` and `mold_cobweb_3mm_edge`.
- Four small probes built with the test helper (`tests/v2_helpers.py`): alarm then dark frames; logged watering in card mode; growing white with no casing event; the design's table 4.1 colours through `green_pixel_mask`.

## Why the smoke run had 24 DEGRADED frames

Reproduced exactly: `nomold_17d` with defaults gives 354 OK, 28 GLOBAL_EVENT, 26 SUPPRESSED_WATERING frames, and **24 DEGRADED** frames, all with the message `no OK frame for N h` (the 3 h stale rule, `detector.py:44`). They come from two causes:

| DEGRADED frames | When | Cause |
|---|---|---|
| 3 | 2 Mar 11:00, 7 Mar 01:00, 10 Mar 08:00 | Fog episodes of 4 h. The default `card.mode: global` has no card, so there is no fog, tint or lighting gate (`detector.py:112-115` runs them only when a card is read). Fog is non-uniform in log space, so it shows up as `GLOBAL_EVENT`; the 4th consecutive non-OK frame passes the 3 h stale limit. |
| 21 | 10 Mar 13:00 to 11 Mar 09:00 | A **bug** (High finding H2 below). The logged watering at 10 Mar 10:00 came right after a fog run, so the 6 h short reference had fewer than 3 OK frames and `wet_pre` was `None` (`events.py:22-23`). With no pre-watering level, `watering_recovered` can never be true (`framegates.py:64`), so the period ran the full 24 h, then timed out "not recovered" and called `_reanchor` with an **empty ring** (`framegates.py:72`), which deleted all history. 29 BASELINE_BUILDING frames followed (white rule blind). |

Is it a safety problem? In this no-mold run it hid nothing. But two mechanisms make DEGRADED unsafe in general, and both were demonstrated:
1. **DEGRADED overrides a latched alarm** (C1): after 4 dark frames a latched `ALARM_GREEN` became `system_status: DEGRADED`, `recommended_action: check_camera_lighting` in `status.json`, although the flagged region was still listed.
2. **During a suppression period no frame is analysed**, so a growing patch is invisible for up to 24 h, and the white rule is blind for about 30 h more after the forced re-anchor.

Across the whole run, 85 of 408 frames (21 %) were BASELINE_BUILDING (no rolling reference, white rule off), and `stage` was `unknown` on all 408 frames because the synthetic events file has no `casing` row (see H3).

---

## Critical

### C1. DEGRADED masks an active or latched alarm, and changes the recommended action
- **Where:** `system.py:7` (`PRIORITY` puts DEGRADED first), `system.py:25-32` (`camera_status` returns DEGRADED before looking at the alarm), `system.py:35-38`, `outputs.py:150-154` (`combine_status` across cameras).
- **Why:** The controller contract is `system_status` + `recommended_action`. A latched green alarm followed by any 4 h of non-OK frames (fog, LEDs off, watering, global events) turns into `DEGRADED` / `check_camera_lighting`. Probe: frames 0-59 with a growing green patch (ALARM_GREEN latched, action `inspect_and_remove_patch`), then 6 dark frames; frames 3-6 of the dark run report `DEGRADED`, `check_camera_lighting`, alarm still latched underneath. A farmer or controller reading only the top-level fields loses the mold alarm exactly when the camera is unreliable. The same happens with card failure, gross lighting, rate starvation and persistent global change.
- **Fix:** an active or latched alarm must outrank DEGRADED: report `ALARM_*` with the degraded reason in `message` (or add a separate `degraded: true` field). Keep the action `inspect...` while an alarm is latched. Add a pipeline test: alarm latched, then 5 non-OK frames, assert `system_status` still starts with `ALARM` and the action is unchanged.

### C2. A logged watering can blind the detector for 24 h and then erase all history
- **Where:** `events.py:21-24` (`wet_pre` is `None` when the short reference has fewer than `short_min_frames` frames), `framegates.py:62-73` (recovery needs `pre`; in card mode it also needs the bed to have been seen dark; timeout without recovery calls `_reanchor` with an empty ring).
- **Why:** Two triggers, both reproduced:
  - **No short reference at the event time** (e.g. right after fog or a lid opening, the common case in a real chamber): `rec` is always False, so 24 h suppression, then the ring is wiped. This produced 21 of the 24 DEGRADED frames above.
  - **Card mode, light watering** (bed darkens by less than 5 %): `wet_dark` never becomes True, so `seen` is False and the period cannot end before 24 h. Probe: card-mode clean bed with one logged watering gave 24 SUPPRESSED_WATERING frames and 21 DEGRADED frames.
  During suppression no frame reaches `analyse`, so no green or white evidence can form; the stale rule then shows DEGRADED (which, with C1, also hides alarms). After the timeout the empty ring makes the white rule blind for about 30 h more.
- **Fix:** take `pre` from the last OK frame's bed median (or the gate/rolling reference) when the short reference is missing; never leave `pre` as `None`. In card mode, end a logged period if the bed has not darkened within a few frames (it was not a real wetting). On timeout re-anchor from the most recent agreeing frames, as for global events, not from an empty ring. Tests: logged watering with no prior frames; logged watering with no visible darkening; both must return to OK within a few frames.

---

## High

### H1. The default configuration is not the design's operating mode, and alarms are allowed without a card
- **Where:** `defaults.yaml:41` (`card.mode: global`), `detector.py:107, 112-115, 126` (`card_ok or mode == "global"` lets alarms through), `framegates.py:67-69`.
- **Why:** Design 2.1-2.2 makes the two-point card the primary path and says flags raised without a usable card are `WATCH (card unavailable)`, never alarms. With the defaults:
  - alarms are raised with no card;
  - the fog, tint and lighting gates never run (they need a card), so fog becomes GLOBAL_EVENT, stale DEGRADED and re-anchors;
  - watering auto-detection cannot fire, because the bed-referenced normalisation divides the darkening out (the code comment at `framegates.py:67` says so);
  - the absolute-level and chroma checks do not exist.
  The synthetic-v2 frames contain no card (`synth/*` has no card), so **the card path, which is the design, has never been run on realistic data**; it has one smoke test with a flat synthetic card (`test_v2_pipeline.py:289`).
- **Fix:** either make `global` explicitly a "degraded, WATCH-only" mode (consistent with design 2.2), or record it in the report as a design departure with its consequences. Add a card patch to the synthetic generator and run the evaluation in card mode before quoting any v2 result as "v2".

### H2. Stage `unknown` (no casing event) gets the most alarm-prone white policy
- **Where:** `analysis.py:34-40` (`stage_of` returns `unknown` without a casing or pinning event), `analysis.py:81` (mushroom split only when `fruiting`), `analysis.py:121` (WATCH-only only when `case_run`).
- **Why:** Without a `casing` row, white regions are alarmed as `WHITE_ANOMALY` with **no mushroom split and no case-run WATCH policy** (design 5.4, 5.5). Probe: growing white disc, no events: final `stage=unknown`, `ALARM_WHITE`, label `WHITE_ANOMALY`. Every synthetic-v2 scenario has only a `start` row, so stage was `unknown` on all frames: the stage policy and the mushroom split (the design's answer to review H1) were never exercised by the synthetic evaluation, and the 12 mushroom pins in `nomold_17d` were not handled by the designed mechanism.
- **Fix:** treat `unknown` like `case_run` (WATCH only) and say so in `message` (`no casing event logged`), or refuse to raise white alarms until a casing event exists. Add `casing` (and `pinning`) rows to the synthetic events files and re-run.

### H3. Mushroom pixel mask compares numbers in different units in global/fallback mode
- **Where:** `detector.py:86-88` (`m_pix = lin * grayworld_gains`), `analysis.py:57-67` (`pmin` from `m_pix`, threshold from `reg.w` and the anchor, which are in bed-referenced `m` units).
- **Why:** In card mode `m_pix` and `m` are both card units, so the midpoint threshold of design 5.4 is meaningful. In global and fallback modes `m` is `mu * exp(-o)` (bed-referenced), while `m_pix` is gray-world-scaled linear. Gray-world boosts the blue channel of a brown bed by roughly 1.5-2x, so the min-channel image of the bed is on a different scale from the threshold. The cap mask can then cover the whole box (one huge component, rejected by size) or nothing. The mushroom split is effectively undefined in the default mode.
- **Fix:** build `m_pix` with the same per-channel offset as `m` (`lin * exp(-o)`), and use gray-world only for the green rule's hue test. Add a pipeline test in fruiting stage with sharp caps (must give PROBABLE_MUSHROOM) and a diffuse halo between caps (must flag).

### H4. The HF check does not apply the detector's region rule, and its report text misstates v2
- **Where:** `hf_check.py:82-90` (region area = sub-cell **count** x mean `a(s)`), `hf_check.py:143-147` (generated text).
- **Why:**
  - The detector's green area is `sum over the dilated support of F_G x a(s)` (`regions.py:125-137`, design 5.1). A sub-cell at the activation level `F_G = 0.15` contributes 0.15 a(s) there, but a full a(s) in `hf_check`. So the HF "fires" column (11/11 green, 13/16 no-mold) is for a looser rule than the detector uses, by up to about 6x in area.
  - The generated text says "v2 does not alarm on colour alone: it also needs the casing-newness test **and sustained growth**". Green ON evidence needs **no growth** (`analysis.py:101-102`, design 5.3). The sentence is false and is already in `04-tests-and-results/hf-check-v2.md`.
- **Fix:** compute the area with `regions.build_green_regions` semantics (F_G-weighted, dilated support), regenerate `hf-check-v2.md`, and change the sentence to "it also needs the casing-newness test (single photos cannot supply it); growth is not required for green".

### H5. Card chroma-drift check will fail the card under auto white balance
- **Where:** `card.py:75-77` (applied whether or not `card.ae_locked` is true).
- **Why:** `ln(W_G/W_R)` of the card is measured in camera space, so any AWB change moves it. The firmware keeps AWB on today (design 2.4). An AWB swing above 5 % (the synthetic model wanders about 3 % sigma) fails the card. The frame then goes to fallback, alarms become WATCH, and after 24 h of intermittent failures the camera is DEGRADED (`clean or replace reference card`). The check cannot tell soiling from AWB. This comes from the design (2.2), but the code is where it bites.
- **Fix:** run the chroma check against installation only when AWB is locked (as the absolute-level check is). With AWB on, compare the card chroma with the 24 h gate reference only for slow drift, or drop the check and rely on the tint gate.

---

## Medium

### M1. Region state machines vanish with their region, which bypasses `n_off`
- **Where:** `machine.py:48-64` (the new table holds only current regions), `analysis.py:95` (white regions must touch an active sub-cell), `regions.py:114-115`.
- **Why:** Design 7.1: FLAGGED to CLEAR only after `n_off` frames with OFF evidence. In code, once a region's sub-cells deactivate (green `F_G` below `f_G/2`, white `D_anchor` below `k_w/2 sigma`, a re-anchor or harvest wipe), the region and its machine disappear at once. If it reappears it starts at CLEAR and needs `n_on` more frames. The alarm latch hides this at system level, but the region log, `flagged_regions` and the 1-6 day green-after-white logic see flicker. With `alarm.latch: false` the alarm would drop instantly.
- **Fix:** keep machines of vanished regions for `n_off` frames, matched by their last label image, and feed them OFF evidence.

### M2. Re-anchors and their 30 h white blindness are frequent in global mode
- **Where:** `framegates.py:81-92`, `_reanchor` at `framegates.py:53-56` (wipes white state and replaces the ring by the 3 pending frames).
- **Why:** Without a fog gate, a fog plateau of 3 frames agrees with itself and re-anchors; the first clear frames then differ from the fog-based short reference, which can re-anchor again. Each re-anchor makes the white rule blind for about 30 h (design 2.3 accepts this per event, not per fog spell). `nomold_17d`: 2 re-anchors and 85/408 BASELINE_BUILDING frames. Slow contamination that covers more than half the bed would also be absorbed as a "new normal" (white only; green keeps its casing reference).
- **Fix:** gate fog before the global-event test even without a card (bed contrast drop or veil estimate from dark sub-cells), and report the share of white-blind hours per day in the frame log so the evaluation can state it.

### M3. NaN reference becomes a black background in coverage
- **Where:** `analysis.py:80` (`np.nan_to_num(ref)` turns NaN into 0), used in `regions.white_cover_stack` (`regions.py:83-93`) and in `_caps_for_region` (`analysis.py:64`).
- **Why:** `_median_ref` returns NaN for sub-cells valid in fewer than half of the reference frames (`refstore.py:66`), for example intermittently clipped ones. With background 0, coverage becomes `m / w`, typically 0.2-1.0, so area and growth are inflated inside the support.
- **Fix:** give such sub-cells zero coverage (or use the short reference), not a zero background.

### M4. In global mode the stored history mixes units
- **Where:** `detector.py:85-92`.
- **Why:** The first frames are stored as raw `mu` (no reference yet), then normalised to the short reference, then to the rolling reference once it exists. The ring therefore holds values on different scales. Area histories, sigma and Theil-Sen slopes spanning the switch carry step artefacts.
- **Fix:** store raw linear `mu` in the ring and normalise on read against one reference per analysis.

### M5. Unreadable state is silently replaced by a fresh state, and the logs are truncated
- **Where:** `persist.py:76-77` (any error returns `None`), `pipeline.py:58-64` (`saved is None` rewrites CSV headers, i.e. truncates the logs, and reprocesses everything).
- **Why:** A corrupt or older-format state file (for example after adding a field) silently loses the alarm latch and the logs. Design 7.3 asks for persistence across restarts.
- **Fix:** on a file that exists but cannot be read, stop with a clear error (or move it aside and append a `STATE_RESET` line); never truncate existing logs without `--fresh`.

### M6. Back-dated events are never applied after a restart
- **Where:** `pipeline.py:60` (cursor = number of events at or before the saved `last_t`).
- **Why:** A `casing`, `watering` or `harvest` row written after the frames it refers to were processed is skipped forever. During an uninterrupted run, events are read only once at start. A late-logged casing leaves the stage `unknown` (H2).
- **Fix:** remember applied events by content hash, apply late ones at the next frame, and log that they were late.

### M7. Time zone handling is half done
- **Where:** `ingest.py:37-40` (one fixed `utc_offset_hours`), `ingest.py:57` (`index_epoch` is documented as UTC but the offset is subtracted).
- **Why:** Review L3 was daylight saving in Lebanon. A fixed offset still gives a 1 h error for half the year, and the autumn repeated hour becomes `REJECT_ORDER`. Whether the firmware stamps local time is not stated anywhere.
- **Fix:** use a `zoneinfo` name (`Asia/Beirut`) for local stamps, or confirm that the firmware writes UTC; do not subtract the offset from `index_epoch`.

### M8. Smaller departures from the design
- Harvest wipes **all** white state (`events.py:29-31`); design 5.4.5 re-anchors only inside affected regions, and an auto-detected large decrease is not implemented.
- The end of a watering period does not re-anchor the references (design 3.1); only a timeout does.
- Fallback mode skips all card gates (fog, tint, lighting) instead of only the normalisation.
- Black-patch uniformity uses `std(K) / (W - K)` instead of the CV (`card.py:50-51`). This is reasonable, and the code says so, but the comment points to a `health.py` that does not exist (`defaults.yaml:47`).
- Starting or rebaselining when green is already present whitelists it permanently via the casing reference (`rules.py:22`). This is by design, but it is not stated as a limitation.
- The cell rate is the region's 24 h slope shared in proportion to area (`analysis.py:138-139`), not the slope of the area inside the cell (design 7.3). Overlapping supports also double-count cell area (`analysis.py:136-137`).

### M9. Tests: what they prove and what they do not
The 58 tests mostly assert behaviour (statuses, flags, round-trips), not just "it runs". Specific problems:
- `test_green_patch_raises_green_alarm_and_latches_until_ack` (`test_v2_pipeline.py:41-49`): the comment says latch logic is exercised, but the only assertion after writing `ack` is that the resumed run processed **zero** frames. The ack is never applied. The latch-until-ack claim is untested end to end.
- `test_logged_watering_in_global_mode_ends_when_bed_is_back` asserts `count <= 2`. This makes the global-mode weakness (suppression ends immediately because darkening is invisible) the expected behaviour.
- `test_growing_white_in_fruiting...` accepts `OK` for the case-run branch, so it cannot tell "WATCH-only" from "missed".
- `test_clean_bed_never_alarms` uses a perfectly static bed with noise sigma 1/255: no lighting, watering, fog or colonisation. It cannot fail for the reasons the design is about.
- `test_every_default_is_tagged` checks only that a tag is present, not that it is honest.
- `test_mushroom_compact_sharp_cap_is_found` overrides `diameter_min_mm` to its default (no-op); `_frame(valid_share)` ignores its argument.
- **Not tested at all:** the design's table 4.1 colours (they pass; probe result: teal on peat, 50 % spores on mycelium and dark green are green; mycelium and peat are not, which matches the design), the white rule (D, E, sigma, neutrality, anchor latch), linear coverage, grid-position independence (S5), fallback to WATCH, chroma drift, tint, lighting and fog gates in the pipeline, rate starvation, green-after-white, mushroom split in a pipeline, stage `unknown`, NaN references, DEGRADED with a latched alarm, watering without a short reference.

### M10. Constants still hard-coded in the code (design 6.3 says all are named)
`regions.py:87` (`denom > 0.02`); `mushroom.py:24` (ray length 1.7 r), `:28` (inside 0.2-0.6 r), `:29` (outside 1.25 r), `:31` (min step 0.02), `:38` (at least half the rays); `rules.py:37` (fewer than 3 frames, then floor); `refstore.py:66` (valid in at least half of the reference frames: this is v1's hidden "baseline validity" constant that review H5 asked to name); `detector.py:21, 54` (24 h windows); `ingest.py:94, 107` (retries 3, 50 ms). None is tuned, but they should be in `defaults.yaml` with tags.

---

## Low
- `detector.py:132`: `state.but(consec_global=0, gross=state.gross)` resets `consec_global` that `_global_event` already reset; `gross=state.gross` does nothing.
- `geometry.py:66`: an out-of-range `exclude_cells` id (typo such as `r9c9`) is silently ignored; it should raise `ConfigError`.
- `ingest.py:69`: any JPEG that matches neither regex is treated as a `cameras[0]` frame stamped with its file mtime.
- `pipeline.py:74-80`: CSV rows are appended before the state is saved; a crash between the two duplicates rows on resume.
- `rules.py:39-41`: sigma uses differences across long gaps (24 h suppression) and includes the current frame.
- `region.min_points` and `starvation.min_points` are two keys for one rule (design 3.3 and 5.3) and could disagree; validation does not check positivity of frame counts or `cover_top_fraction`.
- White coverage uses `w` = the colour of the region's brightest quarter (`regions.py:96-101`), so those sub-cells read as fully covered by construction. Thin cobweb that never fully covers a sub-cell has its area and growth overstated (design-level).
- After a dark frame, the next identical dark frame is reported as `REJECT_DUPLICATE` rather than `REJECT_DARK` (status wording only).

---

## Config: are the tier tags honest?
- **[TUNED]:** exactly the design's five keys (`green.s_min`, `green.f_G`, `white.k_w`, `region.A_min`, `white.g_on`) with the design defaults. They have **not** been tuned; the report must call them "defaults, untuned".
- **[GUESS]:** honestly marked, but two of them change every mm² result:
  - `geometry.bed_width_mm: 680` is the hypothetical wide lens. With the standard lens that exists today (about 130 mm field, design 1.2) a sub-cell is about 10.5 mm², not 289 mm², so `A_min = 600 mm²` means about 57 sub-cells, not about 2, and `g_on` scales the same way (about 27x).
  - `white.sigma_floor: 0.02` is a placeholder until the static-scene measurement.
- **[SITE] `card.mode: global`:** tagged as a site setting, but it is a **design departure** (H1): the design has no "no card, alarms allowed" mode.
- **[JUDGE]:** match design 6.3.
- **Hidden constants:** see M10.

---

## Design compliance summary

| Design item | Status |
|---|---|
| Rolling references (short 6 h, gate 24 h, rolling 24-48 h with extension to 72 h, casing +6 h) | Implemented as specified (`refstore.py`, `analysis.py:43-54`). Gate reference only exists with a card. |
| Fast-change gates | Card mode only. Global and fallback modes have no fog, tint or lighting gate (H1, M8). |
| Watering (logged, auto, ends on recovery or 24 h) | Auto-detection is impossible in global mode. A logged period without `pre` always lasts 24 h and wipes history (C2). No re-anchor at normal end (M8). |
| Global event and re-anchor | As specified. Frequent in global mode (M2). |
| Rate starvation | Implemented (`detector.py:25-31, 42-43`). Not tested. |
| Two-point card + health check + fallback | Implemented. Chroma check unusable under AWB (H5). Fallback correctly downgrades to WATCH, but the default mode bypasses this (H1). Barely tested. |
| Green rule (absolute per pixel, F_G, newness vs casing, hysteresis) | Correct (`pixels.py:77-89`, `rules.py:15-24`). Design table colours give the designed answers (probe). |
| White rule (D, E, k_w sigma, neutrality, anchor latch) | Implemented as specified (`rules.py`). Untested by any unit test. |
| Regions in mm², linear coverage, history from stored frames, two 12 h windows in mm²/day | Implemented. Units are correct (Theil-Sen on `t / 86400` gives mm²/day; areas use `a(s)` in mm²). Windows: G1 `[t-24, t-12)`, G2 `[t-12, t]`, at least 4 frames each: no off-by-one found. NaN reference issue (M3). Unit mixing in global mode (M4). |
| Mushroom split from day 7 / pinning | Implemented, but unit mismatch outside card mode (H3), and never reached when no casing event exists (H2). |
| Stage policy (case run WATCH only) | Implemented for `case_run`. `unknown` stage escapes it (H2). |
| State machine `n_on`=3 within 2-12 h, `n_off`=6 | `n_on` correct. `n_off` bypassed when a region vanishes (M1). |
| Labels and actions | As specified. DEGRADED overrides alarms (C1). |
| Persistence across restarts | Atomic, round-trip tested, restart equals uninterrupted run (tested). Silent reset and log truncation on a bad state file (M5). Late events lost (M6). |
| UTC internally | Yes, but a fixed offset does not handle daylight saving (M7). |

---

## Verdict: can results from this code be quoted in the FYP report?

**Not as "design v2 results" in its current state.** Fix C1 and C2 first: they are small changes. Then H1-H4 decide what the numbers mean.

What can be quoted now, with the caveats stated next to the number:
- **Rung 1 (logic):** that the implemented green pixel rule, card normalisation, region area in mm², growth windows and persistence behave as designed **in the unit and pipeline tests listed**. Do not claim that the white rule, the stage policy, the mushroom split, the card health or the starvation logic are verified: they have no tests, or were never reached.
- **HF check:** only after H4 is fixed and `hf-check-v2.md` is regenerated. Until then the table is for a looser rule than the detector's, and its text contains a false statement about v2.
- **Synthetic-v2 evaluation:** any figure must say "no-card global mode, no casing event (stage unknown), so no stage policy and no mushroom split; ground scale 680 mm (a guess); sigma floor a placeholder". The DEGRADED and BASELINE_BUILDING shares (24 and 85 of 408 frames in `nomold_17d`) belong in the report as gate costs. Before C1 and C2 are fixed, they include a bug-driven 21-frame blind period.
- **No false-alarm rate, recall or detection delay** from this code should be presented as a property of design v2 until the synthetic set carries a card and a casing/pinning event and is re-run in card mode.
