# Mold detection: chapter draft for the FYP report

Draft of 18 Dec 2026. Plain language. Every number is copied from a project file, and the file is named in square brackets right after it. Files live under `07-mold-detection/` in these folders: `00-requirements`, `02-design`, `04-tests-and-results`, `05-reports`, `06-integration`.

**Status of the mold detector (review fixes C3, H4):** designed and verified on synthetic data; not validated; fails to discriminate on public real photos. On held-out HF scenes the single-photo check flags no-mold photos at least as often as mold photos (SUSPECT 4/40 no-mold vs 2/57 green and 6/74 pooled mold; scene-level any-hit 3/11 vs 3/8; AUC about 0.6 with an interval containing 0.5) [photo-check-report.md; 14-review-fixes/analysis/scene-analysis.md]. The time-series detector has never seen a real time-lapse. The synthetic camera-week rates in section 7.2 are properties of a self-generated world and must not be quoted as real false-alarm or detection rates. The HF held-out scenes were seen during rule design, and the photo-check pre-registration was not git-timestamped before scoring (photo-check-report.md, Declarations).

Two rules for reading this chapter:

- Everything measured here comes from **synthetic (computer-made) images** or from **photos labelled by an AI**. No real mushroom-chamber time-lapse exists. So nothing below is a real-world accuracy figure.
- Where something is only a design intention (planned but not built or not tested), the text says so.

---

## 1. Problem and requirements

The project needs a program that looks at camera photos of the mushroom bed and warns the farmer when mold appears. Mold detection is a required part of the graded project [requirements.md, item 1.1].

What the requirements say:

| Requirement | Source |
|---|---|
| Divide the image into grid cells, split each cell into sub-cells, and compare RGB colour | [requirements.md, 1.2] |
| Grayscale is banned, RGB only, and no trained CNN | [requirements.md, 1.3] |
| Runs on the laptop, not on the ESP32 boards | [requirements.md, 1.4] |
| The main method is growth rate per grid cell over time, because white cobweb and white mycelium cannot be told apart by colour alone | [requirements.md, 1.5] |
| The reference must be re-taken at casing, because the surface changes from brown compost to pale peat | [requirements.md, 1.6] |
| Logging is required (what to log is not specified) | [requirements.md, 1.7] |
| No real-time response needed, slow reactions are fine | [requirements.md, 1.13] |
| Must work offline | [requirements.md, 1.12] |
| How an alert reaches the farmer is not defined anywhere | [requirements.md, 1.15] |

The camera facts that matter: an AI-Thinker ESP32-CAM with an OV2640 sensor, JPEG at 640 x 480, `jpeg_quality = 12` [requirements.md, 2.1]. The brief wants auto white balance and auto exposure switched off, but the current camera firmware does not do this [requirements.md, 2.2]. A wide-angle (120 degree or more) lens is required by the brief but not yet sourced [requirements.md, 2.1]. The docs contain no sample mold images [requirements.md, section 3].

---

## 2. Approach

### 2.1 Grid cells and sub-cells

The detector cuts each 640 x 480 photo into 16 x 16 pixel **sub-cells**. Groups of 5 x 5 sub-cells form a **cell**. That gives 1,200 sub-cells and 48 cells (8 x 6) [design.md, section 0; design-review.md, "What is right"].

For every sub-cell the program measures the mean R, G and B colour. It never builds a grayscale image [design.md, section 0].

### 2.2 Growth over time

A single photo cannot tell white cobweb from white mycelium, so the brief asks for growth over time [requirements.md, 1.5]. The program keeps the colour history of each sub-cell and asks whether a patch is spreading faster than the rest of the bed.

### 2.3 Why not a CNN

- The brief rules out a trained CNN [requirements.md, 1.3].
- There are no real chamber mold images to train on [requirements.md, section 3].
- The only labelled photos are the Hugging Face set, and its labels are AI-made (section 5).

So all thresholds sit in one config file and are chosen by hand or by a small tuning run (section 6).

---

## 3. Design v1 and why it failed review

Design v1 (`design.md`) had two rules: GREEN (green rises relative to red and blue) and WHITE ANOMALY (a patch whitens faster than the bed). Everything was measured against a baseline frozen at casing [design.md, section 0; design-review.md, C1 to C3].

The v1 code (`molddet`) was built and tested on synthetic data first:

| v1 result | Number | Source |
|---|---|---|
| No-mold scenarios that raised false alarms with the design defaults | 4 of 5 | [synthetic-evaluation.md, Summary] |
| Config values changed to stop that | 1 (`white.cell_growth_on` 0.20 to 1.2) | [synthetic-evaluation.md, Summary] |
| Pooled precision and recall after that change | 0.98 and 0.73 | [synthetic-evaluation.md, Summary] |
| Cobweb recall after that change | 0.42 | [synthetic-evaluation.md, Mold scenarios] |
| Design target for recall | 0.9 (not met) | [synthetic-evaluation.md, Mold scenarios] |

The change was picked by sweeping the same 9 scenarios it was scored on, so those numbers are optimistic [synthetic-evaluation.md, Summary]. On the 17-day no-mold run later, v1 gave 9 false-alarm episodes in 2.43 camera-weeks (3.7 per week, upper 95 % bound 6.5) and found 16 of 36 mold events (teal 0/9, cobweb 0/9) [synthetic-v2-README.md, "Baseline already produced"].

On real photos, the v1 green score fired on 67 of 291 images (23 %), and its cell-level AUC against a proxy label was 0.64 [hf-smoke-test.md, section (a)]. That check had no true labels.

### 3.1 The critic's review

An independent adversarial review of v1 found 3 Critical, 7 High, 8 Medium and 7 Low problems [design-v2.md, header]. Its verdict: "Not ready to implement as written" [design-review.md, Verdict]. The three Critical findings:

| ID | Problem in plain words | Source |
|---|---|---|
| C1 | Frame checks compared against the casing baseline. As the bed turns from brown peat to white mycelium, every frame would be rejected, and the detector would go blind just before the fruiting period, when cobweb usually appears | [design-review.md, C1] |
| C2 | Growth was measured inside fixed 85 mm cells. A slow patch starting at a cell corner could never reach the threshold, so detection would depend on where the patch started on the grid, not on biology. The slowest spread that could ever qualify was worked out as 5.4 mm/day (starting at a cell centre) or 10.8 mm/day (edge or corner) | [design-review.md, C2] |
| C3 | The green score was relative to the peat baseline. It missed green mold on white mycelium (GS = -0.15 at 50 % spores) and teal mold on peat (GS = -0.25), and the real photos show teal mold | [design-review.md, C3] |

Other findings worth naming:

- **H1.** Growing mushrooms would trigger white alarms during fruiting, which is when cobweb is expected [design-review.md, H1].
- **H4.** The validation plan could not support numerical claims. If 5 of 5 staged patches were found, the 95 % lower bound on recall would only be 0.55 [design-review.md, H4].
- **H5.** The v1 config had 67 keys, 48 of them algorithmic, tuned on one run [design-review.md, H5].
- **H6.** v1's test images used "JPEG quality about 12" on the PIL scale. On the camera's own scale, 12 is fairly good quality, so the tests were much harsher than reality [design-review.md, H6].

---

## 4. Design v2, v2.1 and v2.2

### 4.1 Design v2

v2 was written to answer the review [design-v2.md, section 0 and section 10]. In one paragraph: each frame is converted to "card units" using a white and a black patch on a reference card. A health check decides whether the card can be trusted. Frame checks compare with a rolling 24 h reference, so they catch fast faults (fog, white-balance jumps, watering) but not slow biology. Green is an absolute per-pixel colour rule. White is a neutral brightening above both the sub-cell's own recent history and the bed median. Both rules feed connected regions whose area is measured in mm². Growth in mm² per day is judged in two separate 12 h windows [design-v2.md, section 0].

| Review finding | v2 answer | Source |
|---|---|---|
| C1 | Rolling references (6 h, 24 h, 24 to 48 h) for the gates, plus a recommended exposure plan | [design-v2.md, 2.3 and 2.4] |
| C2 | Growth measured on connected regions in mm²/day, so grid position no longer matters. Cells are kept only for reporting | [design-v2.md, 1.1 and 5.3] |
| C3 | Green rule taken from the Hugging Face colour profile: green above red, hue 80 to 200 degrees, saturation at least `s_min`, counted as a pixel fraction per sub-cell | [design-v2.md, 4.1] |
| H1 | Mushroom caps recognised by compact shape and sharp rim; only a growing diffuse remainder counts as a white anomaly | [design-v2.md, 5.4] |
| H5 | 5 tuned values plus about 40 fixed ones | [design-v2.md, 6.3] |

The five tuned values, with their design defaults [design-v2.md, 6.1]:

| Key | Default |
|---|---|
| `green.s_min` | 0.10 |
| `green.f_G` | 0.15 |
| `white.k_w` | 4 |
| `region.A_min` | 600 mm² |
| `white.g_on` | 400 mm²/day |

Design v2 also sets out a **claims ladder**: synthetic tests check logic only; public photos check the colour cue; a real 17-day no-mold chamber run bounds the false-alarm rate; staged props check prop detectability; natural contamination would be a case study [design-v2.md, 8.1].

Design intentions in v2 that are **not built or not tested**:

- A second reference card [design-v2.md, 2.2].
- A ground-area calibration photo. Without it the code assumes a uniform scale from a 680 mm bed width, which is a guess for a lens that does not exist yet [design-v2.md, 1.2; code-review-v2.md, "Config: are the tier tags honest?"].
- Locking auto white balance and exposure in the camera firmware. This is Ameer's decision [design-v2.md, 2.4].
- Reading the real JPEG quantisation tables from a real CAM1 photo (step 0 of the implementation order) [design-v2.md, section 11].

### 4.2 Code review of v2

An independent code review found 2 Critical and 5 High problems in the first `molddet2` code, for example a latched alarm being hidden by a DEGRADED status, and a logged watering that could blind the detector for 24 h [code-review-v2.md, C1, C2, H1 to H5]. Its verdict: the code could not be quoted as "design v2 results" until C1, C2 and H1 to H4 were fixed and the synthetic data carried a card and a casing event [code-review-v2.md, Verdict]. Those were fixed before the tuning run reported in section 7 [tuning-log.md, header].

### 4.3 v2.1

v2.1 followed from a diagnosis of why cobweb was missed and why about a third of frames were suppressed [diagnosis-cobweb-suppression.md, section 1]. Changes [design-v2.md, 10.1; fixes-v2.1.md]:

| Item | Change |
|---|---|
| 1 | New status `PAUSED_WATERING`. An expected watering pause is no longer reported as DEGRADED |
| 2 | Watering recovery is one-sided: a brighter bed counts as recovered |
| 3 | Fog gate runs before the card health check; fallback frames never enter the references |
| 4 | Gate reference built from every healthy-card reading |
| 5 | The green rule keeps running during a watering pause |
| 6 | White is always WATCH ("white anomaly: inspect"), never an alarm |
| 8 | A fast-growing round "cap" is no longer treated as a mushroom |
| 7 | Not done, as instructed |

No tuned value changed. The new keys are judgement or guess values, unmeasured on real data [design-v2.md, 10.1]. Test suite at that point: 285 passed, coverage 97 % [fixes-v2.1.md, Suite result].

The decision to make white WATCH-only comes from this conclusion: with this camera, colour and shape cannot separate cobweb from mycelium breakthrough, pins and caps, or the white stage of Trichoderma, so the report should state a known limit and not tune for more cobweb alarms [diagnosis-cobweb-suppression.md, section 1].

### 4.4 v2.2

v2.2 fixed three problems found on the v3 data [design-v2.md, 10.2; fixes-v2.2.md]:

| Item | Problem | Fix |
|---|---|---|
| C0 | A coding error crashed the run on 6 of 69 scenarios | Fixed. Any exception in one frame is now logged, the frame is marked `REJECT_ERROR`, and the run continues |
| C2 | Daily watering made the detector report DEGRADED (`RATE_STARVED`) | Watering pauses are skipped on the time axis used for the starvation test and growth windows |
| C6b | Soft-edged cobweb was labelled PROBABLE_MUSHROOM | Extra tests: rim at most 3 mm, and cap-like in each of the last 4 frames |

No tuned value changed. The new keys `mushroom.soft_rim_mm` and `mushroom.persist_frames` are guesses, unmeasured on real caps [design-v2.md, 10.2]. Test suite: 304 passed, coverage 97 % [fixes-v2.2.md, Suite result].

---

## 5. Data

### 5.1 Real photos: the Hugging Face (HF) set

- 291 phone photos of oyster-mushroom substrate bags with Trichoderma, from a dim grow house. They are single photos, not time-lapses. There is no healthy class in the raw set and no camera card [hf-colour-profile.md, header and section 2].
- The 291 photos form only **28 distinct scenes** (near-duplicate groups) [labels-clean-summary.md, Counts].
- These are not Agaricus beds, not casing, and not the project's camera [hf-smoke-test.md, "What this does and does not show"].
- **The labels are AI-made.** A first AI pass, an AI re-check of 148 "no or unsure" images, and spot checks of only 60 images (20 per class). No human has reviewed any image [labels-clean-summary.md, Caveat].
- Final labels: 160 mold, 80 no_mold, 51 excluded [labels-clean-summary.md, Counts].
- Spot-check agreement was 90 % (yes), 85 % (no) and 45 % (unsure) [labels-clean-summary.md, Caveat].
- Of the 148 re-checked images, 19 changed to mold (3 "no" and 16 "unsure") [labels-clean-summary.md, "Change from original AI labels"].
- 7 images are in conflict and were excluded from scoring [labels-clean-summary.md, Conflicts].

The Mendeley data set has not been added in usable form: a partial download (about 207 MB) exists but fails the integrity test, so it is unusable until Marven provides a valid zip [DOWNLOADS.md, Mendeley row]. It is reserved as an untouched test set [14-review-fixes/untouched-test-protocol.md].

### 5.2 Synthetic sets

All synthetic sets are produced by `03-code/synth`. They check the logic of the code. They do not measure real mold [synthetic-v2-README.md, header].

| Set | What it contains | What it is for | Source |
|---|---|---|---|
| **v1** | 9 scenarios (5 no-mold, 4 mold), no reference card | Building and first test of `molddet` | [synthetic-evaluation.md] |
| **v2** | A 17-day no-mold run (408 hourly frames) plus 36 mold runs per camera (green on peat, green on mycelium, teal on peat, cobweb; 3 speeds; 3 start positions). Two cameras, CAM1 and CAM2. JPEG emulation of the ESP32 camera | Testing the harness; scoring v1 as a baseline. No reference card, no casing event | [synthetic-v2-README.md] |
| **v2b** | Adds the reference card, casing and pinning events, and mushroom pins growing during mold runs. 16 scenario folders per camera, 6,432 frames over both cameras (3,216 per camera), seeds 101 (CAM1) and 202 (CAM2). Includes card faults: dirty, shadowed, removed | The tune and test sets for the frozen config | [synthetic-v2b-README.md] |
| **v3** | A fresh stream, CAM3 to CAM5, 69 scenarios, never seen when the parameters were fixed. Includes three independent no-mold beds, cobweb during the cropping phase (soft and sharp edges), white negative controls, daily-watering variants | The pre-registered test of v2.1, later re-scored for v2.2 | [synthetic-v3-README.md] |

The v3 set has 25,272 frames (sum of `n_frames` over the 69 scenarios in `manifest.csv`; the README's earlier "about 24,000" was wrong and has been corrected) [synthetic-v3-README.md; synthetic-v3-evaluation.md, header].

Known weaknesses of the synthetic data:

- The JPEG quality mapping (camera setting 12 treated as libjpeg quality 80, with 4:2:2 chroma) is an **assumption**. No real CAM JPEG header has been read [synthetic-v2-README.md, "Frames: ESP32-CAM JPEG emulation"].
- Mold is drawn as a clean disc. Real mold and cobweb are ragged, fibrous and partly transparent [synthetic-v2-README.md, "Honest limits"].
- Cobweb on a fully colonised white bed, the hard case, is not exercised in v2 [synthetic-v2-README.md, "Honest limits"].
- Disturbances (watering, fog, white-balance wander) are modelled by the same project that wrote the detector, so both share assumptions [synthetic-v2-evaluation.md, section 10].

---

## 6. Evaluation protocol

### 6.1 Tune on CAM1, freeze, test once

> Deviation from the design rule (review M11, noted 2026-12-18): design-v2 said synthetic data must not be used to tune the five values; the tuning below was done on synthetic data at the requester's explicit instruction [tuning-log-abandoned.md; tuning-log.md]. The chosen `s_min` 0.08 beat its neighbours by one event, and four settings tied. Treat the tuned values as one defensible choice among several, not as an optimum; reverting to the design defaults is the alternative.

The design's plan, followed for v2b [design-v2.md, 8.4; tuning-log.md]:

1. Only the five tuned keys may change, and only on CAM1 data. CAM2 was not opened during tuning [tuning-log.md, header].
2. The config was frozen as `configs/tuned-cam1.yaml`. Its SHA-256 is `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`, recorded before CAM2 was run [tuning-log.md, FREEZE].
3. CAM2 was run once with `--frozen-hash`, which refuses to run if the file differs [synthetic-v2-evaluation.md, header].
4. Results are reported separately for CAM1 and CAM2, never pooled [synthetic-v2-README.md, Metrics].
5. Confidence intervals are exact: Clopper-Pearson for detection counts, Poisson for false-alarm rates [synthetic-v2-README.md, Metrics].

The result of tuning was one changed value, `s_min` 0.10 to 0.08 [synthetic-v2-evaluation.md, header]. That `s_min` value was the only one in the sweep with zero false alarms in all four no-mold runs and any cobweb detection (four settings at `s_min` 0.08 tied; the one changing a single key was taken, an arbitrary choice) [tuning-log.md, "What the sweeps show"]. It beat its neighbours (0.07 and 0.10) by one event, so it is not robust [tuning-log.md, "What the sweeps show"].

An earlier tuning attempt on buggy code was abandoned and is not quoted [tuning-log-abandoned.md]. That log also records that the design said synthetic data must not be used to tune the five values, and that the tuning was done at the requester's explicit instruction [tuning-log-abandoned.md, Observations].

### 6.2 Pre-registered criteria for v3

For the fresh v3 stream, the pass criteria were written down before the first detector run [synthetic-v3-README.md, "Pre-registration record" and "Pre-registered metrics"]:

- No-mold: alarm episodes expected to be 0, with an exact Poisson bound.
- Healthy runs: DEGRADED at most 5 % of frames; paused frames within a physical budget; no re-anchors caused by fog.
- Green: recall not worse than v2b (8/8 per camera); median delay below the v2b 19 h; no green on wet casing.
- Cobweb: WATCH recall reported by speed; no PROBABLE_MUSHROOM on soft cobweb; cobweb never raises an alarm.

The v3 data was scored once with v2.1 and the frozen config [synthetic-v3-evaluation.md, header].

### 6.3 The regression-check caveat

The v2.2 re-score on v3 is **not independent evidence**. The three v2.2 fixes were written after reading the v2.1 failures on that same data, so a pass shows that the three bugs are fixed on the data that exposed them. It does not show that v2.2 generalises [synthetic-v3-evaluation-v2.2.md, header].

Two more points of the same kind:

- The cobweb diagnosis read CAM2 logs in detail, so CAM2 can no longer be an untouched test stream for fixes proposed from it [diagnosis-cobweb-suppression.md, header].
- The cobweb WATCH metric "attributed to cobweb cells" was defined after seeing the first results, so it is post hoc. The pre-run system-WATCH version agrees [synthetic-v3-evaluation.md, section 3].

A really independent claim would need a fresh stream, scored once, pre-registered before looking [synthetic-v3-evaluation-v2.2.md, section 4].

---

## 7. Results

Real-image results come first (7.1); synthetic results (7.2) only verify the logic of the code. Exact 95 % confidence intervals are in square brackets.

### 7.1 Real photos (reported first): HF check and photo check, with no demonstrated discrimination

The v2 green rule was run on the HF photos with default settings. Nothing was tuned on them. Single photos only: no reference card, no casing reference and no time series, so the newness test and the state machine are not exercised [hf-check-v2.md, "What was run"]. An image counts as "fired" when a connected set of active sub-cells reaches area 600 mm². The ground scale used for that area is a guess (a(s) = 289 mm²) [hf-check-v2.md, "What was run"].

One photo per scene (independent), with AI labels:

| Final label | n | Fired | Rate | Exact 95 % CI | Source |
|---|---|---|---|---|---|
| green (mold) | 11 | 10 | 0.91 | 0.59 to 1.00 | [hf-check-v2.md] |
| none (no mold) | 16 | 9 | 0.56 | 0.30 to 0.80 | [hf-check-v2.md] |

All labelled photos including duplicates (not independent, intervals too narrow): green 127 of 143 (0.89), no-mold 51 of 80 (0.64) [hf-check-v2.md].

What this means:

- **Sensitivity looks fine.** 10 of 11 green photos fired.
- **Specificity is weak.** 9 of 16 no-mold photos also fired, so a single-photo green test cannot separate mold from no mold here [hf-check-v2.md, "Reading the result"]. Photos that fired include healthy mushrooms and clean white mycelium [hf-check-v2.md].
- The detector does not alarm on colour alone. It also needs the casing-newness test (a sub-cell already green at casing never counts), which single photos cannot supply [hf-check-v2.md, "Reading the result"].
- Sensitivity to the settings: at `s_min` 0.15 only 5 of 11 green fired, and at `s_min` 0.08 12 of 16 no-mold fired [hf-check-v2.md, Sensitivity].
- Few independent photos, so the intervals are wide. No claim beyond these rates is supported [hf-check-v2.md].

Earlier colour work on the same set found that raw colour thresholds are fragile to white balance: a plus or minus 10 % red/blue shift changed flagged counts by 2 to 4 times, while gray-world normalisation first brought the change under 2 % [hf-colour-profile.md, section 5]. The colour profile also found the real mold is dull grey-green to blue-teal, often a few percent of a cell [hf-colour-profile.md, section 2].

**Photo-check mode (frozen config, held-out, scored once)** [photo-check-report.md]. On the held-out HF scenes the SUSPECT rate was 4/40 (10.0 %) on no-mold photos, 2/57 (3.5 %) on green-mold photos and 6/74 (8.1 %) pooled over mold photos. At scene level 1/6 green-mold scenes and 3/8 mold scenes had any SUSPECT, against 3/11 no-mold scenes (Fisher p = 1.0). AUC of the flagged-area score, mold vs no-mold, was 0.60 (scene-cluster bootstrap 95 % interval 0.48 to 0.69), so discrimination is not demonstrated. M18K (healthy, a different camera and species): 0/75 SUSPECT, but flagged area was exactly zero in every photo and the 75 photos are 5 time-lapse blocks of one farm (block-level upper bound 52 %). These are rates against AI labels, on scenes seen during rule design, in a mixed-domain design. They are a negative result.


### 7.2 Verification on synthetic data (not validation)

All numbers in 7.2 are from the project's own generator, scored with the project's own detector. They show the logic runs and the state machine behaves. They are not real detection, false-alarm or delay rates.

#### 7.2.1 False alarms

| Test | Result | Source |
|---|---|---|
| v2b, healthy 17-day run, CAM1 (tune) | 0 episodes in 2.43 camera-weeks; rate 0 per week [0, 1.52]; one-sided upper bound 1.23 | [synthetic-v2-evaluation.md, section 1] |
| v2b, same run, CAM2 (test, run once) | Identical: 0, [0, 1.52], upper 1.23 | [synthetic-v2-evaluation.md, section 1] |
| v3, three independent no-mold beds (CAM3, CAM4, CAM5) | 0 episodes in 7.29 camera-weeks; [0, 0.51] per week; upper bound 0.41 per week | [synthetic-v3-evaluation.md, C1] |
| v3, all 17 no-mold, card-fault and white-control runs (not independent) | 0 in 41.29 camera-weeks; [0, 0.09]; upper bound 0.07 per week | [synthetic-v3-evaluation.md, C1b] |
| v3, same, v2.2 | Identical numbers | [synthetic-v3-evaluation-v2.2.md, section 1] |
| v3, no casing event logged | 0 alarms on all 13 no-mold runs; upper bound 0.41 per week | [synthetic-v3-evaluation-v2.2.md, section 2] |

For comparison, v1 gave 3.7 false alarms per week on the same kind of run (upper bound 6.5) [synthetic-v2-README.md, "Baseline already produced"].

These bounds apply to the synthetic chamber model. The three beds share one noise model, so independence is in seeds only [synthetic-v3-README.md, "Honest limits"]. Even a perfect real run would only support "at most about 1 false alarm per week per camera" [design-v2.md, 8.4].

#### 7.2.2 Green and teal detection and delay

| Test | Detected | Delay from true area 600 mm² | Source |
|---|---|---|---|
| v2b CAM1 (tune) | 8/8 [0.63, 1.00] | median 19 h (min -1, max 25) | [synthetic-v2-evaluation.md, sections 1 and 4] |
| v2b CAM2 (test) | 8/8 [0.63, 1.00] | median 19 h (min -6, max 34) | [synthetic-v2-evaluation.md, sections 1 and 4] |
| v3, v2.1 | 18/18 [0.81, 1.00] | median 4 h (min -5, max 21) | [synthetic-v3-evaluation.md, C5a and C5b] |
| v3, v2.2 | 18/18 [0.81, 1.00] | median 4 h, max 21 h, identical | [synthetic-v3-evaluation-v2.2.md, section 2] |

v3 by substrate: bare peat 6/6 (median 8 h), mycelium 6/6 (14 h), teal 6/6 (about 0 h; 3 of 6 alarmed before the true area reached 600 mm²) [synthetic-v3-evaluation.md, section 2]. By start position: centre 6/6, edge 6/6, corner 6/6 [synthetic-v3-evaluation.md, section 2]. No green alarm on wet casing in the 2 runs that tested it [synthetic-v3-evaluation.md, C5c].

A negative delay means the alarm came before the true area reached 600 mm², not that time ran backwards [v2-bugs.md, section 4].

Two cautions:

- The v2b delay is set by the confirmation windows and watering pauses, not by growth speed [synthetic-v2-evaluation.md, section 4].
- The shorter v3 delay comes from several v2.1 changes at once, and which change gave which gain was not measured [synthetic-v3-evaluation.md, section 5].

#### 7.2.3 Cobweb

**v2b (alarm-based, before the WATCH-only policy).** Cobweb events detected: CAM1 1/4 [0.01, 0.81]; CAM2 0/4 [0.00, 0.60] [synthetic-v2-evaluation.md, section 1]. The single CAM1 detection had a delay of 95 h and disappeared when the casing event was not logged [synthetic-v2-evaluation.md, sections 3 and 9].

**v3 (WATCH "white anomaly", never an alarm).** On 32 cobweb runs, no alarm was ever raised (0 of 32) [synthetic-v3-evaluation-v2.2.md, C6c]. WATCH recall:

| Group (primary soft-edge runs) | WATCH recall | Median time-to-WATCH from true area 600 mm² (v2.1 and v2.2) | Source |
|---|---|---|---|
| All 25 soft runs | 22/25 [0.69, 0.97] | 8 h (v2.1); 5 h, min -18, max 47 (v2.2) | [synthetic-v3-evaluation.md, section 2; synthetic-v3-evaluation-v2.2.md, section 2] |
| 5 mm/day | 4/6 [0.22, 0.96] | 10 h (v2.1 and v2.2) | [synthetic-v3-tables.md and synthetic-v3-tables-v2.2.md, section 5, speed table] |
| 10 mm/day | 6/7 [0.42, 1.00] | 10 h (v2.1 and v2.2) | same |
| 20 mm/day | 6/6 [0.54, 1.00] | 4 h (v2.1 and v2.2) | same |
| 40 mm/day | 6/6 [0.54, 1.00] | 2 h (v2.1 and v2.2) | same |
| All 32 runs (reported only) | 27/32 (0.84) [0.67, 0.95] | not given | [synthetic-v3-evaluation-v2.2.md, C6a] |

The per-speed rows are the primary soft runs only (they sum to 22/25), with medians of system WATCH from true area 600 mm². The source's "attributed WATCH" table groups by speed over all non-wB runs, sharp edges included (5/8, 6/7, 8/8, 6/6, sum 25/29), so its rows must not be read as soft-run recall [synthetic-v3-tables.md, section 5]. The v2.2 report says overall recall is unchanged at 22/25 [synthetic-v3-evaluation-v2.2.md, section 2].

Caveats:

- 5 of the 32 cobweb runs never produced a WATCH [synthetic-v3-evaluation.md, section 2].
- In mycelium-backdrop runs, 2 to 6 WATCH frames come before the cobweb exists, so those times are partly not cobweb-caused [v2-bugs-v3.md, section 6].
- Six v2.1 runs crashed before the end, so some misses are partial runs [synthetic-v3-evaluation.md, section 2]. v2.2 fixed the crash (0 of 69) [synthetic-v3-evaluation-v2.2.md, C0].
- The halo shape (5 to 15 mm rim) is a design choice. Real cobweb appearance is unknown [synthetic-v3-README.md, "Honest limits"].

#### 7.2.4 Card faults

| Run | Result | Source |
|---|---|---|
| v2b dirty card (CAM1, CAM2) | 0 alarms; DEGRADED 271 and 281 of 408 frames | [synthetic-v2-evaluation.md, section 6] |
| v2b shadow, card removed | 0 alarms on both cameras | [synthetic-v2-evaluation.md, section 6] |
| v3 dirty card (v2.1) | 0 alarms; DEGRADED 52.9 % of frames | [synthetic-v3-evaluation.md, section 2] |
| v3 shadow (v2.1 to v2.2) | DEGRADED 5.9 % to 5.6 % | [synthetic-v3-evaluation-v2.2.md, section 3] |
| v3 card removed (v2.1 to v2.2) | DEGRADED 12.3 % to 5.9 % | [synthetic-v3-evaluation-v2.2.md, section 3] |

The intended behaviour is to stop judging and say so, not to raise a false alarm. The cost is that no new alarm can form while the card is bad [synthetic-v2-evaluation.md, section 6].

#### 7.2.5 Mushrooms

| Test | Result | Source |
|---|---|---|
| v2b, wrongly alarmed caps | 0 of 168 per camera | [synthetic-v2-evaluation.md, section 1] |
| v3, wrongly alarmed caps | 0 of 793 (v2.1 and v2.2) | [synthetic-v3-evaluation-v2.2.md, C8] |
| v3, caps in WATCH cells with no mold (v2.1) | 46 | [synthetic-v3-evaluation.md, section 2] |
| v3 `white_fruiting` control, WATCH episodes | 6 (v2.1) to 5 (v2.2); 67 to 74 WATCH frames | [synthetic-v3-evaluation-v2.2.md, section 3] |

Since white never alarms under the WATCH-only policy, the "0 wrongly alarmed" check no longer tests the white path [synthetic-v3-evaluation.md, section 2]. Mushrooms in the generator are matte discs with a drop shadow, with no stipes or flushes [synthetic-v2b-README.md, "Honest limits"].

A round cobweb patch was labelled PROBABLE_MUSHROOM for 3 h in one v2b run [synthetic-v2-evaluation.md, section 7]. On soft cobweb in v3 it happened in 13 of 28 soft runs (69 cell-frames) under v2.1 and in 0 under v2.2, by the C6b definition. 32 other PROBABLE_MUSHROOM cell-frames remain in 4 cobweb runs and were not examined [synthetic-v3-evaluation-v2.2.md, sections 1 and 3].

#### 7.2.6 Paused and degraded share

The detector pauses analysis during and after watering, because a wet bed darkens. This costs a large share of frames.

| Measure | Value | Source |
|---|---|---|
| v2b, frames suppressed (SUPPRESSED_WATERING), CAM1 | 1,088 of 3,216 (34 %) | [v2-bugs.md, item 3] |
| v2b, healthy run DEGRADED | 116 of 408 frames (28 %) on CAM1 | [v2-bugs.md, item 3] |
| v3 healthy runs, frame status SUPPRESSED_WATERING | 31.3 % (v2.1 and v2.2) | [synthetic-v3-evaluation-v2.2.md, section 2] |
| v3 healthy runs, system status PAUSED_WATERING | 35.5 % (v2.1) to 39.8 % (v2.2) | [synthetic-v3-evaluation-v2.2.md, section 2] |
| v3 healthy runs, system status DEGRADED | 6.3 % (v2.1) to 0.1 % (v2.2) | [synthetic-v3-evaluation-v2.2.md, section 1, C2] |
| v3 daily-watering runs, PAUSED_WATERING | e.g. `nomold_C` 43.1 % to 53.2 % | [synthetic-v3-evaluation-v2.2.md, section 3] |

So roughly 40 % of frames in the healthy watered runs are paused. The v2.2 improvement in DEGRADED is largely a **relabelling**. The number of frames the system cannot analyse did not fall (1,279 paused frames before and after) [synthetic-v3-evaluation-v2.2.md, section 3; v2-bugs-v3.md, section 8]. Whether growth-rate alarms can still fire in those stretches was not tested [v2-bugs-v3.md, section 8]. The pause share is a property of the generator's watering timeline, not shown for real watering [synthetic-v3-evaluation.md, section 5].

#### 7.2.7 Pre-registered v3 criteria, v2.1 against v2.2

| ID | Criterion | v2.1 | v2.2 | Source |
|---|---|---|---|---|
| C0 | No engine crash | FAIL, 6 of 69 crashed | PASS, 0 of 69 | [synthetic-v3-evaluation-v2.2.md, section 1] |
| C1 | No-mold alarms = 0 | PASS | PASS | same |
| C2 | Healthy DEGRADED at most 5 % | FAIL, max 17.2 % | PASS, max 0.5 % | same |
| C3 | Paused within budget | PASS, 1,279 vs 1,658 frames | PASS, identical | same |
| C5a | Green recall | PASS, 18/18 | PASS, 18/18 | same |
| C6b | No PROBABLE_MUSHROOM on soft cobweb | FAIL, 69 cell-frames | PASS, 0 | same |
| C6c | Cobweb never alarms | PASS | PASS | same |
| C8 | No mushroom alarms | PASS, 0 of 793 | PASS, 0 of 793 | same |

Read together with section 6.3: the v2.2 passes are a regression check, not validation.

---

## 8. Honest limits

1. **No real chamber time-lapse exists.** No real mold, cobweb, fog, watering or camera behaviour has been tested. Real claims need a real 17-day no-mold cycle and staged props [design-v2.md, 8.5; synthetic-v3-evaluation.md, section 5].
2. **Thresholds are guesses.** The five tuned values start from the HF colour profile and geometry. No published thresholds for Agaricus beds exist [design-v2.md, 9, item 1]. The other keys are judgement or guess values [design-v2.md, 6.3]. The tuned value `s_min` 0.08 beat its neighbours by one event [tuning-log.md]. The noise floor `sigma_floor` is a placeholder (0.02) until a real static scene is measured [design-v2.md, 4.2; code-review-v2.md, "Config"].
3. **Synthetic evidence only.** Both detector and generator come from the same project and share assumptions. Start positions and speeds are not independent replicates [synthetic-v3-evaluation.md, section 5].
4. **Cobweb is not alarm-detectable by colour at this resolution.** The white rule detects "neutral local whitening that grows faster than the bed". It cannot separate cobweb from early Trichoderma, mycelium breakthrough or pins [design-v2.md, section 9, item 2; diagnosis-cobweb-suppression.md, section 1]. White regions are therefore WATCH only, and only 27 of 32 synthetic cobweb runs gave even a WATCH. Cobweb on a fully white bed may be invisible to any RGB method at this resolution [design-v2.md, 8.5]. The diagnosis assumes about 1 mm per pixel, which holds only for the wide lens, and that lens is not yet sourced [diagnosis-cobweb-suppression.md, section 1; requirements.md, 2.1].
5. **About 40 % of frames are paused in watered runs** (39.8 % on healthy runs, up to 53.2 % on one daily-watering run) [synthetic-v3-evaluation-v2.2.md, sections 2 and 3]. The detector cannot raise a new alarm in some of those stretches, and the white rule is blind for about 30 h after casing or a re-anchor [design-v2.md, 2.3].
6. **The HF labels are AI-made.** No human verified them. The rates measure agreement with those labels, not with the truth [hf-check-v2.md, header]. The 291 photos are only 28 scenes [labels-clean-summary.md].
7. **The HF check has weak specificity** (9 of 16 no-mold photos fired) and used a guessed ground scale (section 7.1).
8. **The JPEG mapping is assumed.** The camera setting 12 is treated as libjpeg quality 80 with 4:2:2 chroma. No real CAM1 JPEG header has been read [synthetic-v2-README.md]. If the real tables are much coarser, the tests must be re-run [synthetic-v2-README.md].
9. **The camera firmware was never run on hardware in this work.** The firmware and the laptop capture scripts are marked untested with the current firmware [requirements.md, 2.1]. The frame reader was built against the controller sketch as read, never run on hardware [06-integration/INDEX.md, "Assumptions to confirm"]. Auto white balance and exposure are still on [requirements.md, 2.2].
10. **Other known limits.** Mold under the casing is invisible. Black mold is not detected by the green rule. Detection is slow by alarm standards [design-v2.md, section 9, items 4, 9 and 10]. The output is advisory only, since no laptop-to-controller link exists [design-v2.md, section 9, item 11]. The camera protocol has three incompatible versions in the sources [requirements.md, 2.5].
11. **The mushroom split is unproven on real caps.** The rim cue sits near the resolution limit with the wide lens [design-v2.md, section 9, item 5].

---

## 9. What would be needed next

These are **recommendations for Ameer**, not decisions. The hardware and firmware choices are his [INDEX.md, "Open decisions (not ours)"; design-v2.md, 2.4].

| Recommendation | Why | Source |
|---|---|---|
| Record a **real chamber time-lapse** of a full no-mold 17-day cycle, both cameras, with a card in place | It would give a real false-alarm bound, real noise and real fog and watering share. This is the largest gap | [design-v2.md, 8.4 and 8.5] |
| Add a **black and white reference card** at bed level | The detector's colour correction depends on it | [INDEX.md, "Open decisions"; design-v2.md, 2.1] |
| **Lock white balance and exposure** in the camera firmware, with the white card reading about 160 to 180 out of 255 | The brief requires it. v2 runs without it but with less margin | [design-v2.md, 2.4] |
| **Log casing, watering and harvest events** (and lid openings) in `events.csv` | The stage policy and watering handling need them. Without a casing event the single cobweb detection in v2b disappeared | [INDEX.md, "Open decisions"; synthetic-v2-evaluation.md, section 9] |
| **Capture hourly** (30 minutes if storage allows) | v2 assumes about hourly frames | [INDEX.md, "Open decisions"; design-v2.md, 8.4] |
| Take **one calibration photo** of a printed grid at bed level, and read the real JPEG header from a real CAM1 photo | To replace the guessed mm² scale and the assumed JPEG mapping | [design-v2.md, 1.2 and section 11] |
| A **human check of the test split** of the HF labels | The labels are AI-made and unverified | [INDEX.md, "Open decisions"; labels-clean-summary.md] |
| Add the **Mendeley set** (Marven to drop the zip in) | The design uses it for a green false-positive rate on healthy bags | [INDEX.md; design-v2.md, 8.3] |
| Run a **second chamber cycle or fresh synthetic stream, scored once**, with thresholds frozen first | The only real test of generalisation | [synthetic-v3-evaluation-v2.2.md, section 4] |
| Staged props (graded, low contrast) with every lid opening logged | Gives detectability for those props only, not for real mold | [design-v2.md, 8.4] |

Never introduce Trichoderma or Cladobotryum on purpose [design-v2.md, 8.4, item 5].

---

## 10. How to run it

Everything is host-side Python. No serial port or board is ever opened by these tools [06-integration/INDEX.md, header]. Packages are listed in `03-code/requirements.txt` (numpy, pillow, opencv-python-headless, pyyaml, matplotlib, pytest-cov, pytest). The project's virtual environment is `03-code/.venv`.

### 10.1 Detector (molddet2)

Run from `03-code`:

```
source .venv/bin/activate
python -m molddet2.run --frames <folder of JPEGs> --out <output folder> \
    [--config <yaml>] [--events <events.csv>] [--no-images] [--fresh]
```

Options, from the program's argument list [molddet2/run.py]:

| Option | Meaning |
|---|---|
| `--frames` | Folder of camera JPEGs (read only). Required |
| `--out` | Output folder: logs, annotated images, state, `status.json`. Required |
| `--config` | YAML or JSON config overlay. Without it the packaged defaults are used |
| `--events` | `events.csv`. Default is `<frames>/events.csv` |
| `--no-images` | Skip the annotated JPEGs |
| `--fresh` | Ignore saved state and start over |

The frozen tuned config is `configs/tuned-cam1.yaml`. It contains the CAM1 card rectangles, so a real camera needs its own card rectangles [tuning-log.md, FREEZE]. `molddet2.run` has no `--once`; it replays a folder of frames [06-integration/INDEX.md, "Note"].

Tests, from `03-code` [fixes-v2.2.md, Suite result]:

```
python -m pytest -q --cov=molddet2 tests      # 304 passed, 97 % coverage
```

### 10.2 Synthetic data and scoring

From `03-code`, commands as given in the READMEs:

```
python -m synth.generate_v2b --scenario all --cams CAM1,CAM2 --out ../04-tests-and-results/synthetic-v2b-data --jobs 6   # [synthetic-v2b-README.md]
python -m synth.generate_v3 --scenario all --out ../04-tests-and-results/synthetic-v3-data --jobs 12                      # [synthetic-v3-README.md]
python evaluate2.py --config configs/tuned-cam1.yaml --frozen-hash <sha256> --cams CAM2 --runs ../04-tests-and-results/synthetic-v2b-run \
    --engine-args "--fresh --no-images" --json <results.json> --report <report.md>                                       # [tuning/final_runs.sh]
python evaluate2.py --v3 --config configs/tuned-cam1.yaml --frozen-hash <sha256> --data ../04-tests-and-results/synthetic-v3-data \
    --runs ../04-tests-and-results/synthetic-v3-run --cams CAM3,CAM4,CAM5 --engine-args "--fresh --no-images" --json <results.json>   # [synthetic-v3-run_all.sh]
```

The `<sha256>` of the frozen config is `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`. The no-casing variants add `--events-name events_no_casing.csv` (and `--only nomold` for v3). These runs execute the detector on every scenario and take hours. The exact scripts used for the delivered runs are `04-tests-and-results/tuning/final_runs.sh` and `04-tests-and-results/synthetic-v3-run_all.sh` [synthetic-v2-evaluation.md, header; synthetic-v3-evaluation.md, header]. The generated image folders are git-ignored and large [synthetic-v2-README.md, Size].

### 10.3 Camera stream, viewer and fake stream (06-integration)

Run from `06-integration`, commands copied from its INDEX [06-integration/INDEX.md, Run]:

```
source ../03-code/.venv/bin/activate
python -m pytest -q --cov=frame_reader --cov=fake_stream --cov=status_export    # 48 pass, 99 %
python fake_stream.py --out /tmp/s.bin --cycles 4 --cameras CAM1,CAM2
python frame_reader.py --input /tmp/s.bin --photos photos --start 2026-12-20T08:00:00 --step 3600
python -m molddet.run --frames ../06-integration/photos --out ../06-integration/mold_out          # v1, from ../03-code
python -m molddet2.run --frames ../06-integration/photos --out ../06-integration/mold_out --config <yaml>   # v2 alternative, from ../03-code
python status_export.py --status mold_out/status.json --dest mold_out/status.js
# open viewer/index.html?photos=../photos&out=../mold_out&cams=CAM1,CAM2  (paths relative to the viewer)
```

Notes:

- The INDEX example and the integration end-to-end test use `molddet.run` (the v1 package) [06-integration/INDEX.md, table and Run]. The v2 detector is `molddet2.run`; the `molddet2` line above is an addition to the INDEX, checked on a fake stream (both lines ran and wrote `status.json`). The INDEX writes `--frames photos --out mold_out` with "from ../03-code", which would point inside `03-code`; the paths above point at the `06-integration` folders that `status_export.py` and the viewer read.
- Both detectors process only `CAM1` unless the config lists more cameras (`input: cameras: [CAM1, CAM2]`). Without `--config`, `molddet2` runs in `global` card mode: no card, WATCH only, and every status says so. Real use needs a config with the camera's own card rectangles [molddet2/defaults.yaml; configs/tuned-cam1.yaml].
- `fake_stream.py` builds fake controller byte streams. With `--images <folder>` it cycles through sample images; the default is synthetic images [fake_stream.py, argument list].
- `frame_reader.py` turns a byte stream into `photos/CAMn_YYYYMMDD_HHMMSS.jpg` (laptop clock). It refuses `/dev/tty*` and `COMn`. For live capture, let another tool write the board's bytes to a file or pipe (`--input -`) [06-integration/INDEX.md, Run].
- The viewer is a static page. It needs no server and no network [06-integration/INDEX.md, table].
- Wire protocol, and the three-way protocol conflict in the sources, are described in `06-integration/INDEX.md`.
