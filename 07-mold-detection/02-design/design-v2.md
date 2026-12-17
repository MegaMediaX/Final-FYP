# Mold detection: algorithm design v2

Status: design for review (17 Dec 2026). Replaces `design.md` (v1) for implementation. v1 stays unchanged, for the record.
Design only: no code was written or run and no hardware was touched.
Inputs read: `02-design/design.md`, `02-design/design-review.md` (3 Critical, 7 High, 8 Medium, 7 Low), `04-tests-and-results/hf-colour-profile.md`, `synthetic-evaluation.md`, `hf-smoke-test.md`, `00-requirements/requirements.md`.

Fixed constraints (from the brief, unchanged): runs on the laptop; RGB grid cells with sub-cells; no CNN and no training; no grayscale image; growth rate over time is the primary method; baseline reset at casing.

---

## 0. Summary

- **What changed and why.** v1 compared everything with a baseline frozen at casing. On a real cycle the bed itself changes colour (brown peat to white mycelium), so v1's gates would reject every frame mid-cycle (review C1). Its growth rate was measured inside fixed 85 mm cells, so whether a patch was caught depended on where it started on the grid (C2). Its green score was relative to peat, so it missed green on white mycelium and teal mold on peat (C3). The synthetic run confirmed the practical symptoms: with v1 defaults 4 of 5 no-mold scenarios false-alarmed, and after re-tuning one value white recall fell to 0.42 (`synthetic-evaluation.md`).
- **v2 in one paragraph.** Each frame is linearised and put in **card units** with a two-point (white and black patch) correction per channel. A **card health check** decides whether that correction can be trusted. Frame gates compare with a **rolling reference** (the last 24 h of good frames), so they catch fast faults (fog, AWB jumps, tint, watering) but not slow biology. **Green** is an absolute per-pixel colour rule taken from the HF profile (green-to-teal hue, moderate saturation, green above red), counted as a pixel fraction per 16 px sub-cell; it works on peat and on white mycelium. **White** is a neutral brightening above both the sub-cell's own rolling reference and the bed median. Both rules feed **connected regions** whose area is measured in **mm²** with a linear-light coverage estimate, so growth (mm²/day) does not depend on grid alignment. A white region is flagged only if it grows in **two non-overlapping 12 h windows**. During fruiting, regions are split into compact, sharp-rimmed parts (probable mushrooms) and a diffuse remainder; only a growing diffuse remainder is a white anomaly.
- **Parameters.** Five tuned values (section 6). Everything else is fixed by the image format, by physics, or by stated engineering judgement, and is not tuned.
- **Validation.** A full 17-day no-mold cycle, thresholds frozen before testing (tune on CAM1, test on CAM2 or a second cycle), event-level metrics with exact confidence intervals, synthetic frames encoded with the real ESP32 quantisation tables, and a claims ladder that says plainly what each kind of evidence can and cannot support (section 8).
- **Recommendation for Ameer (his decision, not ours):** lock auto white balance and auto exposure in the camera firmware, at an exposure where the white card reads about 160-180/255 in its brightest channel (section 2.4). v2 works without the lock, but with less margin.

---

## 1. Pipeline

| # | Stage | Out |
|---|---|---|
| 1 | Ingest (UTC epoch time internally) | RGB uint8, timestamp, or REJECT_CORRUPT / REJECT_ORDER |
| 2 | Linearise (LUT, gamma 2.2) | linear RGB |
| 3 | Card read and card health | W_c, K_c per channel, card status |
| 4 | Two-point normalisation | card-unit image m (white = 1, black = 0 per channel) |
| 5 | Sub-cell statistics | per 16 px sub-cell: mean m_c, validity, green pixel fraction F_G |
| 6 | Fast-change gates against the rolling 24 h reference | frame status |
| 7 | Rule evidence per sub-cell | green-active, white-active (with latch and anchor) |
| 8 | Regions and coverage | connected regions, area (mm²) per frame, history from stored frames |
| 9 | Growth and classification | region growth (mm²/day), mushroom split during fruiting |
| 10 | Persistence and hysteresis | CLEAR / WATCH / FLAGGED per region; per-cell report |
| 11 | Outputs | frame and cell CSVs, region CSV, annotated JPEG, `status.json` |

As in v1, frames that fail a gate are logged but never enter references, slopes or persistence counters; counters freeze, they do not reset.

### 1.1 Grid (kept for reporting, not for decisions)

- Sub-cell 16 x 16 px, cell 5 x 5 sub-cells, 8 x 6 = 48 cells on a 640 x 480 ROI, as in v1. This satisfies the brief's "grid cells subdivided into sub-cells".
- 16 px aligns with JPEG blocks for both 4:2:0 (16 x 16 MCU) and 4:2:2 (16 x 8 MCU). Which one the OV2640 uses is read once from the SOF0 header of a real CAM1 frame (step 0 of the implementation order).
- **Decisions are made on regions, not on cells.** Each cell row in the log reports the region area that falls inside the cell (mm²) and its slope, so a "growth rate per grid cell" is still available for the report and the display. The alarm does not depend on it.

### 1.2 Ground-area map (new)

- One calibration photo of a printed square grid (for example 20 mm squares) laid on the casing surface gives the ground area `a(s)` in mm² of every sub-cell. For a fisheye lens the squares shrink toward the edge; `a(s)` is interpolated from the detected squares.
- Without a calibration photo: uniform `a(s) = (bed width mm / ROI width px)² x 256`. With a 120-degree lens covering about 680 mm in 640 px this is about 290 mm² per sub-cell (17 mm side). With the current standard lens (about 130 mm field) it is about 10.5 mm² (3.3 mm side).
- Every spatial and growth threshold in v2 is in mm or mm²/day, so a lens change needs a new calibration photo, not new thresholds (review H7).

---

## 2. Illumination: card, health check, rolling reference, exposure plan

### 2.1 Two-point card normalisation (review fix 4, H2)

- A laminated matte card with a light-grey patch (about 80 % reflectance, so it never clips) and a matte black patch sits at bed level, inside an excluded cell. Place it **not** in the most vignetted corner: inside the central 70 % of the image width, at the bed edge, raised a few mm and tilted slightly so water runs off, and outside the watering line.
- Per frame and channel c, take trimmed means (10 % each end) of the patches in linear light: `W_c(t)`, `K_c(t)`.
- **Card units:** `m_c = (mu_c - K_c) / (W_c - K_c)`, clamped below at 0.005.
  - This removes per-channel gain (AWB, AE) **and** a uniform additive offset (lid veil, flare, black level). v1 removed gain only.
  - It does not remove channel mixing (colour-correction matrix) or spatial lighting changes. The health check and the optional second card address these.
- For the colour rules, card-unit values are re-encoded `p_c = m_c^(1/2.2)`, so the white card is 1 and the HF thresholds (which were measured on gamma-encoded phone images) apply on a comparable scale.

### 2.2 Card health check (new)

The card is the reference for everything, so it is checked every frame. Limits are engineering judgement, fixed, not tuned.

| Check | Fails when | Catches |
|---|---|---|
| Patch uniformity | coefficient of variation inside either patch > 0.08 in any channel | droplets, splashes, mycelium on the card, partial shadow |
| Contrast | `min_c (W_c / K_c) < 3` | heavy fog, soiled black patch |
| White chroma drift | `ln(W_G/W_R)` or `ln(W_B/W_G)` differs from the value at installation by > 0.05 | yellowing or soiling of the white patch, tinted condensation |
| Second card (optional) | per-channel ratio card1/card2 differs from installation by > 5 % | a lighting gradient change (one LED strip dimming) |
| Absolute level (only if AE is locked) | any `W_c` differs from installation by more than a factor 1.25 | slow soiling, LED ageing |

- One failed frame: the frame uses **fallback mode** and is marked `CARD_FALLBACK`.
- Card failing for 24 h: status `DEGRADED` with message `clean or replace reference card`.
- **Fallback mode** (no usable card): bed-referenced normalisation as in v1 global mode, but against the rolling reference, not the casing baseline. Per channel, subtract `o_c(t) = median over valid, non-active sub-cells of [ln m_c(s,t) - ln R_c(s,t)]`. For the green pixel rule, apply gray-world gains to the frame (HF profile: ±10 % white-balance shifts then change flagged cells by under 2 %). Green and white flags raised in fallback mode are reported as `WATCH (card unavailable)`, never as alarms.

### 2.3 Rolling references (review fix 1, C1)

v2 keeps three references per sub-cell. Each does one job.

| Reference | Definition | Used for |
|---|---|---|
| **Short** `S(s,t)` | median of OK frames in the last 6 h | global-event and watering detection (fast change) |
| **Gate** | median of card readings and bed medians over OK frames in the last 24 h | lighting, tint and fog gates |
| **Rolling** `R(s,t)` | median of OK frames between t-48 h and t-24 h (at least 6 frames; otherwise extended back to 72 h; otherwise "reference unavailable") | white-rule activation |
| **Casing** | median of 6 good frames starting 6 h after the `casing` event (wet, freshly opened chamber excluded, review M5) | green newness, days since casing, stage |

- The rolling reference never straddles a re-anchor (section 3.2): after a re-anchor, only post-step frames are used, minimum 6.
- Consequence, stated plainly: **the detector is blind to new white activations for about the first 30 h after casing or after a rebaseline** (no rolling reference yet). Green still works from 6 h + 6 frames after casing.
- The rolling reference turns the white rule into a **high-pass filter in time**: only whitening that is faster than the bed's own trend over 24-48 h can activate it. Slow, uniform colonisation does not. This is the intended behaviour, and it is also a limit (section 9).

### 2.4 Exposure plan (recommendation; Ameer's decision)

The brief requires AWB and AE to be disabled; the current firmware does not do it (requirements 2.2). This is a hardware decision for Ameer. Our recommendation:

1. In `camerascode_camera.ino`, after sensor init: `set_whitebal(s, 0)`, `set_awb_gain(s, 0)`, a fixed `set_wb_mode`, `set_exposure_ctrl(s, 0)`, `set_aec2(s, 0)`, a fixed `set_aec_value`, `set_gain_ctrl(s, 0)` and a fixed `set_agc_gain`.
2. Choose the fixed exposure with the LEDs and diffuser in place so that the **white card reads about 160-180/255** in its brightest channel.
   - Why not 200 (the review's figure): mushroom caps rise toward the lid LEDs. At an LED height of about 200 mm above the casing, a cap top 60 mm higher receives (200/140)² = 2.0 times the irradiance. A cap with card-like reflectance would then read 2 x 0.41 = 0.82 linear, or 233/255, still below the 250 clip level. At a card level of 200/255 (0.58 linear) it would clip.
   - Dark end: peat at about 15 % of the card's reflectance reads about 0.06 linear, about 70/255; its blue channel about 50/255. That is enough to keep JPEG rounding errors below about 0.05 in log units.
3. Keep the firmware's warm-up frame discard (first-frame green tint).

If the lock is not done, v2 still runs: the card corrects per-channel gains, and the gates reject fast AE/AWB jumps. What is lost: the absolute-level card check, and protection against non-linear in-camera processing that changes with exposure.

---

## 3. Frame gates (fast change only)

Evaluated in order; the first failure sets the status. All thresholds are fixed by judgement.

| Status | Rule |
|---|---|
| `REJECT_CORRUPT` | does not decode, or not 640 x 480 |
| `REJECT_ORDER` | timestamp not later than the last processed frame |
| `REJECT_DUPLICATE` | all sub-cell means within 1e-4 of the previous frame (stale buffer) |
| `REJECT_DARK` | the **median of each of the three channels** is below 0.02 linear, or any `W_c` < 0.05 (LEDs off). v1 used the channel sum, which is luminance in disguise (review M1) |
| `REJECT_TINT` | card white chroma `ln(W_G / ((W_R+W_B)/2))` differs from the 24 h gate reference by > 0.15 |
| `REJECT_LIGHTING` | any `|ln(W_c / W_c^24h)|` > ln 1.5 (a fast jump). A cumulative change > ln 4 against installation gives `DEGRADED` (gross fault), not a reject |
| `REJECT_FOG` | veil `V = mean_c K_c/W_c` exceeds its 24 h reference by > 0.10, or exceeds 0.35 in absolute terms. Mild veil is not rejected: the two-point correction removes it (review M4) |
| `REJECT_LOWVALID` | valid sub-cells < 70 % of the ROI |
| `SUPPRESSED_WATERING` | inside a logged or auto-detected watering period (3.1) |
| `GLOBAL_EVENT` | 3.2 |
| `OK` | passed |

The v1 texture-based fog gate (bed texture against casing) is removed. It was tripped by normal colonisation (review C1), and the card veil now does its job.

### 3.1 Watering (review M2)

- A `watering` row in `events.csv` starts a suppression period.
- **Auto-detection:** if every channel of the bed median darkens by more than 10 % against the short reference `S`, and at least half of the valid sub-cells darkened, the frame starts an `WATERING_AUTO` period (logged as an event).
- The period ends when the bed median is no longer more than 5 % darker than its pre-watering level in any channel (one-sided since v2.1: a brighter bed counts as recovered), or after 24 h, whichever comes first. Casing takes many hours to dry; v1's fixed 3 h was too short.
- At the end, the references re-anchor (3.2), and slopes never use frames from inside the period.
- **v2.1:** the pause is reported as system status `PAUSED_WATERING` (not DEGRADED; the stale-frame timer does not run inside it, up to `watering.max_hours`). The **green rule keeps running** on suppressed frames (`watering.green_runs`): wetting darkens casing, mycelium and caps but cannot create pixels with hue 80-200 degrees and g > r, so it cannot fake green; the residual risk (hue shift of wet casing, droplet glare) needs a rung-2 check with wet-casing photos. White evidence, the reference ring and the casing reference are frozen during the pause.

### 3.2 Global event and re-anchor

- For each valid sub-cell, `J(s) = median over channels of |ln m_c(s,t) - ln S_c(s,t)|`. The median over channels, not the max, so one noisy dark channel cannot trigger it (review H6).
- If more than half of the sub-cells have `J > 0.15`, the frame is `GLOBAL_EVENT`.
- **Re-anchor:** if 3 consecutive frames are `GLOBAL_EVENT` but agree with each other (median `J` between them < 0.05), the change is a new normal (for example a lamp replaced, a wet bed, the camera bumped and resettled). The short, gate and rolling references restart from these frames, the event is logged as `REANCHORED`, and white activations are paused until the rolling reference has 6 post-step frames.
- If global events continue without agreement for 6 frames: `DEGRADED`, `persistent global change: check camera/lighting`.

### 3.3 Rate starvation (review M3)

If either half of the white growth window (section 5.3) has fewer than 4 OK frames, no new white evidence can form. If that lasts 24 h, status is `DEGRADED` with `RATE_STARVED`. The share of OK frames per day is logged.

---

## 4. Rules at sub-cell level

### 4.1 Green: absolute pixel-colour rule (review fix 3, C3)

**Per pixel** (in the re-encoded card units `p`, section 2.1), a pixel is **green-coloured** if all hold:
1. `p_G > p_R` (green beats red; peat, compost, straw and caps are red-dominant, so they fail by construction);
2. hue between 80 and 200 degrees (green through teal; the HF mold was teal-leaning);
3. saturation `S = (max - min) / max >= s_min` (tuned, default 0.10);
4. value `max_c p_c` between 0.15 and 0.90, and not clipped.

This is HF Rule B, moved from 80 px cells to 16 px sub-cells and from raw phone colour to card units.

**Per sub-cell:** `F_G(s,t)` = share of valid pixels that are green-coloured (0..1). This is also the sub-cell's **green coverage** for area measurement.

**Green-active** (with hysteresis):
- turns on when `F_G >= f_G` (tuned, default 0.15) **and** the sub-cell was not green at casing: `F_G^casing(s) < f_G / 2`;
- stays on while `F_G >= f_G / 2`.

Checks with v1's own example colours (linear), worked in re-encoded card units:

| Surface | linear (R,G,B) | encoded | hue | S | Green pixel? |
|---|---|---|---|---|---|
| Pale peat | 0.25, 0.18, 0.12 | 0.53, 0.46, 0.38 | about 32 deg | 0.28 | no (red highest) |
| White mycelium | 0.60, 0.60, 0.55 | 0.79, 0.79, 0.76 | 60 deg | 0.04 | no (G not > R, S low) |
| Teal mold on peat (review C3 case) | 0.12, 0.16, 0.14 | 0.38, 0.43, 0.41 | about 151 deg | 0.12 | **yes** (v1 GS = -0.25, missed) |
| 50 % spores over mycelium, per pixel | 0.375, 0.425, 0.335 | 0.64, 0.68, 0.61 | about 93 deg | 0.10 | **yes, just** (v1 GS = -0.15, missed) |
| Dark green spores | 0.15, 0.25, 0.12 | 0.42, 0.53, 0.38 | about 104 deg | 0.28 | yes |

What this means:
- **Green over white mycelium** is handled because the rule is absolute, not relative to peat. At pixel level (about 1 mm per pixel with the wide lens) a pixel must be roughly half covered by spores before it passes at `s_min` = 0.10. The sub-cell then needs 15 % of its pixels to pass. Thin, pale spore dusting on mycelium is below this and will be missed until it thickens: this is a stated limit, not a bug.
- **Static green objects** (a green tie, a label, the card's own border) that are visible at casing never activate, because of the casing newness test. A green object that appears later (a dropped leaf) will activate; it is an "inspect" case either way.
- **Why the change test uses the casing reference, not the 24-48 h rolling reference** (a deliberate departure from the review's suggestion): `F_G` counts pixels of absolute colour, so it is not disturbed by the casing-to-mycelium colour change that broke v1. A rolling reference would instead miss green that develops slowly: if a patch takes a week to cross `f_G`, its value 36 h earlier is already above `f_G / 2`, and it would never activate.
- **Distractors from the HF set that remain:** yellow-green ties are cut by the 80-degree hue edge; blue-teal ties pass the hue test and are only removed by the casing newness test. Black mold is not detected (stated limit).

### 4.2 White: neutral brightening above self and bed

For each valid sub-cell, against the rolling reference `R`:
- `D(s,t) = min over channels of [ln m_c(s,t) - ln R_c(s,t)]`: how much the least-brightened channel rose. A surface whitens only if all three rise.
- `E(s,t) = D(s,t) - median over valid, non-active, non-mushroom sub-cells of D`: the excess over the bed. Active and mushroom sub-cells are excluded from the median in every place it is used (review L4).
- `sigma(s)`: the sub-cell's own noise, `1.4826 x MAD` of frame-to-frame differences of `D` over the last 48 h of OK frames, divided by √2, with a floor `sigma_floor` measured once on a static real scene (step 0; placeholder 0.02 until measured).

**White-active** turns on when all hold:
1. `D >= k_w x sigma(s)`: the sub-cell itself brightened. This stops an unchanged cap or mycelium patch from looking "whiter than the bed" when the bed darkens after watering (review M2);
2. `E >= k_w x sigma(s)`: it brightened more than the bed. This removes uniform colonisation and residual lighting drift;
3. **neutral**: the sub-cell's mean colour in re-encoded card units has saturation `< s_min`. White is defined as "bright and not coloured", so the rule is chromatic (review M1), and yellowing or browning caps and green patches are excluded. It reuses `s_min`, so no new parameter.

`k_w` is tuned (default 4). When a sub-cell turns on, its **anchor** is frozen: the rolling reference values `R_c(s)` at that moment. It stays active while `D_anchor >= (k_w / 2) x sigma(s)`, measured against the anchor, so a fully covered sub-cell whose brightness has levelled off stays active and a finished patch does not disappear when the rolling reference catches up with it.

**Coverage** (used for area): in linear light, a sub-cell with a fraction `f` covered by a surface of colour `w` over a background `b` has mean `(1 - f) b + f w`, so `f` is linear in the mean. Per active sub-cell and its neighbours:
`f(s,t) = median over channels of clip[(m_c(s,t) - R_c^anchor(s)) / (w_c - R_c^anchor(s)), 0, 1]`,
where `w_c` is the median colour of the region's most-brightened quarter of sub-cells (or its brightest sub-cell when the region has fewer than 4). Values are first corrected for the bed-median change since the anchor time. This gives sub-cell coverage between 0 and 1, so a patch that straddles a sub-cell boundary is counted in both, in proportion.

---

## 5. Regions, growth and classification (review fix 2, C2)

### 5.1 Regions

- Each frame, 4-connected components of active sub-cells are found, separately for green and for white.
- The **region support** `C+` is the component dilated by one sub-cell, so the partly covered leading edge counts.
- **Region area:** `A(C,t) = sum over s in C+ of a(s) x coverage(s,t)` in mm², with coverage = `F_G` for green and `f` for white.

### 5.2 Area history without tracking

The per-sub-cell card-unit means of every OK frame of the last 72 h are kept (1,200 sub-cells x 3 channels x 72 frames; under 1 MB). The area history of a current region is recomputed from them: `A(C,tau)` for every past OK frame tau in the window, using the same support, anchors and `w`. There is no region tracking, so merges and splits need no special handling. The history includes the time **before** the region was active, so growth that started below the detection level still counts in the slope.

### 5.3 Growth evidence

- `G1` = Theil-Sen slope of `A(C,.)` over [t-24 h, t-12 h]; `G2` = Theil-Sen slope over [t-12 h, t]; both in mm²/day; each needs at least 4 OK frames.
- **White ON evidence:** `A(C,t) >= A_min` **and** `min(G1, G2) >= g_on`.
  - Two non-overlapping windows are two independent checks of sustained growth (review H3). A one-off step (an object dropped on the bed, an uneven drying edge) raises at most one half and fails.
  - The growth rate reported is the Theil-Sen slope over the full 24 h.
- **Green ON evidence:** `A(C,t) >= A_min`. Green colour plus newness since casing is specific enough that growth is not required to switch on. The growth rate is computed and reported the same way. This departs from the brief's "growth rate is primary"; the report must say so (review L6). The brief's reason for growth (white cobweb vs white mycelium) does not apply to green.
- **OFF evidence** (both rules): `A(C,t) < A_min / 2`.

**Why region growth fixes C2.** In v1 the required growth was a share of a fixed 85 mm cell, so a patch growing at 1 cm/day from a cell corner never qualified. In v2 the area is summed over the whole connected region with fractional coverage, so a patch has the same area wherever it lies relative to the grid. What remains is quantisation noise in `f` at the patch edge (17 mm sub-cells), which does not depend on start position in expectation. Scenario S5 must confirm this with centre, edge and corner starts.

**Predicted white detection time** (geometry only, ideal coverage, not a measurement): a disc patch starting at time 0 and growing radially at v mm/day has `A = pi (v t)²` and `dA/dt = 2 pi v² t`. With `A_min` = 600 mm² and `g_on` = 400 mm²/day, the first-half slope condition binds:

| Radial speed v | Reaches A_min | Both halves >= g_on | Flag (+3 frames) |
|---|---|---|---|
| 5 mm/day | 2.8 days | about 3.3 days | about 3.4 days |
| 10 mm/day | 1.4 days | about 1.4 days | about 1.5 days |
| 20 mm/day | 0.7 days | about 0.9 days | about 1.0 day |

These are slow by alarm standards, which the brief allows (requirement 1.13). Delay is reported as a curve against growth speed, not as one target (review H3).

### 5.4 Mushroom fruiting versus white anomaly (review H1)

Applies to white regions from `days since casing >= 7` (pinning) onward, or after the first `pinning` / `harvest` event.

1. Inside the region's bounding box (plus 1 sub-cell), a **pixel mask** is made at full resolution: pixels whose min-channel card-unit value is above the midpoint between the region colour `w` and the anchor background.
2. Its connected components are classified as **cap-like** when both hold:
   - **compact:** circularity `4 pi area / perimeter² >= 0.6`, and diameter between 10 and 80 mm (from `a(s)`);
   - **sharp rim:** on radial profiles from the component centre, the min-channel value falls from 80 % to 20 % of the rim step within **6 mm**. Caps have a defined edge and a shadow on one side; cobweb has a diffuse, fading halo.
3. **Diffuse remainder:** `A_diffuse(C,t) = A(C,t) - area of cap-like components`.
4. Decision:
   - if `A_diffuse < A_min`: label `PROBABLE_MUSHROOM`, no alert;
   - if `A_diffuse >= A_min` and the remainder itself meets the two-window growth test (`min(G1, G2) >= g_on` on `A_diffuse`): `WHITE_ANOMALY` (cobweb spreading between or around caps);
   - otherwise: `WATCH`.
5. Decreases never trigger a rule. A `harvest` event (or an auto-detected large decrease) re-anchors the white sub-cells inside affected regions, so the next flush starts clean.

Why these cues and not v1's: v1 used interior texture rise, which is probably inverted for cap interiors (smooth caps are less textured than casing), and a 9-sub-cell size cap that a normal clump exceeds. Rim sharpness and compactness describe the cap outline, which is the most distinctive thing about a mushroom seen from above. Neither cue has been checked on real images. At about 1 mm per pixel the 6 mm rim limit is only 6 pixels, close to what a JPEG at this quality can resolve; with the standard lens (0.2 mm per pixel) it is comfortable.

### 5.5 Stage policy for white alarms

**v2.1 override:** `white.alarm_policy: watch_only` (default). At every stage a flagged white region is reported as `WATCH` with the message "white anomaly: inspect" and never as an alarm; colour and shape at this camera cannot separate cobweb, mycelium breakthrough, pins and early Trichoderma. The table below applies only with `alarm_policy: alarm`.

| Period | White regions are reported as | Reason |
|---|---|---|
| First ~30 h after casing or rebaseline | nothing (no rolling reference) | section 2.3 |
| Case run (days 0-7) | `WATCH` only, never an alarm (config `white.alarm_in_case_run: false`) | Patchy mycelium breakthrough is a genuine fast, neutral, local whitening: the same signature as cobweb. v1 named it the main false-alarm source. Cobweb normally appears later, during cropping; Trichoderma in its white stage turns green and is caught by the green rule. Whether to enable white alarms here is decided after the first real case-run time-lapse, from measured patch growth, not by tuning |
| Pinning and fruiting (day 7 on) | `WHITE_ANOMALY` alert or `PROBABLE_MUSHROOM` (5.4) | |

---

## 6. Parameters

### 6.1 Tuned (five, and only these)

| Key | Default | Range to explore | Justification |
|---|---|---|---|
| `green.s_min` | 0.10 | 0.08-0.15 | HF Rule B. 0.15 halved detections on the HF set, 0.05 added about 40 %. Also the neutrality limit for white (4.2) |
| `green.f_G` | 0.15 | 0.10-0.30 | HF sweep: share of mold-coloured pixels for a flagged area. 0.05 fired on 77 % of HF images, 0.30 on 15 % |
| `white.k_w` | 4 | 3-6 | White activation in units of the sub-cell's own measured noise. 4 sigma keeps per-sub-cell false activations rare before region and growth tests |
| `region.A_min` | 600 mm² | 300-1,200 | About two 17 mm sub-cells, or a disc 28 mm across: the smallest patch the 640 x 480 frame resolves reliably with the wide lens, and a patch worth sending the farmer to look at |
| `white.g_on` | 400 mm²/day | 200-800 | A 15 mm-radius patch spreading 4 mm/day (`2 pi r v` = 377). Separates sustained growth from noise and static objects. It cannot separate caps from cobweb (a pin growing to a 40 mm cap in 3 days adds about 400 mm²/day); 5.4 does that |

Sensitivity to be reported: each of the five at ±50 % of its frozen value, the others fixed (review H5).

### 6.2 Fixed by format or physics (not tuned)

Gamma 2.2 (a gamma error only rescales log thresholds uniformly, review H2); sub-cell 16 px (JPEG block alignment); clip level 250 and clip fraction 5 % per sub-cell; black level 8; trimmed mean 10 %; re-encode exponent 1/2.2; 4-connectivity; `sigma_floor` (measured on a static scene, not chosen).

### 6.3 Fixed by engineering judgement (stated, not tuned)

| Group | Values |
|---|---|
| References | short 6 h; gate 24 h; rolling 24-48 h (extend to 72 h); at least 6 frames; casing reference starts 6 h after casing, 6 frames |
| Gates | dark 0.02; tint 0.15; lighting jump ln 1.5; gross ln 4; veil +0.10 or 0.35 absolute; valid share 70 %; global jump 0.15 on half the bed; re-anchor after 3 agreeing frames; degraded after 6 |
| Watering | all channels -10 % on half the bed; ends at 5 % of pre-level or 24 h |
| Card health | CV 0.08; contrast 3; chroma drift 0.05; second card 5 %; absolute 1.25; degraded after 24 h |
| Green | hue 80-200 deg; V 0.15-0.90; off at `f_G / 2`; casing newness `f_G / 2` |
| White | off at `k_w / 2`; neutrality uses `s_min` |
| Growth | two 12 h halves, at least 4 OK frames each; OFF at `A_min / 2`; rate starved after 24 h |
| Persistence | `n_on` = 3 OK frames spanning at most 12 h and at least 2 h; `n_off` = 6 |
| Mushroom | from day 7; circularity 0.6; diameter 10-80 mm; rim 6 mm |
| Alarm | latch until `ack`; stale after 3 h without an OK frame |

`n_on` is fixed at 3 because the two-window growth test already gives independent evidence for white; for green, 3 frames over at least 2 h guards against a single bad frame.

All hidden constants of v1 (duplicate level, white-patch dark level, baseline validity, minimum span, ground-truth level) are now named here and live in the config (review H5). Config validation exempts frame counts from the "on > off" check (review L1).

v1 had 48 algorithmic keys with no tuning group; v2 has 5 tuned keys and about 40 fixed ones, each fixed for a stated reason.

---

## 7. States, labels and outputs

### 7.1 Region state machine

Per region (identified for the state machine by its largest-overlap predecessor), per rule: `CLEAR -> WATCH -> FLAGGED` after `n_on` frames with ON evidence; `FLAGGED -> CLEAR` after `n_off` frames with OFF evidence. Only OK frames advance it.

### 7.2 Labels and advice (review M6)

- `GREEN_MOLD`: green region flagged.
- `WHITE_ANOMALY`: white region (or its diffuse remainder) flagged, outside the case run.
- `GREEN_AFTER_WHITE`: a green region inside or overlapping a region that was `WHITE_ANOMALY` or `WATCH` 1-6 days earlier. Text: "green after white, consistent with Trichoderma". Not "confirmed": Penicillium, Aspergillus and algae are green too.
- `PROBABLE_MUSHROOM`, `WATCH`, `UNKNOWN`, `MASKED`, `CLEAR`.
- Recommended actions: `inspect_and_remove_patch` (green), `inspect` (white; "reduce airflow **if cobweb is confirmed** by inspection", per the brief's correction 1.9), `clean_or_replace_card`, `check_camera_lighting`. Never act automatically.

### 7.3 Outputs (changes from v1 section 4)

- **Frame log:** adds `card_status`, `W_r/g/b`, `K_r/g/b`, `veil`, `reference_age_h`, `reanchored`, `ok_share_24h`.
- **Cell log:** per cell: `area_white_mm2`, `area_green_mm2`, `rate_white_mm2_day`, `rate_green_mm2_day` (region area falling inside the cell and its slope), mean card-unit colour, label. This keeps "growth rate per grid cell" in the report.
- **Region log (new):** one row per region per OK frame: id, rule, sub-cell count, area mm², G1, G2, 24 h slope, diffuse area, cap count, state, label.
- **Annotated image:** cells drawn as in v1; regions outlined (red green-mold, magenta white anomaly, cyan probable mushroom, yellow watch), with area and rate (for example `W 1,450 mm² +620/d`).
- **`status.json`:** `schema_version: 2`; `flagged_cells` becomes `flagged_regions` with `area_mm2`, `rate_mm2_per_day`, `cells` (list of cell ids touched); adds `card_status`. The controller contract (`system_status`, `recommended_action`, `updated`) is unchanged.
- **State persistence:** the reference ring buffer, anchors, region states and latch are saved atomically after every frame (`.npz` + `.json`). The v1 implementation did not do this (`synthetic-evaluation.md`, known gaps).
- **Time:** UTC epoch internally; local time only in display strings (daylight saving, review L3). `events.csv` is read with retry and a partial last line is skipped (L5).

---

## 8. Validation (review fix 5, H4-H6, M7)

### 8.1 Claims ladder (what each kind of evidence can support)

| Rung | Evidence | Can claim | Cannot claim |
|---|---|---|---|
| 1 | Unit tests and synthetic sequences | The code does what this document says; gates, normalisation, regions and growth behave as designed under the modelled disturbances; grid-position independence | Anything about real mold, real fog or real false-alarm rates |
| 2 | HF set (and Mendeley, when available) | The green pixel rule separates labelled green-mold pixels from their own substrate on real compressed photos (ROC per sub-cell); Mendeley healthy bags give a green false-positive rate on a real clean substrate | Growth, the white rule, Agaricus casing, our camera or lighting |
| 3 | Full 17-day no-mold chamber cycle | An **upper bound** on the false-alarm rate in this chamber, with a confidence interval; gate rejection rates; fog frequency; real noise `sigma` | Recall on real mold |
| 4 | Staged props on the chamber | Detectability and delay **for those props** | That real cobweb or Trichoderma look like the props |
| 5 | Natural contamination, if it happens | A case study | A rate (one or two events) |

The report should present results by rung. It should not present a single precision/recall percentage.

### 8.2 Synthetic data (rung 1)

Changes from v1:
1. **Realistic ESP32 compression.** Read the quantisation tables (DQT) and sampling factors (SOF0) from a real CAM1 JPEG and encode every synthetic frame with them (PIL `qtables=`, `subsampling=`). v1's "JPEG quality about 12" on the PIL scale was far harsher than the camera's `jpeg_quality = 12` on the ESP32's 0-63 scale (review H6).
2. **Measured noise.** Before fixing any threshold, record about 30 frames of a static real scene and measure the per-sub-cell, per-channel frame-to-frame noise. Set `sigma_floor` from it and add matching noise in the generator.
3. **Fix the generator drift first.** In the v1 run, the clean scenario's white evidence climbed from 3 to 53 sub-cells with nothing growing; the cause was not isolated (`synthetic-evaluation.md`). Find it before trusting any synthetic false-alarm number.
4. **Scenarios** (v1 S0-S10, with these changes):
   - S1 lighting: per-channel gain **plus** additive offset **plus** a mild 3 x 3 colour-mixing change; with and without the card.
   - S3 watering: darkening that dries over 12-24 h, uneven (casing darkens, caps and mycelium do not); with and without an event row.
   - S4 case run: uniform and patchy colonisation; **assert at least 80 % OK frames on every day** (review C1) and no alarm (WATCH allowed).
   - S5 cobweb: radial speeds 2, 5, 10, 20, 40 mm/day, each from a **cell centre, a cell edge and a cell corner**; report the delay-versus-speed curve and the spread over start positions (should be small).
   - S6 green: teal on peat; green dither at 10-60 % pixel coverage on white mycelium; white-then-green.
   - S7 mushrooms: pins growing to caps with sharp rims and a shadow crescent, single and in touching clumps; plus a diffuse white halo spreading between caps (must flag).
   - Card faults: droplets on the card, slow yellowing, a shadow over one patch (must go to fallback, then DEGRADED).
5. Synthetic data verifies logic. It is **not** used to tune the five parameters, because the designer controls how separable it is.

### 8.3 Public datasets (rung 2)

- **HF set:** downscale to 640 px, encode with the real CAM1 tables, hand-label 30-40 images with green-region and substrate rectangles, and report the per-sub-cell ROC of `F_G` and the operating point at the default `s_min` and `f_G`. Use gray-world normalisation (there is no card in these photos). Mask the watermark.
- **Mendeley set** (when available): image-level false positives on the 299 healthy bags, using the **region** rule (`A_min`), not "any active sub-cell" (review M7); also a per-cell false-positive rate. Check that black mold does not trigger the green rule.

### 8.4 Chamber runs (rungs 3-4)

1. **Full 17-day no-mold cycle**, casing to end of the first flush, both cameras, 1 h cadence (30 min if storage allows), card in place, AWB/AE locked if Ameer decides so. Log **every** lid opening, watering and harvest in `events.csv`.
2. **Tune/test split, decided before the run:**
   - Tune the five parameters on **CAM1** only. Freeze the config (record its file hash and date in the report) before looking at CAM2 results.
   - Test on **CAM2** of the same cycle. This is a weak test (same chamber, same days, correlated events), and the report must say so.
   - A second cycle, if the schedule allows, is the real test and needs no re-tuning.
   - Do not split by days (tune days 0-8, test days 9-17): the stages differ, so the test would contain fruiting that tuning never saw.
3. **False-alarm rate with exact confidence interval** (Poisson, one-sided 95 %):

   | Observed false alarms | Camera-weeks | Upper bound per camera-week |
   |---|---|---|
   | 0 on one camera, 17 days | 2.43 | 3.0 / 2.43 = **1.2** |
   | 1 on one camera, 17 days | 2.43 | 4.74 / 2.43 = 2.0 |
   | 0 on two cameras, 17 days | 4.86 | 0.62 (optimistic: the cameras share a chamber) |

   So even a perfect run supports only "at most about 1 false alarm per week per camera (95 %)". That is the honest claim.
4. **Staged props (rung 4)**, graded and low-contrast, not cotton balls and green felt (review H4):
   - white: thin teased polyester or cotton wisps, enlarged on an irregular schedule;
   - green: grey-green and teal printed dither at 10-60 % pixel coverage, on matte paper;
   - change them at varied times of day, through the smallest possible lid opening, and log each opening as an event.
   - Report event-level recall with exact Clopper-Pearson bounds (one-sided 95 % lower bound):

   | Detected / staged | Lower bound on recall |
   |---|---|
   | 5 / 5 | 0.55 |
   | 8 / 10 | 0.49 |
   | 10 / 10 | 0.74 |
   | 20 / 20 | 0.86 |

   - Report delay against the props' growth speed, measured from when the prop area reaches `A_min` (so ground truth and the operating rule use the same definition, review H3, M7).
5. **Never introduce Trichoderma or Cladobotryum on purpose.** Natural contamination is logged with photos as a case study (rung 5).

### 8.5 What cannot be proven without a real chamber time-lapse

Said plainly, so the report does not overclaim:
- That real cobweb, real Trichoderma (white and green stages), real mycelium breakthrough and real pins look and grow like the synthetic versions or the props.
- That cobweb on a **fully colonised white casing** has enough contrast to activate the white rule at all. White on white may be invisible to any RGB method at this resolution.
- That real cobweb spreads fast enough to stand out against the 24-48 h rolling reference, and that patchy case-run mycelium does not (this decides `white.alarm_in_case_run`).
- That the mushroom cues (rim sharpness, compactness) separate real caps from real cobweb.
- That real lid fog, real watering and real AE/AWB behaviour match the gate models, and how many frames the gates will cost.
- That the reference card survives 17 days at 90-95 % RH with a usable health status.
- Any real-world recall figure. Within the project deadline, real contamination may never occur; then the strongest honest claim is a bounded false-alarm rate (rung 3) plus prop detectability (rung 4).

---

## 9. Honest limitations

1. **No literature thresholds.** The five tuned values start from the HF profile and from geometry, not from published values for Agaricus beds (none exist, `search-papers.md`).
2. **The white rule detects "neutral local whitening that grows faster than the bed and keeps growing"**, not cobweb. It cannot separate cobweb from early Trichoderma, and during the case run it cannot separate either from patchy mycelium; hence WATCH-only there.
3. **Time scale.** The rolling reference makes the white rule blind to whitening slower than roughly its own threshold per 24-48 h, and blind for about 30 h after casing, rebaseline or re-anchor.
4. **Detection is slow.** A white patch spreading 10 mm/day is expected to flag after about 1.5 days; 5 mm/day after about 3.4 days (geometric prediction, 5.3). Green flags only once spores are dense enough per pixel (roughly half-covered pixels on 15 % of a sub-cell), which for Trichoderma comes 3-5 days after its white stage.
5. **Mushroom separation is heuristic and unproven**; the rim cue is near the resolution limit with the wide lens.
6. **The card is a single point of failure** for absolute colour. The health check makes failure visible, and fallback mode keeps the system running at lower confidence, but a slowly soiling card that stays inside the health limits still biases colour by up to those limits.
7. **Two-point correction does not remove channel mixing or spatial lighting changes.** The second card detects, but does not correct, a gradient change.
8. **Without the AWB/AE lock**, non-linear in-camera processing remains uncorrected.
9. **Surface only, and resolution.** Mold under casing or caps is invisible. With the wide lens, patches under about 25-30 mm across are below `A_min`.
10. **Black and other non-green molds** are not detected by the green rule.
11. **Advisory only.** No laptop-to-controller link exists; the farmer must still log casing (and ideally watering and harvest) events.
12. **Validation ceiling** as in 8.5: one chamber, one or two cycles, props, and possibly no real mold.

---

## 10. Change log v1 -> v2

| Area | v1 | v2 | Review item |
|---|---|---|---|
| Gate references | Fixed casing baseline (cumulative change) | Rolling 24 h reference for lighting/tint/fog; short 6 h reference for global events; gross limit ln 4 -> DEGRADED only | C1 |
| White reference | Casing baseline | Rolling 24-48 h reference, per-sub-cell anchor latched at activation | C1 |
| Exposure | "Fix firmware" note | Exposure plan: lock AWB/AE with card at 160-180/255 (cap clipping worked out); Ameer's decision | C1, H2 |
| Texture fog gate | Bed texture vs casing | Removed (tripped by colonisation); card veil vs 24 h reference instead | C1, M4 |
| Normalisation | Gain only (`1/W`) | Two-point `(mu - K)/(W - K)` per channel | H2 |
| Card | Assumed healthy | Health check (uniformity, contrast, chroma drift, optional second card, absolute level), fallback mode, DEGRADED after 24 h; placement away from the most vignetted corner | H2 |
| Growth | Share of a fixed 85 mm cell per day | Connected regions, area in mm² with linear-light fractional coverage, area history recomputed from stored frames, mm²/day | C2, H7 |
| Spatial units | Sub-cell counts, cell fractions | mm and mm² via a ground-area map from one calibration photo | H7 |
| Persistence | n_on = 4 overlapping-window frames | Growth in two non-overlapping 12 h halves; n_on = 3 with a 12 h maximum span | H3 |
| Green rule | `GS = L_G - max(L_R, L_B)` vs peat baseline, cell mean | HF Rule B per pixel in card units (g > r, hue 80-200, S >= s_min), pixel fraction per sub-cell, newness vs casing | C3 |
| White rule | min-channel excess over bed, rate of E | Own rise AND excess over bed AND neutral (chromatic), noise-relative (`k_w sigma`) | M1, M2 |
| Mushrooms | Blob <= 9 sub-cells and interior texture rise | Pixel-level compact components with sharp rims; only a growing diffuse remainder alarms | H1 |
| Case run | Stricter thresholds (factor 1.5) | White = WATCH only; decision deferred to real case-run data | H1 (and v1's own risk table) |
| Watering | Logged event, 3 h suppression | Logged or auto-detected; ends on recovery or 24 h; re-anchor; slopes skip the gap; own-rise condition | M2 |
| Global events | Max over channels vs previous frame | Median over channels vs 6 h reference; re-anchor after 3 agreeing frames | H6, M2 |
| Starvation | Not handled | RATE_STARVED -> DEGRADED; OK share logged | M3 |
| Baseline | First 6 frames after casing | Starts 6 h after casing; used for green newness and stage only | M5 |
| Dark gate | Channel sum | All three channel medians | M1 |
| Parameters | 48 algorithmic keys, untiered, hidden constants | 5 tuned + named fixed groups; hidden constants moved to config | H5 |
| Labels/actions | "Trichoderma confirmed"; reduce airflow on any white | "Green after white, consistent with Trichoderma"; inspect first, reduce airflow only if cobweb confirmed | M6 |
| Outputs | Cell-level flags | Region log and region flags; cells keep area/rate for reporting; `status.json` schema 2; state persistence required | C2, impl. gap |
| Time | Local clock | UTC epoch internally | L3 |
| Validation | Pair-level P/R, 7-day run used for tuning and testing, PIL q12, cotton/felt props | Claims ladder; full 17-day no-mold cycle; CAM1 tune / CAM2 test (frozen, hashed config); Poisson and Clopper-Pearson bounds; real DQT/SOF0 encoding; measured noise; graded props; start-position and delay-vs-speed curves | H4, H5, H6, M7 |

### 10.1 v2.1 (fix plan items 1-6 and 8 of `05-reports/diagnosis-cobweb-suppression.md`; item 7 not done)

| Item | v2 | v2.1 |
|---|---|---|
| 1 | Stale timer counted the expected watering pause: DEGRADED on 28 % of healthy frames | Status `PAUSED_WATERING`; stale timer off inside a pause of at most `watering.max_hours` |
| 2 | Recovery within +-5 % of the pre level | One-sided: not darker than 95 % of the pre level in any channel |
| 3 | Card health check before the fog gate; fallback frames entered the references and re-anchors | Fog gate first (veil only); fallback frames are analysed (WATCH only) but never stored in the ring or the re-anchor buffer; global-event gate skipped on fallback frames |
| 4 | 24 h gate reference from OK frames only | From every healthy-card reading (`state.card_hist`), suppressed frames included; tint/lighting only (fog moved, item 3) |
| 5 | No analysis during the pause | Green rule runs on suppressed frames; white and references frozen (3.1) |
| 6 | White alarm in fruiting, WATCH in case run | `white.alarm_policy: watch_only`: white is always WATCH "white anomaly" (5.5) |
| 8 | Any compact sharp-rimmed component was a cap | A cap-like component wider than `mushroom.growth_diam_mm` whose area grows at `mushroom.growth_max` in both 12 h halves (or, wider than `growth_diam_hard_mm`, in the last half) is a spreading patch: its area is not subtracted from the region, so it stays white evidence and a WATCH, not PROBABLE_MUSHROOM |

No [TUNED] value was changed. New keys are [JUDGE]/[GUESS] and unmeasured.

### 10.2 v2.2 (`04-tests-and-results/v2-bugs-v3.md` items 1-3; `05-reports/fixes-v2.2.md`)

| Item | v2.1 | v2.2 |
|---|---|---|
| C0 | `reg in rejected` compared `Region` dataclasses with array `==`: `ValueError` whenever the guard rejected one region and another existed; one exception ended the run | Membership by identity. `detector.process_frame` catches any exception per frame: logged with traceback (logger `molddet2`), frame status `REJECT_ERROR`, system status DEGRADED with message `FRAME_ERROR: <type>: <text>`, the previous state is kept and time advances; a latched alarm still outranks DEGRADED |
| C2 | Rate windows (2 x 12 h) and the RATE_STARVED test counted wall-clock hours; daily watering (10-18 h) left under 4 OK frames per window, DEGRADED 12-17 % | Windows are 12 h of analysable time: watering-suppressed spans (`state.pauses`, 72 h) are skipped on the time axis in the starvation test and in region growth (slopes stay per real day); no verdict before 24 h of analysable history. Fog, lighting, dark and card rejections still count as starvation |
| C6b | A cap-like component needed a rim of at most `rim_mm` 6 mm and growth history of its own (24 h) | Extra: rim at most `mushroom.soft_rim_mm` 3 mm; cap-like coverage in each of the last `mushroom.persist_frames` 4 frames; the white region's own growth also triggers the existing growth guard |

No [TUNED] value was changed. New keys `mushroom.soft_rim_mm`, `mushroom.persist_frames` are [GUESS] and unmeasured on real caps.

---

## 11. Implementation order

Reuse the existing `molddet` code where it fits (ingest, linearisation, sub-cell reshape, Theil-Sen, CSV and image outputs). Test first at each step.

0. **Measure before coding** (small scripts, no algorithm changes): read SOF0 and DQT from a real CAM1 JPEG (sampling factors and quantisation tables); record about 30 frames of a static real scene for per-sub-cell noise (`sigma_floor`); take the calibration grid photo for `a(s)`. These need one camera session; if hardware is not available yet, use the archived 7 Dec CAM1 JPEGs for the header read and placeholders for the rest, and mark them as placeholders.
1. **Config v2** with the three parameter groups, validation, and the hidden constants named.
2. **Card module:** two-point normalisation, health check, fallback mode. Unit tests with hand-built patches (droplet, yellowing, shadow).
3. **Reference store:** per-sub-cell ring buffer of OK-frame means (72 h), short/gate/rolling/casing references, re-anchor logic, state persistence to disk.
4. **Gates:** fast-change lighting/tint/fog, dark, global event with re-anchor, watering auto-detection, rate starvation. Synthetic S1-S4 with the 80 %-OK-per-day assertion.
5. **Green rule:** per-pixel test, `F_G`, casing newness, regions, area. Unit tests for teal on peat and green on mycelium (the table in 4.1). Re-run the HF check with real CAM1 encoding.
6. **White rule:** `D`, `E`, `sigma`, neutrality, anchors, linear-light coverage, regions, two-half growth. Synthetic S5 with centre/edge/corner starts; produce the delay-versus-speed curve and compare with the prediction in 5.3.
7. **Mushroom split** and the stage policy. Synthetic S7 (clumps, and a diffuse halo between caps).
8. **Outputs:** region log, cell area/rate columns, annotated regions, `status.json` schema 2.
9. **Synthetic regression suite** with the real-encoding generator, after the v1 generator drift is found and fixed.
10. **Pre-register** the CAM1-tuning procedure and the frozen-config hash, then run the 17-day no-mold cycle and the staged props (section 8.4). Tune on CAM1, freeze, then evaluate CAM2.

Budget note (review M8): steps 0, 9 and 10 (measurement, generator, labelling and metrics with confidence intervals) are about as much work as the detector itself; schedule them explicitly rather than after it.
