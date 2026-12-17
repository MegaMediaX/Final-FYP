# Mold detection design: adversarial review

Reviewer: independent examiner-style review of `02-design/design.md` (17 Dec 2026). Data read: `design.md`, `00-requirements/requirements.md`, `01-sample-data/shortlist.md`, `01-sample-data/search-papers.md`, `04-tests-and-results/hf-colour-profile.md`. No code was run and no hardware was touched. `design.md` was not edited.

All arithmetic below was redone by hand. The design's linear example colours are used where the design gives them: peat (0.25, 0.18, 0.12), white mycelium (0.60, 0.60, 0.55), dark green spores (0.15, 0.25, 0.12), with `eps` = 0.01.

## What is right (briefly)

- Per-sub-cell baselines, log ratios, quality gates that freeze counters, hysteresis, atomic outputs and the long limitations section are all sound practice.
- These numbers check out: 1,200 sub-cells and 48 cells; e^0.25 = 1.28; e^0.15 = 1.16; e^0.34 = 1.40; e^-0.35 = 0.70; 48 x 24 x 17 = 19.6 k rows; 680/640 x 16 = 17 mm; GS of peat to mycelium = -0.29.
- Being honest that WHITE_ANOMALY is not "cobweb" is correct.

The problems are in how the parts interact over a real 17-day cycle. Three of them would leave the detector blind or wrong in the conditions most likely to occur.

---

## CRITICAL

### C1. Gates compare against the fixed casing baseline, so normal bed changes will reject every frame mid-cycle

**What.** Three gates compare the current frame with values frozen at casing. All three are tripped by the normal changes of a healthy cycle:

| Gate | What happens during the case run (peat to white mycelium) |
|---|---|
| `REJECT_LIGHTING`, global mode: abs(o_c) > ln 2 = 0.69 | The bed-median log ratio becomes the bed change itself. With the design's own colours: L_R = ln(0.61/0.26) = 0.85, L_G = 1.17, L_B = 1.46. All are above 0.69, so **every frame is rejected** once more than half the bed is colonised. |
| `REJECT_LIGHTING`, card mode: abs(ln(g/g_base)) > ln 2 | AE is still on (requirements 2.2). The bed's mean linear brightness rises about 3x (0.18 to 0.58). AE then cuts exposure, so the card's white W falls and the gain g = 1/W rises. If AE compensates for half of that change or more, the gain ratio passes 2 and **every frame is rejected**. |
| `REJECT_FOG`, both modes: median ln(T/T_B) < -0.35 | T_B is the texture of granular peat, which has shadows. A mycelium mat is smoother. A drop of more than 30 % in bed-wide texture by about day 5 is plausible, so this gate fires on clean frames permanently. |

**Why it matters.** Once frames are rejected, there is no OK frame for `stale_hours`, so the status goes to DEGRADED. The detector is then blind for the rest of the cycle, starting just before the fruiting period, when cobweb usually appears. The "fix" also backfires. If AE is locked, as section 3 recommends, at an exposure chosen for dark peat, then white mycelium and caps, which are about 3x brighter, can clip at 250. They then fail `max_clip_frac`, which leads to `REJECT_LOWVALID` or UNKNOWN cells.

**Fix.**
1. Gate on **fast** change, not on cumulative change. Fog, AWB jumps and tint happen within minutes to hours; colonisation takes days.
   - Compare texture and gains with a **rolling reference**: the median of the OK frames from the last 24 h.
   - Keep a cumulative limit only for gross faults, and make it much looser, for example ln 4.
2. In global mode, limit the change of o_c from one frame to the next, not its absolute value.
3. Write an **exposure plan**: lock AWB and AE (the brief requires it) at a setting where the white card reads about 200/255 in its brightest channel. Then white caps cannot clip.
4. Add a test assertion to S4: at least 80 % of frames are OK on every day of the case run.

### C2. The growth threshold depends on where a patch starts on the grid, so moderate cobweb can stay invisible

**What.** White ON evidence needs `G_W >= 0.20` of a **fixed 85 x 85 mm cell** per day:

0.20 x 7,225 mm² = 1,445 mm²/day, which is 5 sub-cells per day.

For a patch growing outward at radial speed v, the area added inside one cell per day is (arc length of the patch edge inside that cell) x v. The longest arc a single cell can hold is:
- **Patch starts at the cell centre:** the full circle at r = 42.5 mm, so 2π x 42.5 = 267 mm.
- **Patch starts at a cell edge or corner:** a half circle at r = 42.5 mm or a quarter circle at r = 85 mm. Both give about 133 mm.

So the slowest spread that can ever meet the threshold is:
- centre start: 1,445 / 267 = **5.4 mm/day**;
- edge or corner start: 1,445 / 133 = **10.8 mm/day**.

A patch growing 1 cm/day from a cell corner **never** reaches G_W >= 0.2 in any cell, however large it gets. In practice the limit is a bit lower, because a sub-cell turns active at about 28 % coverage: ln(1 + f(e^0.7 - 1)) >= 0.25 gives f >= 0.28. The area that counts is therefore larger than the true patch. The grid-position dependence remains.

**Why it matters.** Scenario S5 tests 0.5 and 1 cm/day, and the report will quote a detection rate. Whether a patch is caught would depend on where it starts relative to the grid lines, not on biology. Examiners spot this kind of artefact easily. The requirement is "growth rate per cell". It does not require that growth be measured only inside a fixed cell.

**Fix.**
1. Measure growth on **connected white-active regions** (4-connected labelling, which the design already has for mushrooms). Track each region's area in mm² from frame to frame, matched by overlap, and threshold its growth in mm²/day.
2. Alternatively, evaluate overlapping 3 x 3-cell neighbourhoods. Keep the 48 fixed cells for reporting and display only.
3. Add start positions at the cell centre, edge and corner to S5, and report delay against position.

### C3. The green score fails for green mold on white mycelium and for teal mold on peat; this contradicts the design's own HF data

**What.** `GS = L_G - max(L_R, L_B)` is measured against the **peat baseline taken at casing**.

1. **Green over white mycelium**, the normal surface after about day 7: a mix of mycelium and spores at spore fraction f.
   - f = 0.5 gives (0.375, 0.425, 0.335). Against the peat baseline, L = (0.39, 0.83, 0.98), so **GS = -0.15**.
   - f = 0.8 gives **GS = +0.04**.
   - Only f = 1 gives GS = +0.31.
   - The mycelium's own GS of -0.3 hides the green until a sub-cell is almost fully covered.
   - The absolute card check alone would pass at f = 0.5: G = 0.425 >= 1.05 x 0.375 = 0.394.
2. **Teal or grey-green mold on blue-poor peat:** (0.12, 0.16, 0.14) gives L = (-0.69, -0.11, +0.14), so **GS = -0.25**, and the rule does not fire.
   - The HF profile (`hf-colour-profile.md` sections 2 and 7) found that real Trichoderma there is "dull grey-green to blue-teal".
   - It found cell-mean shifts of only 0.01-0.05 in chromaticity.
   - It found that cell means dilute sparse mold, so a pixel-fraction statistic works better.
3. `design.md` lists its inputs, and `hf-colour-profile.md` is not among them. Its findings were never fed back: teal mold, pixel fraction instead of mean, green distractors, and the gray-world caveat.

**Why it matters.** The green rule is described as the reliable one, and it is the only rule with any real-data check (HF and Mendeley). As written, it misses the most likely real case: green on a colonised bed.

**Fix.**
1. In card mode, make the primary test **absolute card-normalised chromaticity**. Port HF Rule B to sub-cells: per pixel, g - r > 0, hue 80-200°, S >= 0.10. A sub-cell counts as green when at least x % of its pixels pass.
2. Gate this with a change test against a **rolling reference** (the same sub-cell 24-48 h earlier), not the casing baseline.
3. If a GS-type score is kept, use `L_G - L_R` together with `L_G - L_B >= -δ`, so a blue rise does not veto green.
4. Add teal-on-peat and green-on-mycelium cases to the unit tests and to S6.

---

## HIGH

### H1. Mushrooms will raise white alarms during fruiting, which is exactly when cobweb is expected

**What.** Cobweb usually shows during cropping, among the mushrooms. The mushroom exclusion is weak in four ways:
1. **Blob size.** `blob_max_subcells` = 9 is about a 51 mm square. Two touching 40-50 mm caps, or a normal flush clump, exceed it. The blob is then not a mushroom, so it counts as white.
2. **Texture cue.** The cue (dT >= +0.34) is probably inverted for cap interiors. A 17 mm sub-cell fully inside a smooth white cap has **less** texture than granular casing. Only the rim and shadow add edges.
3. **Height.** Caps rise toward the lid LEDs. Irradiance scales with 1/d², so a cap 60 mm higher, at a camera/LED height of about 200 mm, is (200/140)² = **2.0x brighter**. Perspective also magnifies it by 1.4x in area. Growing caps therefore show strong local whitening that keeps rising.
4. **Growth rate.** Pins grow to 4 cm caps in about 3 days. That easily satisfies RE >= 0.15/day and G_W >= 0.2/day.

**Why it matters.** Expect WHITE_ANOMALY alarms on every flush. Then either `stage.pinning_day` gets tuned so loosely that real cobweb is missed, or the alarm is ignored.

**Fix.**
1. Use a **boundary-sharpness** cue instead of interior texture: the per-channel gradient across the blob edge. Caps have a sharp rim and a shadow crescent; cobweb has a diffuse, fading halo.
2. Add round-shape compactness.
3. Allow larger blobs from the pinning day.
4. During fruiting, downgrade white alarms to `WATCH/inspect` unless the region spreads **between** caps onto casing.
5. In the report, limit the validated white-rule claim to the pre-pinning period unless real fruiting data shows otherwise.

### H2. The lighting correction only removes per-channel gains; veil, colour mixing and spatial lighting changes pass through

**What.**
- The card correction divides each channel by its own gain. That removes AWB and AE gains, nothing else.
- A mismatch between the true camera curve and the assumed gamma 2.2 is **not** the problem: a power-law error keeps gains multiplicative (k becomes k^(2.2/γ)). It only rescales every log threshold by the same constant.
- What is **not** cancelled:
  - additive light: lid veil, flare, black-level offset. These shift dark sub-cells (peat) more than bright ones, so E becomes non-uniform;
  - the sensor's colour-correction matrix, which mixes channels;
  - spatial lighting changes, such as one LED strip dimming;
  - the card itself:
    - it sits in a corner, which is the most vignetted spot with a wide lens (cos⁴ 60° = 0.06 natural fall-off);
    - it sits at bed level in 90-95 % RH, where it gets condensation, splashes from watering and possibly mycelium.
- The black patch is used only as a fog **gate**. It is never used to correct.

**Why it matters.** Slow soiling of the card or a slowly worsening veil is not caught by any gate. The drift goes straight into the absolute checks (`white.abs_min`, `green.abs_margin`) and into GS.

**Fix.**
1. Use **two-point normalisation** per channel: `m = (mu - K)/(W - K)`. This removes gain and a uniform offset together.
2. Add a card health check: patch std and texture, plus W/K drift against a rolling reference. A failure gives DEGRADED.
3. Add a second card in the opposite corner to detect lighting gradients.
4. Lock AWB/AE in firmware anyway, and use the card as a check, not the main correction.
5. Add offset and 3 x 3 colour-matrix perturbations to S1, not only diagonal gains.

### H3. The delay targets cannot be met with this window and persistence logic, and the four-frame persistence is not four independent checks

**What.**
- Ground truth counts a cell as positive at 10 % coverage. The detector needs A_W >= 20 %.
- At a cell growth of 0.2/day, going from 10 % to 20 % takes **12 h**.
- Theil-Sen over a 12 h window of a flat-then-rising series returns about zero until roughly half the window is in the rising part. That is about **6 h of lag** (the robustness that rejects bad frames also delays the response to a real change).
- `n_on` = 4 at 1 h adds **3 h**.
- So the median delay is about 21 h for a cell growing at 0.2/day, against a target of **median <= 12 h**.
- Consecutive Theil-Sen windows share 11 of 12 points. The four frames counted for `n_on` are therefore highly correlated. They add delay but little independent false-alarm protection: the chance of four false frames in a row is nowhere near p⁴.

**Why it matters.** The synthetic report would either miss its own target or the thresholds would be bent to meet it. Requirement 1.13 says slow response is acceptable, so the target itself is self-imposed.

**Fix.**
1. Set ground-truth onset equal to the detector's own definition (area >= `cell_area_on`), or report delay from the 20 % point.
2. Report a **delay-versus-growth-rate curve** instead of one target.
3. Cut the delay cheaply: capture every 30 min (more frames per window) or use a 6 h window.
4. For false-alarm protection, require evidence in two **non-overlapping** windows, or set `n_on` from measured false alarms.
5. Add a maximum span for the frames counted, so four frames scattered over days of rejected frames do not count.

### H4. The validation plan cannot support quantitative claims

**What.**
1. Precision and recall over (cell, frame) pairs treat thousands of strongly autocorrelated pairs as independent. The real sample size is the number of **events**, which will be a handful.
   - If 5 of 5 staged patches are detected, the one-sided 95 % Clopper-Pearson lower bound on recall is 0.05^(1/5) = **0.55**.
   - If a 7-day no-mold run gives 0 false alarms, the rule of three bounds the rate only at **<= 3 per week** (95 %), against a target of <= 1.
2. The same no-mold run is used to **tune** `e_on`, `rate_on`, `case_run_factor` and the mushroom parameters, and to **measure** false alarms. That is train/test leakage.
3. A "no-mold run of at least 7 days including ... the first pins" is impossible on the brief's own timeline: case run d0-7, pins d7-10. It needs at least 12 days, ideally the full 17-day cycle with watering and harvest.
4. The staged positives are easy:
   - cotton wool is whiter and more opaque than cobweb;
   - green felt is more saturated than the teal-grey mold in the HF set;
   - changing the props daily means opening the lid daily. That gives step growth (bad for Theil-Sen), fog and global events.
5. The threshold sweep on synthetic data cannot show the operating point is "not cherry-picked". The designer controls how separable synthetic data is.

**Fix.**
1. Add a **claims ladder** to the report:
   - synthetic data verifies the logic;
   - HF and Mendeley give a colour-cue ROC;
   - the real chamber gives a false-alarm upper bound with a confidence interval;
   - staged props give detectability of props only.
2. Freeze thresholds before the test run (pre-registration). Tune on CAM1 or on days 0-8, and test on CAM2 or on days 9-17.
3. Report event-level metrics with exact confidence intervals.
4. Run a full no-mold cycle.
5. Use graded, low-contrast props: thin wisps, grey-green printed dither at 10-60 % coverage. Change them at varied times and log every lid opening as an event.

### H5. About 50 thresholds plus hidden constants, tuned on one run, will overfit

**What.**
- The config tables hold **67 keys**. Of these, **48 are algorithmic**: pixel 6, reference 2, quality 8, baseline 2, rate 2, green 7, white 10, persistence 1, cell 1, stage 3, mushroom 2, watering 1, alarm 3.
- At least 6 more constants are hidden in the text and missing from the config:
  - the duplicate threshold 1e-4;
  - the white-patch dark level 0.05;
  - the baseline validity rule ("half of the baseline frames");
  - the minimum span of half a window;
  - the texture `eps`;
  - the 10 % ground-truth threshold.
- The data available for tuning is one chamber, one cycle and a few props.

**Why it matters.** With this many free parameters and so little data, almost any result can be made to look good. An examiner will ask how many parameters were tuned and on what data.

**Fix.** Sort every parameter into three groups:
1. **fixed by format or physics:** gamma, 16 px, clip level, eps;
2. **fixed by engineering judgement and not tuned:** gates, `n_off`, baseline;
3. **tuned:** at most 5-6 values, for example `e_on`, `rate_on`, growth in mm²/day, the green pixel fraction, `n_on`.

Then report a ±50 % sensitivity analysis for group 3 only, and move the hidden constants into the config.

### H6. The compression used in tests does not match the camera, and JPEG noise is about the size of the thresholds

**What.**
1. The ESP32 `jpeg_quality = 12` is on a 0-63 scale where lower is better, so it is fairly good quality.
   - Sections 5.2 and 5.3 say to re-encode at "JPEG quality about 12". In PIL or OpenCV (scale 1-95, higher is better) that is **severe** compression.
   - Synthetic and HF tests would therefore run on far worse artefacts than the real camera produces.
2. Rounding errors in dark channels are large in log terms. In linear log units, a ±4-level error at p = 70 (blue on peat) is 2.2 x 4/70 = **0.13**. That is the same size as `gs_off` (0.12) and `global_jump` (0.15).
3. Using max over channels in the global-jump test makes this worse.
4. `eps` = 0.01 is 17 % of the blue linear value of peat (0.058), so it compresses dark-channel log ratios. The design's own GS example becomes 0.37 with eps, not 0.41.
5. The claim that 256 pixels cut noise 16-fold assumes independent pixels. In 4:2:0 a 16 px block holds only 64 chroma samples, and its mean colour is set mostly by one quantised DC coefficient.
6. The claim "OV2640 = 4:2:0" is unverified. The OV2640 may output 4:2:2, which gives 16 x 8 blocks. The 16 px grid would still be aligned.

**Fix.**
1. Copy the quantisation tables and subsampling from a real CAM1 JPEG into the generator: PIL `qtables=` and `subsampling=`.
2. Read the sampling factors from the SOF0 header of a real frame.
3. Before fixing any threshold, measure the frame-to-frame sub-cell noise per channel on a static scene, and express thresholds as multiples of that noise.
4. Use the median over channels, or require all channels, in the global-jump test.

### H7. Thresholds are tied to a 17 mm sub-cell from a lens that does not exist yet

**What.**
- Only the standard lens exists (requirements 2.1). With it a sub-cell is about 3.3 mm and a cell about 17 mm.
- Section 1.2 says that then "no parameter needs to change except the area thresholds". That is wrong:
  - 0.2 cell/day becomes 61 mm²/day instead of 1,445: **24x more sensitive**;
  - `blob_max_subcells` = 9 becomes a 10 mm square, so every cap is "not a mushroom".
- With a 120°+ lens, which on ESP32 modules is usually a fisheye:
  - ground size per pixel grows strongly toward the edges;
  - corners are dimmed by vignetting;
  - so sub-cell area, noise and mm/day sensitivity all vary across the frame.

**Fix.**
1. Express every spatial and growth threshold in **mm and mm²/day**.
2. Convert with a per-sub-cell ground-area map made from one calibration photo of a ruler or grid at bed level.
3. Scale noise thresholds per sub-cell with the measured noise (nB already exists).

---

## MEDIUM

### M1. The "no grayscale" reading is open to challenge

**What.**
- No grayscale image is made, but several features combine channels:
  - `REJECT_DARK` uses sum_c mu_c, which is effectively luminance;
  - texture T and veil V are averages over channels;
  - the whole white rule (min_c L_c) is an achromatic brightness-change detector.
- An examiner can call this "grayscale by another name". The brief bans grayscale, probably to force use of colour.

**Fix.**
1. State the interpretation in the report and get the supervisor to agree in writing.
2. Make the white rule genuinely chromatic: add a **neutrality** condition (max_c L - min_c L small, or card-normalised chroma near neutral). This also rejects cream or browning caps and yellowing.
3. Replace the sum in `REJECT_DARK` with "all three channel medians below the level".

### M2. Watering will cause repeated global events and false white excess

**What.**
- Casing takes many hours to dry, not 3 h.
- After the 3 h suppression, the bed is still about 20-30 % darker: ln 0.7 = -0.36, beyond `global_jump` 0.15. It is compared with the **last OK frame from before watering**, which never updates, so GLOBAL_EVENT repeats and can reach DEGRADED after 6.
- The darkening is also uneven: wet casing darkens, but caps and mycelium do not. E then rises on every white object, RE turns positive across the suppression gap, and white sub-cells activate.
- Watering will often not be logged in events.csv.

**Fix.**
1. Auto-detect watering: bed-wide, simultaneous darkening in all channels.
2. Re-anchor the global-jump reference after K consecutive frames that agree with each other.
3. Exclude the suppression gap from the RE windows.
4. Model 12-24 h drying in S3.

### M3. The detector can go blind while status still says OK

**What.**
- Rates need at least 5 OK points in 12 h.
- DEGRADED is raised only after 3 h with no OK frame at all.
- With intermittent fog, for example 4 OK frames in 12 h, nothing can newly activate, yet status stays OK.

**Fix.** Add a `RATE_STARVED` condition that sets DEGRADED, and log OK-frame availability per day.

### M4. The fog model is probably wrong for this camera geometry

**What.**
- The lens is pressed to the lid. Droplets there sit near the entrance pupil, where they are far out of focus. They mostly cause a **global** veil and loss of contrast across the whole image, not a local white patch.
- The risk "partial fog = cobweb" is therefore overstated.
- The risk "chronic veil at 90-95 % RH rejects most frames" is understated.
- Glints from condensation on the bed surface are not modelled.

**Fix.**
1. Use the two-point correction (H2) so mild veil stays usable.
2. Reject only above a higher veil level.
3. Measure the share of frames lost to fog in the no-mold run.
4. Do the lid fog test before finalising the gates.

### M5. The baseline is taken in the worst conditions

**What.**
- It is built from the first 6 good frames after casing: wet casing, a lid just opened (fog), and drying under way.
- The drying trend inflates nB. The MAD of 6 points has an error of about 50 %, because MAD's statistical efficiency is about 37 %.
- A foggy `V_base` hides later fog.

**Fix.**
1. Start the baseline 6-12 h after casing.
2. Require an absolute veil limit for baseline frames.
3. Detrend before taking the MAD.
4. Set a minimum floor on nB.

### M6. Labels and advice say more than colour can support

**What.**
- "Trichoderma confirmed (white-then-green)" is too strong. Penicillium, Aspergillus and algae are also green.
- `reduce_airflow_and_inspect` for any WHITE_ANOMALY could be harmful: the anomaly may be Trichoderma, and lower airflow at high RH raises the risk of blotch.

**Fix.**
1. Use the label "green after white, consistent with Trichoderma".
2. Use the action `inspect` first, and "reduce airflow **if cobweb is confirmed**".

### M7. The metric definitions do not match the detector

**What.**
1. Ground truth is positive at 10 % coverage, but `cell_area_on` is 20 % for white and 8 % for green. A static patch covering 10-20 % of a cell is scored as a permanent miss.
2. The Mendeley false-positive metric ("any green-active sub-cell" per image) is a test over 1,200 sub-cells per image. It will be dominated by single-sub-cell noise and distractors.

**Fix.**
1. Align the ground-truth threshold with the operating rule.
2. Use the cell-level rule (at least 2 sub-cells in a cell) for image-level false positives, and also report the per-cell false-positive rate.

### M8. Effort is underestimated

**What.**
- The module sizes add up to 650 lines, not the stated "500-600".
- The synthetic generator, the ground-truth labelling tool, the metrics code and the confidence intervals are not budgeted. They are likely as large as the detector itself.

**Fix.** Budget and schedule them, or cut scenarios S2, S7 and S10 to smoke tests.

---

## LOW

- **L1.** Config validation requires "`on` > `off` for every pair". That contradicts the defaults `n_on` = 4 < `n_off` = 6. Exempt the counts explicitly.
- **L2.** The worked GS examples ignore `eps` (0.37 against the stated 0.41) and use camera-linear values while calling them card units. State the units, or recompute in card units.
- **L3.** Timestamps use the laptop's local clock. Lebanon has daylight saving time, so the autumn change makes an hour of frames `REJECT_ORDER` and puts 1 h errors into the slopes. Use UTC or epoch time internally.
- **L4.** The E median is taken over all valid sub-cells, active ones included, while o_c excludes active ones. Make them consistent, and exclude active and mushroom sub-cells in both.
- **L5.** events.csv may be read while the farmer is still writing it. Read it with retry and skip a partial last line.
- **L6.** The green rule needs no growth to switch on. That is reasonable, but it departs from requirement 1.5 ("primary method = growth rate"), so say so in the report.
- **L7.** The design does not test 4:2:0 alignment; it assumes it. One header read settles it (see H6).

---

## Verdict

**Not ready to implement as written.** The skeleton is good: per-sub-cell baselines, log-ratio features, gates that freeze counters, hysteresis, logs and status.json. The detection logic, however, has three structural defects:
- **C1:** gates tied to the casing baseline blind the detector once the bed colonises;
- **C2:** cell-locked growth makes detection of moderate spread depend on where the patch starts on the grid;
- **C3:** the green score fails on a colonised bed and for teal mold.

These would show up in the first real case-run time-lapse, and an examiner who works one example through will find them. The validation plan also cannot support numerical claims (H4). The report should present results as a ladder: verified logic, then colour-cue evidence, then a bounded false-alarm rate. It should not present them as precision/recall percentages.

## The 5 changes to make first

1. **Rolling references and an exposure plan (C1).** Compare gates and the green test with the last 24-48 h of OK frames, not with casing. Lock AWB/AE at an exposure where the card reads about 200/255. Assert at least 80 % OK frames through the case run.
2. **Region-based growth in mm²/day (C2, H7).** Label connected white-active regions, track their area, and threshold growth in physical units using a ground-area map. Fixed cells are for reporting only.
3. **Rebuild the green rule from the HF evidence (C3).** Use a card-normalised pixel-fraction rule: g - r > 0, hue 80-200°, S >= 0.10, at least x % of pixels per sub-cell. Gate it by change against the rolling reference, and add teal and green-on-mycelium tests.
4. **Two-point card normalisation and card health (H2, M4).** Use `(mu - K)/(W - K)` per channel, a soiling and drift check, and ideally a second card. Lock AWB/AE in firmware.
5. **Rewrite the validation (H4, H5, H6).** Run a full 17-day no-mold cycle. Tune at most 6 parameters on a held-out split. Report event-level metrics with exact confidence intervals. Use real CAM quantisation tables in the generator. Use graded low-contrast props, and log every lid opening.
