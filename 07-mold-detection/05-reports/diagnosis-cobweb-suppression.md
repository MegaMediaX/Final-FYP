# Diagnosis: cobweb misses and frame suppression in frozen molddet2 (synthetic v2b)

17 Dec 2026. Read-only diagnosis: no code, config, generator or data was edited. Inputs: `04-tests-and-results/synthetic-v2-evaluation.md`, `v2-bugs.md`, `tuning-log.md`, `02-design/design-v2.md`, `05-reports/code-review-v2.md`, `code-review-v2-fixes.md`, `03-code/molddet2/*`, `03-code/synth/*`, and the per-frame, per-region and per-cell logs of the final frozen runs in `04-tests-and-results/synthetic-v2b-run/CAM{1,2}/*/log/`.
Extra measurement: for three cobweb runs I recomputed the white-rule terms offline (card-unit sub-cell means from the JPEGs with the molddet2 functions, rolling reference = median of the logged OK frames 24-48 h back, truth coverage from `masks.npz`). This is an approximation of the engine state (it ignores fallback frames in the ring and uses the 0.02 sigma floor, which matches the measured noise: median 0.016, p90 0.032). Scripts were kept in the session scratch folder, not in the project.

**Consequence for evidence:** this diagnosis read CAM2 logs in detail. CAM2 can no longer serve as an untouched test stream for any fix proposed here. A fresh CAM3 stream is needed (section 6).

---

## 1. Summary

| Problem | Root cause (ranked by frames or events affected) | Level |
|---|---|---|
| A. Cobweb 10 mm/day missed (4 of the 7 misses) | The white rule is almost never evaluated: after the true area reaches 600 mm2, only 3 of 52-58 frames per run are OK with a rolling reference, and **0** frames have the 4 + 4 OK frames the two 12 h growth halves need. Causes: watering suppression, fog-triggered re-anchors (white blind for ~16 h each), the 30 h reference warm-up, and a 4-day run whose event starts 24 h after casing | design + code + scenario |
| A. Cobweb 3 mm/day missed (3 of the 7 misses) | The neutrality test (sub-cell mean saturation < `s_min` = 0.08) rejects every partly covered sub-cell. Brightening is not the problem: `D` and `E` on the cobweb edge are 0.1 to 0.5 (log), far above `k_w` sigma = 0.08. Only fully covered sub-cells pass (sat 0.056 to 0.078); half covered ones sit at 0.095 to 0.14, a quarter covered at 0.18 to 0.23. So regions stay at 1 to 2 sub-cells and the 3 mm/day growth slope (60 to 280 mm2/day measured) stays under `g_on` 400 | design |
| A. Cobweb labelled PROBABLE_MUSHROOM | The generator draws cobweb as a disc with a 3 px (3 mm) alpha ramp, which passes all three cap cues (circular, 10-80 mm, rim <= 6 mm). Happened in 2 of 8 cobweb runs (CAM2 10 mm centre frames 51-53; CAM1 3 mm centre frames 143-146), and in the CAM1 run it cost about 22 h of the one detection | generator artefact exposing a design fragility |
| B. 34 % suppressed | Watering suppression ends only when the bed median is back **within ±5 %** of its pre-watering level, but the bed brightens by colonisation in the meantime (CAM1: R +17 %, B +35 % over the 24 h of one period). 3 of 8 waterings on the CAM1 healthy run ran to the 24 h timeout. Observed suppression 150 h vs 112 h of physical darkening above 5 % and 50 h above the 10 % onset level | code (literal reading of a design sentence) |
| B. Analysis stops for both rules during watering | Suppression blocks the green rule too, although the green rule is an absolute colour test in card units that darkening cannot fake | design |
| B. 28 % DEGRADED | `alarm.stale_hours` = 6 counts an expected, logged watering pause as a fault: 105 of 116 (CAM1) and 106 of 119 (CAM2) DEGRADED frames on the healthy run are "no OK frame" during SUPPRESSED_WATERING; the other 11 and 13 are REJECT_LIGHTING frames inside watering periods | code/config (status semantics) |
| B. Fog never reaches the fog gate | Every frame with a fog veil above the +0.10 limit had the card health check fail first (`FAIL:uniformity`), so the fog gate was skipped: **0 REJECT_FOG in 6,432 frames**. Fogged frames became GLOBAL_EVENT (re-anchors: 1 on the CAM1 healthy run, 5 on CAM2) or were analysed as OK in fallback and entered the references | design gap, realised in code |
| B. REJECT_LIGHTING in watering periods (134 CAM1, 150 CAM2 frames) | The 24 h gate reference is a median of OK frames only. Suppression removes part of the daily cycle, the median becomes phase-biased, and the generator's daily swing of the card white (1.3x to 2.2x in linear light) then exceeds ln 1.5 | code + generator realism |

Honest answer on cobweb (section 5): with this camera (OV2640, 640 x 480, about 1 mm per pixel, JPEG) colour and shape cannot separate cobweb from mycelium breakthrough, pins and caps, or the white stage of Trichoderma. Report it as a **known limit** and use a **WATCH-only "white anomaly" policy** at every stage. Do not tune for more cobweb alarms.

---

## 2. Problem A: cobweb

### 2.1 Evidence: the white rule has almost no frames to work with (10 mm/day)

Frames after the true area first reaches A_min (600 mm2), counted from `log/CAMn_frames.csv` (white-evaluable = frame status OK and system status not BASELINE_BUILDING; "windows" = the last 24 h hold at least 4 OK frames in each 12 h half, counted since the last re-anchor):

| run | frames after onset | OK | white-evaluable | with both growth windows | max `n_white_active` |
|---|---|---|---|---|---|
| CAM1 cobweb 10 mm centre | 58 | 23 | 3 | **0** | 1 |
| CAM1 cobweb 10 mm edge | 54 | 23 | 3 | **0** | 2 |
| CAM2 cobweb 10 mm centre | 53 | 19 | 3 | **0** | 1 |
| CAM2 cobweb 10 mm edge | 52 | 19 | 3 | **0** | 2 |
| CAM1 cobweb 3 mm centre (detected) | 98 | 53 | 42 | 17 | 2 |
| CAM1 cobweb 3 mm edge | 86 | 42 | 42 | 17 | 0 |
| CAM2 cobweb 3 mm centre | 82 | 47 | 34 | 18 | 1 |
| CAM2 cobweb 3 mm edge | 80 | 47 | 34 | 18 | 2 |
| green runs, for comparison | 52-101 | 21-55 | 21-55 | 0-24 | 0-1 |

Green does not need a rolling reference or growth windows (A_min and 3 ON frames over 2 h), so it survives the same timeline. White needs all three.

Timeline of CAM2 `moldmush_cobweb_10mm_centre` (96 frames, cobweb starts at frame 24, casing at 0):
- 0-28: BASELINE_BUILDING (no 24-48 h rolling reference yet, design 2.3).
- 30-50: SUPPRESSED_WATERING (21 h; DEGRADED from frame 36).
- 51-53: the only white-evaluable frames: 1 active sub-cell, region 786-827 mm2, labelled PROBABLE_MUSHROOM (`n_caps` 1, diffuse 0), G1 and G2 empty (fewer than 4 OK frames in the first half).
- 54-60: GLOBAL_EVENT during and after fog 53-58, re-anchors at 57 and 60 (white state wiped).
- 61-76: BASELINE_BUILDING again.
- 77-95: GLOBAL_EVENT, then watering suppression to the end, true area 2,384 to 3,764 mm2.

The offline recomputation shows that the colour would have been enough at the end of this run: at frame 78, 10 cobweb sub-cells had `D` >= 0.08 and `E` >= 0.08 and 5 passed all three conditions. The engine never saw an OK frame there.

### 2.2 Evidence: neutrality, not brightness, blocks activation (3 mm/day)

CAM2 `moldmush_cobweb_3mm_centre`, sub-cells that gained > 20 % true cobweb coverage since the reference (offline recomputation):

| frame | status | edge sub-cells | D edge median/max | E edge median/max | sat edge median/max | pass D | pass E | pass sat | all three |
|---|---|---|---|---|---|---|---|---|---|
| 108 | OK | 4 | 0.112 / 0.147 | 0.171 / 0.205 | 0.144 / 0.163 | 3 | 4 | **0** | 0 |
| 114 | OK | 4 | 0.127 / 0.177 | 0.170 / 0.220 | 0.140 / 0.165 | 3 | 4 | **0** | 0 |
| 120 | OK | 4 | 0.180 / 0.232 | 0.206 / 0.259 | 0.135 / 0.152 | 4 | 4 | **0** | 0 |
| 126 | OK | 4 | 0.207 / 0.262 | 0.240 / 0.296 | 0.124 / 0.149 | 4 | 4 | **0** | 0 |
| 162 | OK | 7 | 0.193 / 0.229 | 0.197 / 0.234 | 0.101 / 0.229 | 7 | 7 | **0** | 0 |

Saturation of the cobweb sub-cells at the end of the run, by true coverage (bed median 0.57 to 0.58, brown casing):

| coverage | 3 mm centre | 10 mm centre |
|---|---|---|
| >= 0.9 | 0.078 (min 0.071) | 0.074 (min 0.056) |
| 0.5-0.9 | 0.097 (min 0.095) | 0.140 |
| 0.2-0.5 | 0.206 (min 0.178) | 0.225 (min 0.202) |

Reading:
- `v2-bugs.md` item 2 named "low cobweb alpha, brightness step below `k_w` sigma" as a plausible cause. The data refute it: the rise is 1.5 to 6 times the threshold.
- The binding condition is design 4.2 item 3: neutrality is tested on the **mixed** sub-cell colour. A white layer over brown casing keeps the brown showing through until the sub-cell is fully covered, so the sub-cell is "coloured" exactly while the patch is growing. Only full sub-cells pass, and even those sit just under 0.08 (the generator's semi-transparent cobweb lets casing show through).
- Because `s_min` is shared with the green rule, tuning cannot move it freely: CAM1 tuning took it **down** to 0.08 (stricter for white), and the values that recovered cobweb (0.20 to 0.25: 2/4) let the bed's whitening at the start of fruiting through (white false alarms at frames 172 and 209, regions of 9 to 36 sub-cells, `tuning-log.md`). The absolute neutrality test cannot separate the two.
- With 1 to 2 active sub-cells, region area comes from the dilated support and the measured slopes were 60 to 280 mm2/day (CAM2 3 mm centre, `CAM2_regions.csv`). Geometry also limits 3 mm/day: `dA/dt = 2 pi r v` reaches 400 mm2/day only at r = 21 mm, about 4.2 days after onset; with the second window that is about frame 150 of a 168-frame run, which on CAM2 fell into a re-anchor (145), BASELINE_BUILDING (146-149, 159-167) and lighting rejects (154-158). 3 mm/day is below the design's own detectable range (design 5.3 table starts at 5 mm/day).

### 2.3 Evidence: cobweb as a mushroom

- CAM2 `moldmush_cobweb_10mm_centre`, 2026-03-03 03:00-05:00 (frames 51-53): region 1, 1 sub-cell, 786-827 mm2, `n_caps` 1, diffuse 0, label PROBABLE_MUSHROOM. Cell r2c4 holds the cobweb centre (360, 200); `mushroom_truth.json` has no cap there (`v2-bugs.md` item 1).
- CAM1 `moldmush_cobweb_3mm_centre`, 2026-03-06 23:00 to 03-07 02:00 (frames 143, 144, 146): area 884-903 mm2, G1 763-1,024 and G2 3,608-7,298 mm2/day (both above `g_on`), but diffuse 0 and label PROBABLE_MUSHROOM, so no ON evidence. In frames 145 and 147 the cap was not found (label WATCH, diffuse 890-900, but the diffuse growth history included the cap frames). Lighting rejects followed (154-161); the region was FLAGGED only at 2026-03-07 21:00 (frame 165). The mislabel plausibly cost about 22 h of the 95 h delay of the only cobweb detection.
- Why: the generator's cobweb alpha is `clip((r - d_eff) / 3, 0, 1)`: a 3 px ramp (about 3 mm) at 1.06 mm/px, on a near-circular disc (shape noise ±22 %). That passes compactness (>= 0.6), size (a 37 px disc is about 40 mm) and rim sharpness (<= 6 mm). Design 5.4 assumes "cobweb has a diffuse, fading halo"; the generator does not model one. Real young colonies can also be roundish; at 1 mm/px the 6 mm rim test is 6 pixels (design 9 item 5).

### 2.4 Classification for A

| Cause | Design | Code | Generator / scenario |
|---|---|---|---|
| White rule needs rolling reference + two 12 h windows; any non-OK frame starves it | yes (5.3, 3.3) | re-anchor and suppression bugs amplify it (section 3) | events start 24 h after casing, 4-day runs: collide with the 30 h warm-up; real cobweb usually appears later in cropping |
| Neutrality on the mixed sub-cell colour; `s_min` shared with green | yes (4.2 item 3) | no (implemented as written) | semi-transparent cobweb over brown casing makes it harsher but is physically reasonable for thin cobweb |
| 3 mm/day below `g_on` geometry | yes (5.3; known) | no | 3 mm/day is slow for cobweb |
| Cobweb mistaken for a cap | fragile (5.4 cues untested) | no | yes: disc with a 3 mm rim |
| Brightness contrast | not a cause on this generator | | |

---

## 3. Problem B: suppression and DEGRADED

### 3.1 Evidence: shares

Healthy 17-day run (`nomold_card_17d`, 408 frames):

| | CAM1 | CAM2 |
|---|---|---|
| SUPPRESSED_WATERING | 150 (37 %) | 139 (34 %) |
| REJECT_LIGHTING | 18 | 35 |
| GLOBAL_EVENT | 19 | 24 |
| REJECT_FOG | 0 | 0 |
| DEGRADED (system) | 116 (28 %) | 119 (29 %) |
| ... of which "no OK frame" in SUPPRESSED_WATERING | 105 | 106 |
| ... of which "no OK frame" in REJECT_LIGHTING (inside watering periods) | 11 | 13 |
| BASELINE_BUILDING (white blind) | 46 (29 start + 17 after re-anchor) | 85 (29 start + 56 after re-anchors) |
| re-anchors (frame index) | 1 (156) | 5 (56, 60, 103, 107, 253) |

All 16 runs: SUPPRESSED 1,088 of 3,216 (CAM1) and 994 of 3,216 (CAM2); REJECT_LIGHTING 134 and 150; re-anchors 22 and 35; REJECT_FOG 0 and 0.

### 3.2 Watering recovery is two-sided while the bed brightens

`gates.watering_recovered` requires `|median(m)/pre - 1| <= 0.05` in every channel (design 3.1 "back within 5 % of its pre-watering level"). During the case run the bed whitens with colonisation, so the bed overshoots the pre level and the period ends only if the hourly sample happens to fall inside the ±5 % band while crossing it, or at the 24 h timeout.

Bed median (card units, median of cell means from `CAM1_cells.csv`) around the CAM1 watering at frame 81:

| frames | R | G | B |
|---|---|---|---|
| 75-80 (pre level) | 0.42-0.44 | 0.24-0.26 | 0.10-0.11 |
| 105-112 (after the 24 h timeout) | 0.50-0.51 | 0.30-0.32 | 0.13-0.16 |

That is +17 % R and +35 % B: never "within 5 %". CAM1 healthy run, watering periods (logged at frames 34, 81, 127, 175, 226, 270, 320, 366) lasted 17, **24**, **24**, 16, **24**, 22, 20 and 15 h. Generator physics for the same waterings (`synth/effects.watering`, R darkening `0.55 depth exp(-t/decay)`): darkening stays above the 10 % onset level for 4.5 to 8.1 h (sum 50 h, 12 % of the run) and above 5 % for 10.1 to 16.5 h (sum 112 h, 27 %). The engine suppressed 150 h. CAM2: 46 h above 10 %, 109 h above 5 %, 139 h suppressed.

So about a third of the suppression is engine overhang, and the choice of 5 % recovery (instead of the 10 % onset level) roughly doubles the rest.

### 3.3 All analysis stops, for both rules

`detector.process_frame` returns before `analyse` for any status other than OK (`framegates.dynamic_gates`). The green rule (HF Rule B: hue 80-200, `g > r`, saturation, value range, in card units) cannot be triggered by a uniform darkening of brown or white casing, and the white rule already has the own-rise condition `D >= k_w sigma` (design 4.2 item 1) written precisely for wet beds. Blanket suppression is a design choice (design 3, 3.1), and it is the main reason green delay is 19 h median (`synthetic-v2-evaluation.md` 4).

### 3.4 DEGRADED is the stale timer counting an expected pause

`detector._degraded_reason` adds "no OK frame for N h" when `t - last_ok_t > alarm.stale_hours` (6 h, raised from the design's 3 h in the fixes). Suppression lasts 15 to 24 h, so every watering produces 9 to 18 DEGRADED frames. The degraded runs on the healthy CAM1 run start exactly 7 h after each watering (42, 87, 133, 180, 232, 276, 324, 372). This is a status-semantics problem: the system is paused for a known, logged reason, not faulty. It still matters: while paused it cannot raise a new alarm.

### 3.5 Fog never reaches the fog gate; fogged frames cause re-anchors

Order in `detector.process_frame`: `card_health` then, only if the card is healthy, `card_gates` (tint, lighting, fog). The generator fogs the card with a spatially varying veil and blur, so the white and black patches lose uniformity (`card.cv_max` 0.08) before the veil test runs.

| frames with card veil > 0.144 (clear-frame veil about 0.044 + 0.10) | CAM1 | CAM2 |
|---|---|---|
| card FAIL, GLOBAL_EVENT | 61 | 93 |
| card FAIL, SUPPRESSED_WATERING | 65 | 55 |
| card FAIL, processed OK in fallback (enter the reference ring) | 41 | 69 |
| card FAIL, REJECT_NOCARD | 5 | 7 |
| REJECT_FOG | **0** | **0** |

Mechanism of a re-anchor (CAM1 healthy, frames 151-157): fog frames 151-153 pass as OK in fallback and enter the ring; suppression 127-150 left no other OK frames in the 6 h short reference, so the short reference is the fogged frames; the clear frames 154-156 then differ from it by more than `gates.global_jump` on half the bed, agree with each other, and re-anchor at 156; frames 157-173 are BASELINE_BUILDING (white blind). CAM2 has two re-anchors per fog episode (56 and 60, 103 and 107). This is the main reason the cobweb runs lose their white reference mid-run (2.1).

### 3.6 Lighting rejects come from a phase-biased 24 h reference

`refstore.gate_reference` uses card readings of OK frames in the last 24 h. Inside a watering period there are no new OK frames, so the reference covers only the hours before the watering, one phase of the daily cycle. The generator's daily swing of the card white in linear light is 1.23x to 1.91x (B) and 1.25x to 2.15x (R) per day (clear frames, healthy runs; the lighting model applies ±7 % gain and ±5 % colour temperature in encoded space, which linearisation with gamma 2.2 amplifies). Frames at the opposite phase exceed `ln 1.5`: e.g. CAM1 231-234 (W_b 0.24 against a reference built from 0.26-0.41) and 276-280. The card itself is dry and valid in those frames, but its readings are not used.

### 3.7 Is the synthetic chamber harsher than a real one?

| Element of the generator (`synth/scenarios_v2.disturbance_schedule`, `effects.py`) | Assessment |
|---|---|
| Watering every 2 days (8 per cycle), 14-22 % darkening (R), e-folding 8-14 h | Not clearly harsher. Commercial practice waters casing lightly and often (daily or more in the case run and between flushes) to keep it moist; a real casing may be darker most of the time and rarely return to a "dry" level. With the current design a real schedule could suppress **more**, not less. Depth and drying time are unmeasured guesses: rung 3 must log every watering and measure them |
| Uniform darkening of caps, mycelium and cobweb by watering | Unrealistic (design 3.1 expects caps not to darken), but it affects all rules equally; not a cause here |
| Daily lighting cycle (24 h period, card white swings 1.3x to 2.2x linear per day) | Probably harsher than a closed chamber lit by fixed LEDs, unless room daylight leaks in; with AE on, the camera would partly compensate. This drives most REJECT_LIGHTING. Measure on rung 3 |
| Fog on 70 % of days, 3-6 h, haze peak 0.25-0.5, non-uniform over the card | Plausible for lid condensation, unmeasured. The non-uniformity over a 24 x 48 px patch is what fails the card health check; a real veil may be more uniform at that scale (then REJECT_FOG would fire), or not |
| Bed colonisation (B channel about 4x in a week) | Realistic for the case run; it is what breaks the two-sided recovery test |
| Cobweb as a disc with a 3 mm rim and 45-90 % alpha | Rim is unrealistic (favours the mushroom mislabel); semi-transparency is realistic for thin cobweb |
| Cobweb starting 24 h after casing in 4- and 7-day runs, pinning forced on days 1-3 | Scenario artefact: collides with the 30 h warm-up and makes "fruiting" start on day 1. Real cobweb is mostly a cropping-phase problem (after day 10) |

Conclusion: the generator is harsher than a plausible LED chamber in lighting, and has unrealistic cobweb geometry and timing. The watering timeline is not obviously harsher. The suppression and DEGRADED shares are mostly caused by the detector (two-sided recovery, blanket suppression, stale timer, fog ordering, OK-only gate reference), and they would not go away in a real chamber.

---

## 4. Fix plan (ranked)

Rank = expected benefit per risk. None of these changes the five tuned values. Each fix gets its own unit test (red before green) and a CAM1 v2b regression run (CAM1 is the tuning stream and may be reused); CAM2 is now a regression stream only, not evidence.

| # | Fix | Level | Expected effect (v2b numbers, estimates) | Risk of new false alarms | Files |
|---|---|---|---|---|---|
| 1 | **Separate "paused for a logged/auto watering" from DEGRADED.** New system status (e.g. `PAUSED_WATERING`), stale timer does not run during a watering period up to `watering.max_hours`; DEGRADED only after that, or for unexplained gaps. Keep the pause visible to the controller | code/config | Healthy-run DEGRADED from 116/119 frames (28 %) to about 0-5 %. Does **not** restore sight: it makes the status honest | none (reporting only). Risk: a controller that treated DEGRADED as "check camera" now sees a pause; say so in the contract | `molddet2/detector.py` (`_degraded_reason`), `system.py` (`camera_status`, `PRIORITY`), `outputs.py`, `results.py`, `defaults.yaml`, tests `test_v2_fixes.py`; design 3.1 and 7 text |
| 2 | **One-sided watering recovery.** End when every channel of the bed median is no longer darker than `(1 - recover) x pre` (or when the darkening slope has flattened), not when it is within ±5 %. On timeout do not wipe white state if the bed is brighter than pre | code (+ design wording) | Removes the 24 h timeouts (3 of 8 CAM1 waterings) and the overhang: suppression from 150/139 h to about the physical 5 % time (112/109 h), i.e. about 27 % instead of 34-37 %; fewer re-anchors after timeouts | low: white still needs its own rise `D`, and a slightly wet bed lowers `D`; green unaffected | `gates.py` (`watering_recovered`), `framegates.py` (`_watering`), `defaults.yaml` (tag), tests |
| 3 | **Fog before card health, and keep fallback frames out of the references.** If the veil rises by more than `veil_delta`, return REJECT_FOG even when uniformity also fails; never append a fogged or fallback frame to the short/gate/rolling references | design gap + code | Fog-driven re-anchors on the healthy run from 1 (CAM1) and 5 (CAM2) to about 0; BASELINE_BUILDING on CAM2 healthy from 85 to about 29 frames; white keeps its anchors through fog. The 10 mm cobweb runs lose their mid-run re-anchors | low. Fewer frames analysed in fallback (those were WATCH-only anyway). A real uniform soiling with a veil rise would now read as fog instead of card failure for a while; the 24 h card-degraded timer still catches persistent cases | `detector.py` (order), `framegates.py` (`card_health`, `card_gates`), `card.py` (`health_failures`), `analysis.py` / `refstore.py` (ring append), tests (fog with non-uniform veil) |
| 4 | **Gate reference from all frames with a healthy card reading** (including suppressed ones; the card stays dry), and compare the lighting jump against a short (3-6 h) reference as design 3 intends ("fast jump") | code | REJECT_LIGHTING from 134/150 frames to about the AE steps (which are 6-10 %, below ln 1.5, so near 0) | low: a real fast change is still a jump against a fresher reference | `refstore.py` (`gate_reference`, a card-row history independent of OK frames), `state.py`, `framegates.py` (`card_gates`), tests |
| 5 | **Evaluate the green rule during watering**; suppress only white activation and reference updates | design | Green OK frames rise by about the watering share (roughly 25-35 % more frames); green delay median expected to fall from 19 h toward the 3-frame confirmation (estimate, must be measured); fewer RATE_STARVED | low to moderate: wet casing is darker and may shift hue; droplets give glare. Needs a rung-2 check (wet-casing photos through the green rule) before claiming it. White unaffected | `framegates.py` (`dynamic_gates`), `detector.py`, `analysis.py` (green-only path; machines advance for green only), `machine.py`, design 3.1, tests |
| 6 | **WATCH-only white policy at every stage** (config `white.alarm_policy: watch_only`, default for the FYP). Label: "white growth, inspect (cobweb, mycelium, pins or early Trichoderma)". Keep GREEN_AFTER_WHITE using the white history | design decision | White alarms on no-mold runs 0 by construction; cobweb becomes a WATCH metric. Removes the need to trade cobweb recall against fruiting false alarms | none for alarms. WATCH noise to the farmer must be measured (episodes per week) | `analysis.py` (`_label`), `defaults.yaml`, `system.py`, design 5.5, report text |
| 7 | **Decouple white neutrality from `green.s_min`** and test the change, not the mixture: require all channels to rise and the sub-cell saturation to fall (`S(t) <= S_ref - delta`) or the unmixed added colour to be neutral. Fixed by physics (JUDGE), not tuned | design | Edge sub-cells with `D` 0.1-0.5 would activate: regions of several sub-cells, area and slopes closer to truth. Expected to raise synthetic cobweb WATCH recall; it will **not** rescue 3 mm/day (geometry) or runs without growth windows | **high** for white alarms: fruiting whitening and mycelium breakthrough also desaturate and brighten (the 9-36 sub-cell regions at frames 172/209). Only acceptable together with fix 6 | `rules.py` (`white_evidence`), `pixels.py`, `defaults.yaml` (new JUDGE key), design 4.2, tests |
| 8 | **Mushroom guard**: PROBABLE_MUSHROOM must not hide a region whose cap-like component keeps growing beyond cap growth or keeps its area growing in both windows; require a cap to persist for several frames; report PROBABLE_MUSHROOM at WATCH level | design | Removes the 3 h and about 22 h cobweb-as-cap episodes | low to moderate: more WATCH on real clumps | `analysis.py` (`_label`, `_caps_for_region`), `mushroom.py`, `regions.py` (`set_diffuse`), design 5.4 |

Not proposed: lowering `A_min` / `g_on` or raising `s_min` again. The sweeps already showed these buy cobweb only with fruiting false alarms, and the optimum was one event wide.

Order of work: 1-4 first (code, low risk, they change gating not detection rules; re-run CAM1 regression after each), then 5 (needs the wet-casing check), then decide 6 (a reporting decision), and only then 7 and 8. Re-freeze the config on CAM1 after 1-5 if any tuned value is touched (it should not be).

---

## 5. Is cobweb detection by colour and shape realistic with this camera?

No, not as an alarm. Reasons:
- **Colour:** cobweb is white-grey. On bare casing it is a strong brightening (as here); on casing covered by white mycelium, on caps, or during fruiting it adds little contrast (design 9 already says white on white "may be invisible to any RGB method at this resolution"). Any neutral-brightening rule that fires on cobweb also fires on mycelium breakthrough, pin flushes and the white stage of Trichoderma; the CAM1 sweep reproduced this exactly (`s_min` >= 0.12: fruiting false alarms).
- **Shape:** at about 1 mm per pixel the rim cue is 6 pixels, and young colonies of any kind are roundish. The synthetic run shows the cap test can swallow a cobweb disc; the opposite (a cap clump read as cobweb) is equally likely on real data.
- **Growth:** the two-window growth test is the only real discriminator, and it needs many consecutive OK frames, which a chamber with watering and fog will not always give. Cobweb at 3-5 mm/day is below the design's detectable range for days.
- **Evidence status:** no real cobweb image exists in the project; rung 4 (props) would test props, not cobweb.

Recommendation for the report: list cobweb as a **known limit** of an RGB-only, 640 x 480 system. Implement the WATCH-only white-anomaly policy (fix 6): "growing neutral white region, inspect". Report its WATCH recall on synthetic cobweb and its WATCH rate on no-mold runs, never as cobweb detection. Possible future routes (not for this FYP): the standard lens (about 0.2 mm/px) for texture and rim cues, a texture-loss cue (cobweb blurs the casing texture underneath), or "caps being covered" as a cue.

---

## 6. Validation without CAM1/CAM2: a fresh CAM3 stream

CAM1 tuned the config; CAM2 was tested once and has now been read frame by frame for this diagnosis. Neither can carry new evidence.

**Pre-registration (write and hash before generating CAM3):** detector version and frozen config hash (tuned on CAM1 only), generator version, CAM3 seeds, scenario list, metrics and pass criteria below. Run once; report whatever comes out.

**Generator needs (new code, CAM1/CAM2 output must stay byte-identical; check by regenerating one CAM1 scenario and comparing hashes):**
- `synth/scenarios_v2.py`: `CAMERAS` gains `CAM3`; disturbance seed `[777, 2]`, new light phase; consider fresh seed families (e.g. bed seed 303 plus two more beds 404 and 505 for independent no-mold runs).
- `synth/card.py`: `BOARDS["CAM3"]` with a different card position (and `write_fragment` for `card_rects.yaml`).
- `synth/scenarios_v2b.py` (or a new `scenarios_v2c.py`): `SEEDS["CAM3"]` and the scenarios below.
- `evaluate2.py`: CAM3 in `--cams`; per-camera `card_rects.yaml` already handled.

**Scenarios:**
1. No-mold, 17 days, **three independent beds** with independent disturbance timelines (so camera-weeks are independent and the false-alarm bound means something), card healthy; plus one dirty-card and one card-removed run.
2. Two disturbance variants, labelled as sensitivity runs: (a) the v2b timeline model (comparability), (b) a "light, frequent" watering model (daily, 5-12 % darkening, longer drying) with a weak daily lighting cycle (AE-locked LED chamber). Pick the parameters from physical reasoning before running, not from detector output.
3. Green (peat, mycelium, teal) at 3, 10 mm/day; centre, edge and **corner** starts (missing in v2b).
4. Cobweb **in the cropping phase** (start day 10-14 after casing, mature references), radial 5, 10, 20, 40 mm/day (design 8.2 S5), centre/edge/corner, on bare casing and on mycelium-covered casing, rendered with a diffuse halo (rim 5-15 mm, irregular outline), plus a minority rendered as discs to test fix 8; one case of cobweb covering caps.
5. White negative controls: mycelium breakthrough patches in the case run, fruiting whitening, pin clumps with stipes and touching caps, a harvest.

**Metrics and pass criteria (proposed):**
- No-mold: alarm episodes (expect 0) with the exact Poisson bound over the independent camera-weeks; WATCH episodes per week (white policy noise).
- Healthy runs: DEGRADED <= 5 % of frames; paused (watering) frames <= the generator's physical time above 5 % darkening + 2 h per watering; REJECT_FOG > 0 on fog frames; re-anchors attributable to fog = 0.
- Green: recall not worse than v2b (8/8 per camera) and median delay below the v2b 19 h; no green activation on wet casing (scenario 2b).
- Cobweb: WATCH recall by speed (delay curve against speed as design 5.3 asks), PROBABLE_MUSHROOM on halo-rendered cobweb = 0, cobweb never raises an alarm under the WATCH-only policy.
- Report the white-evaluable share (OK frames with a rolling reference and both growth windows) per run, as a standing metric.

**What CAM3 still cannot show:** anything about real cobweb, real fog, real watering or real lighting. The suppression and lighting numbers need rung 3 (a real 17-day no-mold cycle with every watering logged); cobweb needs real images, which the project does not have.

---

## 7. Corrections to earlier documents

- `v2-bugs.md` item 2: the cause is the neutrality test on partly covered sub-cells and the lack of white-evaluable frames, not low cobweb contrast. `D` and `E` exceed `k_w` sigma by 1.5 to 6 times on the cobweb edge.
- `v2-bugs.md` item 3: the 7 h "no OK frame" DEGRADED messages come from the stale timer (6 h) running through expected watering pauses; the long pauses come mainly from the two-sided recovery test, not from the generator's drying time alone.
- `synthetic-v2-evaluation.md` 6: "card checks fail only on fog frames" is true, and it has a consequence the evaluation did not note: the fog gate never ran (0 REJECT_FOG in 6,432 frames) and fogged frames were analysed in fallback or caused re-anchors.
- `synthetic-v2-evaluation.md` 9.1: the one CAM1 cobweb detection depended on a single active sub-cell and was delayed about 22 h by a cap mislabel; it should not be read as partial cobweb capability.
