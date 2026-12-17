# Mold detection: algorithm design

Status: design for review (17 Dec 2026). Builds on `plan.md`. Design only: no code was written or run and no hardware was touched.
Inputs read: `INDEX.md`, `00-requirements/requirements.md`, `01-sample-data/shortlist.md`, `01-sample-data/search-papers.md`, `02-design/plan.md`.

## 0. Summary

- **What it is:** a laptop Python program. It reads each new camera JPEG and splits the bed area into a grid of **cells**, each made of **5 x 5 sub-cells** of 16 x 16 px. For every sub-cell it measures RGB colour against a **per-sub-cell baseline** taken at casing. It tracks each sub-cell's change over time and computes a **growth rate per cell**, meaning how fast the affected area of the cell grows per day. A cell is flagged only after the evidence holds for **N consecutive good frames**. A flag clears only through **hysteresis**: the clear-off level is lower than the trigger level.
- **Two rules:**
  - **GREEN** (Trichoderma sporulation): green rises relative to red and blue.
  - **WHITE ANOMALY** (cobweb, or Trichoderma in its early white stage): a patch whitens faster than the rest of the bed and keeps spreading. Colour alone cannot separate cobweb from mycelium, so this rule is driven by growth rate and by excess over the bed.
- **No grayscale image is ever made.** Every feature is a function of the three channels R, G and B: per-channel log ratios, the minimum over channels, and per-channel texture.
- **No neural network and no training.** All thresholds live in one config file.
- **Illumination:** a fixed white/black reference card in view gives per-channel gains and a fog (veil) measure. Without a card, a robust bed-median gain is the fallback.
- **Outputs:** two CSV logs (per frame, per cell), an annotated JPEG, and a `status.json` that the controller or a status page can read.

---

## 1. Pipeline

### 1.1 Stage list

| # | Stage | In | Out |
|---|---|---|---|
| 1 | Ingest | new JPEG in the photos folder | RGB uint8 array and timestamp, or REJECT_CORRUPT |
| 2 | Linearise | uint8 RGB | float linear RGB (LUT) |
| 3 | Sub-cell statistics | linear RGB and ROI | per sub-cell: mean, std and validity per channel |
| 4 | Reference and quality gates | reference-card patches, sub-cell stats | per-channel gains, veil, frame status |
| 5 | Normalise and relate to baseline | sub-cell means, baseline | log-ratio features L_R, L_G, L_B per sub-cell |
| 6 | Global-event check | L of this frame and the previous good frame | GLOBAL_EVENT or OK |
| 7 | Sub-cell scores | L, texture | green score GS, white excess E, texture change dT |
| 8 | Sub-cell states (with hysteresis) | scores, slope of E | active_green, active_white, mushroom_like |
| 9 | Cell aggregation | sub-cell states | affected areas A_G and A_W, growth rates |
| 10 | Cell state machines (persistence N, hysteresis) | areas and rates | CLEAR / WATCH / FLAGGED per rule per cell |
| 11 | System status and outputs | cell states | CSV rows, annotated image, `status.json` |

Frames that fail a gate in stage 4 or 6 are still logged, with their status, but **never** enter time series, rate windows or persistence counters. Those counters are frozen, not reset.

### 1.2 Grid and sub-cells

- **Region of interest (ROI).** A rectangle in pixel coordinates (config `grid.roi`) that covers the visible bed only: no walls and no reservoir partition, which is about 10.6 % of the bed. Its origin and size are snapped to multiples of 16 px.
- **Sub-cell:** 16 x 16 px.
- **Cell:** 5 x 5 sub-cells = 80 x 80 px. The full 640 x 480 frame gives **8 x 6 = 48 cells and 1,200 sub-cells**. A smaller ROI gives fewer cells, never partial cells.
- **Masks.** `grid.exclude_cells` lists cells that are never evaluated (partition, reference card, sensor cables). `grid.mask_rects` lists pixel rectangles that are blanked; sub-cells that touch them are invalid.
- **Cell id:** `r{row}c{col}`, zero-based, top-left = `r0c0`.

Why these sizes:
1. **16 px matches the JPEG layout.** The OV2640 encodes 4:2:0 JPEG at quality 12, whose colour information is stored in 16 x 16 px blocks (MCUs). A 16 px sub-cell aligned to the grid holds exactly one colour block. A sub-cell boundary therefore never splits a block, and the colour mean is as clean as the format allows.
2. **Noise.** The mean of 256 pixels cuts per-pixel sensor and JPEG noise about 16-fold, to below the 1-2 % level the thresholds rely on.
3. **Physical size.** With the required 120-degree-plus lens covering about 680 mm of bed in about 640 px, one sub-cell is about 17 mm and one cell is about 85 mm.
   - A sub-cell is about the size of an early mold spot or a young pin.
   - A cell is large enough that "fraction of the cell affected" is a meaningful growth measure: it steps in 4 % increments.
   - With the current standard lens (about 130 mm field), a sub-cell is about 3.5 mm. The same pixel grid then simply sees finer detail, and no parameter needs to change except the area thresholds, if desired.
4. **Cost.** 48 cells keep the cell log small: 48 rows per frame, about 20 k rows per 17-day cycle at hourly capture. They also keep the annotated image readable.

### 1.3 Pixel statistics (stage 2-3)

1. **Decode** to RGB. If OpenCV is used, convert from BGR.
2. **Linearise:** `v = (p/255) ** gamma` with `gamma = 2.2`, using a 256-entry lookup table. Channel gains, which is what auto white balance and exposure apply, are multiplicative only in linear light. This step is what makes stage 5 valid.
3. **Pixel validity**, judged on the uint8 values:
   - A pixel is **clipped** if any channel is at or above `pixel.clip_level` (250).
   - A pixel is **black** if all channels are at or below `pixel.dark_level` (8).
4. For every sub-cell s and channel c in {R, G, B}, over valid pixels only, compute:
   - `mu_c(s)` = mean of linear values;
   - `sd_c(s)` = standard deviation;
   - the clipped fraction and the black fraction.
5. **Sub-cell valid** if clipped fraction <= `pixel.max_clip_frac` (0.05), black fraction <= `pixel.max_dark_frac` (0.5), and the sub-cell is not masked.
6. **Texture** (per-channel, not grayscale): `T(s) = (1/3) * sum_c sd_c(s) / (mu_c(s) + eps)`, with `eps = 0.01`.

Implementation hint: crop the ROI, then `reshape(H/16, 16, W/16, 16, 3)` and take the mean and std over axes (1, 3). This is fully vectorised; one frame takes milliseconds.

### 1.4 Illumination normalisation (stage 4-5)

**Problem.** Auto white balance (AWB) and auto exposure (AE) are **not disabled** in the current firmware. Every frame may therefore carry unknown per-channel gains `k_c(t)`. In linear light, a pixel is `observed_c = k_c(t) * reflectance_c * light_c`. Taking logs turns these gains into an **additive offset that is the same for every sub-cell**, so the offset can be measured and removed.

**Reference card (recommended, mode `card`).**
- A small, laminated, matte card is fixed at bed level, inside the ROI's excluded area (one corner cell, listed in `exclude_cells`).
- It has one **white** patch (or light grey, about 80 % reflectance, so it never clips) and one **matte black** patch.
- The patch rectangles are set in config: `reference.white_rect` and `reference.black_rect`.
- Per frame, take the trimmed mean (drop the top and bottom 10 %) of each patch, per channel: `Wc(t)` and `Kc(t)`.
- **Gains:** `g_c(t) = 1 / Wc(t)`. Every sub-cell mean is put in **card units**: `m_c(s,t) = g_c(t) * mu_c(s,t)`. After this step, the white card always reads (1, 1, 1), so a white surface is neutral whatever AWB did.
- **Veil (fog) index:** `V(t) = (1/3) * sum_c Kc(t) / Wc(t)`. Fog or a haze on the lid adds scattered light, so the black patch rises relative to the white patch.

**Fallback (mode `global`, no card).**
- `m_c(s,t) = mu_c(s,t)`, raw linear values.
- After the log ratios below are formed, subtract `o_c(t) = median over valid, non-active sub-cells of l_c(s,t)`.
- This assumes **most of the bed did not really change colour since the last frame of the baseline**. That holds unless mold or mycelium covers more than about half of the bed. In global mode, bed-wide changes become invisible: see limitations.

**Log ratio to baseline**, per sub-cell and channel:
`L_c(s,t) = ln(m_c(s,t) + eps) - ln(B_c(s) + eps)`, minus `o_c(t)` in global mode.
`B_c(s)` is the baseline in the same units (section 1.5).

**Lighting sanity checks.** The frame is rejected as `REJECT_LIGHTING` if:
- any `|ln(g_c(t) / g_c^base)| > ln(reference.gain_max_ratio)`, default ln 2; or
- in global mode, any `|o_c(t)| > ln(reference.gain_max_ratio)`.

**Tint check.** This targets the strong green first frame seen after power-up. The tint index is `tau(t) = ln(W_G / ((W_R + W_B)/2))`, taken from the card. In global mode the same formula uses the bed median `mu` per channel. The frame is rejected as `REJECT_TINT` if `|tau(t) - tau_base| > quality.tint_max` (0.30).

### 1.5 Baseline

- **Trigger events** (rows in `events.csv`, see section 4.1):
  - `start` (first use, spawn run on compost);
  - `casing`, which is **mandatory**: the surface changes from brown compost to pale peat;
  - `rebaseline` (manual, for example after the camera was moved).
- After a trigger, the next `baseline.n_frames` (6) frames that pass every quality gate are collected. Collection must finish within `baseline.max_hours` (12 h). Otherwise status is `DEGRADED` with message `baseline incomplete`. During collection, status is `BASELINE_BUILDING` and no detection runs.
- **Per sub-cell:**
  - `B_c(s)` = median over the baseline frames of `m_c(s,t)`;
  - `T_B(s)` = median of `T(s,t)`;
  - `nB(s)` = `1.4826 * MAD` over baseline frames of `min_c L_c(s,t)`, computed after B is known. This is the noise level of that sub-cell.
- A sub-cell is invalid in the baseline if it was valid in fewer than half of the baseline frames. It stays invalid until the next baseline.
- **Card baseline:** `g_c^base`, `tau_base` and `V_base` are the medians over the baseline frames.
- A baseline reset also:
  - clears all sub-cell and cell states;
  - clears the rate windows;
  - un-latches the alarm, which is logged;
  - sets `day0 = timestamp of the trigger`, used for the stage logic in section 1.9.
- The baseline is stored on disk with the state (section 4.5), so a restart does not lose it.

### 1.6 Quality gates (frame status)

Evaluated in this order; the first one that fails sets the status.

| Status | Rule (defaults) |
|---|---|
| `REJECT_CORRUPT` | JPEG does not decode, or the size is not the expected 640 x 480 |
| `REJECT_DUPLICATE` | mean absolute difference from the previous frame's sub-cell means < 1e-4 in every channel (the camera returned a stale buffer) |
| `REJECT_DARK` | median sub-cell `sum_c mu_c` below 0.02, or the white patch below 0.05 (LEDs off) |
| `REJECT_TINT` | section 1.4 |
| `REJECT_LIGHTING` | section 1.4 |
| `REJECT_FOG` | card mode: `V(t) - V_base > quality.fog_veil_delta` (0.06). Both modes: median over valid sub-cells of `ln(T(s,t)/T_B(s)) < -quality.fog_contrast_drop` (0.35, a texture loss of about 30 % across the whole bed at once) |
| `REJECT_LOWVALID` | valid sub-cells < `quality.min_valid_frac` (0.7) of the ROI |
| `SUPPRESSED_WATERING` | timestamp within `watering.suppress_hours` (3 h) after a `watering` event |
| `GLOBAL_EVENT` | section 1.7 |
| `OK` | passed everything |

### 1.7 Global-event check

Compare with the previous `OK` frame:
`J(s) = max_c |L_c(s,t) - L_c(s,t_prev)|`.

If the fraction of valid sub-cells with `J(s) > quality.global_jump` (0.15, about a 16 % change) exceeds `quality.global_frac` (0.5), the frame is `GLOBAL_EVENT`. Mold does not change half the bed between two captures an hour apart. Lighting, fog, watering, a bumped camera or a lid opened during capture can.

If `quality.max_consecutive_global` (6) consecutive frames are `GLOBAL_EVENT`, status becomes `DEGRADED` with message `persistent global change: check camera/lighting, consider rebaseline`. There is no automatic rebaseline, because that could hide mold.

### 1.8 Sub-cell scores

All scores are computed on `OK` frames, for valid sub-cells.

**Green score** (Trichoderma colour), relative to baseline and free of illumination:
`GS(s,t) = L_G(s,t) - max(L_R(s,t), L_B(s,t))`

It is positive when green rose more, or fell less, than both red and blue.

Worked examples, using assumed illustrative linear values (to be replaced with measured ones):

| From | To | GS | Fires? |
|---|---|---|---|
| pale peat (0.25, 0.18, 0.12) | green mold (0.10, 0.18, 0.08) | +0.41 | yes |
| white mycelium (0.60, 0.60, 0.55) | dark green spores (0.15, 0.25, 0.12) | +0.51 | yes |
| peat | white mycelium | -0.30 | no |
| brown compost | white mycelium | about -0.6 | no |

Whitening therefore never triggers the green rule.

**Absolute green check** (card mode only, because it needs a neutral reference):
`m_G(s,t) >= (1 + green.abs_margin) * max(m_R(s,t), m_B(s,t))`, with `abs_margin = 0.05`.

**White excess** (brightening of all three channels, relative to the rest of the bed):
- `WS(s,t) = min_c L_c(s,t)`: by how much the **least-increased** channel rose. A surface whitens only if R, G and B all rise.
- `E(s,t) = WS(s,t) - median_{valid s'} WS(s',t)`: the excess over the bed.
  - It removes uniform changes: residual lighting drift, and the bed-wide whitening during the case run when mycelium colonises the casing.
  - It removes a uniform drying-out after watering.
- `RE(s,t)` = **Theil-Sen slope** of `E(s,.)` over the last `rate.window_hours` (12 h) of `OK` frames, in units per day.
  - Theil-Sen = median of all pairwise slopes `(y_j - y_i)/(t_j - t_i)`.
  - At most 12-24 points, so O(n^2) is trivial.
  - It is robust to one or two bad frames.
  - Computed only if there are at least `rate.min_points` (5) points spanning at least half the window. Otherwise RE is undefined and the sub-cell cannot newly activate.
- **Absolute whiteness** (card mode only): `min_c m_c(s,t) >= white.abs_min` (0.35 of card white).

**Texture change:** `dT(s,t) = ln(T(s,t) / T_B(s))`.
- Mushroom pins and caps add edges and shadows, so dT goes up.
- A cobweb veil softens texture, so dT is flat or down.
- This is a **hypothesis to be checked on real images**, not a proven cue.

### 1.9 Sub-cell states (hysteresis at sub-cell level)

**Green active.**
- Turns **on** when `GS >= green.gs_on` (0.20) **and** the absolute green check holds (card mode).
- Stays on while `GS >= green.gs_off` (0.12).

**White active.**
- Turns **on** when all of these hold:
  - `E >= e_on_eff(s)`, where `e_on_eff(s) = max(white.e_on * stage_factor, white.noise_k * nB(s))`;
  - `RE >= white.rate_on * stage_factor`;
  - the absolute whiteness check holds (card mode).
- Stays on while `E >= white.e_off` (0.15).
- Defaults: `white.e_on` 0.25 (all three channels at least about 28 % brighter than the bed trend); `white.rate_on` 0.15 per day; `white.noise_k` 4.
- The slope is needed only to switch **on**. A fully covered sub-cell whose brightness has levelled off stays active, so a finished patch does not "disappear".

**Stage factor.**
- `stage_factor = stage.case_run_factor` (1.5) while `days since casing < stage.case_run_days` (7). Patchy mycelium breakthrough during the case run is the main source of false white alarms.
- Otherwise `stage_factor = 1`.

**Mushroom-like.**
- Applies only if `days since casing >= stage.pinning_day` (7).
- Find 4-connected clusters of white-active sub-cells.
- A cluster is labelled `PROBABLE_MUSHROOM` if:
  - its size is <= `mushroom.blob_max_subcells` (9, about a 50 mm square); and
  - at least half its sub-cells have `dT >= mushroom.dT_min` (0.34, a texture increase of about 40 %).
- Mushroom-labelled sub-cells are excluded from the white area. They are logged and drawn in cyan.

### 1.10 Cell aggregation and growth rate (primary method)

For each cell c and each rule X in {W, G}:

- `n_valid(c)` = number of valid sub-cells in the cell. If `n_valid < cell.min_valid_frac * 25` (0.6), the cell is `UNKNOWN` for this frame and its counters are frozen.
- **Affected area:** `A_X(c,t) = (number of X-active sub-cells, excluding mushroom for W) / n_valid(c)`, in the range 0..1.
- **Growth rate:** `G_X(c,t)` = Theil-Sen slope of `A_X(c,.)` over the last `rate.window_hours` of `OK` frames, as a fraction of the cell per day. For example, 0.25 per day means a quarter of the cell (about 21 x 85 mm) becomes newly covered per day.

**Cell evidence:**
- **White ON evidence:** `A_W >= white.cell_area_on` (0.20, that is 5 of 25 sub-cells) **and** `G_W >= white.cell_growth_on` (0.20 per day). Growth is required, because cobweb is separated from static white features by its spreading, not its colour.
- **White OFF evidence:** `A_W < white.cell_area_off` (0.10).
- **Green ON evidence:** `A_G >= green.cell_area_on` (0.08, that is 2 sub-cells). Green colour is specific enough that growth is not required to switch on. `G_G` is logged and shown as the cell's growth rate.
- **Green OFF evidence:** `A_G < green.cell_area_off` (0.04).

### 1.11 Cell state machine (persistence N and hysteresis)

There is one machine per cell per rule. Only `OK` frames advance it; every other status freezes it.

```
CLEAR   --ON evidence-->                WATCH (k = 1)
WATCH   --ON evidence, k+1 >= n_on-->   FLAGGED
WATCH   --no ON evidence-->             CLEAR (k = 0)
FLAGGED --OFF evidence, m+1 >= n_off--> CLEAR
FLAGGED --not OFF evidence-->           FLAGGED (m = 0)
```

Defaults:
- White: `white.n_on = 4` and `white.n_off = 6` frames.
- Green: `green.n_on = 3` and `green.n_off = 6` frames.
- The `persistence.min_on_hours` (2 h) rule also requires that the frames counted for n_on span at least 2 h, so that a burst of fast captures cannot satisfy N.

Hysteresis comes from two places:
1. Sub-cell on/off thresholds (`gs_on`/`gs_off`, `e_on`/`e_off`).
2. Cell on/off areas (`area_on`/`area_off`), together with the n_on/n_off asymmetry.

**Combined label per cell** (for display and the JSON):
- `GREEN_MOLD` if green is FLAGGED;
- otherwise `WHITE_ANOMALY` if white is FLAGGED;
- a cell first flagged `WHITE_ANOMALY` that later becomes `GREEN_MOLD` is reported as **Trichoderma confirmed (white-then-green)**, following the AHDB description: white first, green 3-5 days later;
- otherwise `WATCH`, `PROBABLE_MUSHROOM`, `UNKNOWN`, `MASKED` or `CLEAR`.

### 1.12 System status (per camera, then combined)

Priority order: `DEGRADED` > `ALARM_GREEN` > `ALARM_WHITE` > `WATCH` > `BASELINE_BUILDING` > `OK`.

- **ALARM_x** is raised when at least `alarm.min_cells` (1) cell is FLAGGED for rule x.
  - If `alarm.latch` is true, the alarm stays until an `ack` event, even after cells clear.
  - The JSON then also reports `"active": false` while it is still latched.
- **DEGRADED** when any of these holds:
  - no `OK` frame for `alarm.stale_hours` (3 h);
  - a persistent global change;
  - the baseline is incomplete.
- **Recommended action** (advisory text only; this design does not drive any actuator):
  - `ALARM_WHITE` -> `reduce_airflow_and_inspect`, because more airflow spreads cobweb (brief correction 1.9);
  - `ALARM_GREEN` -> `inspect_and_remove_patch`;
  - `DEGRADED` -> `check_camera_lighting`.

---

## 2. Config file: every tunable parameter

The config file is `mold_config.yaml`, next to the script. Every value below is a default. All thresholds act on **linear**, card-normalised values, or on natural-log ratios: 0.10 in log is about a 10.5 % change.

**Input**

| Key | Default | Meaning |
|---|---|---|
| `input.photos_dir` | `photos` | Folder that save_photos.py / live_view.py write to |
| `input.cameras` | `[CAM1]` | Camera prefixes to process. Each camera has its own grid, baseline and state |
| `input.filename_regex` | `^(CAM\d)_(\d{8}_\d{6})\.jpg$` | How to read the camera and time from the name |
| `input.ignore_regex` | `^latest_` | Files to skip (live_view.py overwrites these) |
| `input.events_file` | `events.csv` | Farmer and controller events (casing, watering, ack) |
| `input.poll_seconds` | 30 | How often `--watch` mode looks for new files |
| `input.expected_size` | `[640, 480]` | Frames of another size are rejected |

**Grid**

| Key | Default | Meaning |
|---|---|---|
| `grid.roi` | `[0, 0, 640, 480]` | Bed area in pixels (x0, y0, x1, y1), snapped to 16 px |
| `grid.subcell_px` | 16 | Sub-cell side; keep at 16 (JPEG block alignment) |
| `grid.subcells_per_cell` | 5 | Cell = 5 x 5 sub-cells |
| `grid.exclude_cells` | `[]` | Cells never evaluated (partition, reference card) |
| `grid.mask_rects` | `[]` | Extra pixel rectangles to ignore (cables, label) |

**Pixel**

| Key | Default | Meaning |
|---|---|---|
| `pixel.gamma` | 2.2 | Undo JPEG gamma so channel gains are multiplicative |
| `pixel.clip_level` | 250 | A pixel with any channel at this value or above is treated as glare |
| `pixel.dark_level` | 8 | A pixel with all channels at this value or below is treated as black |
| `pixel.max_clip_frac` | 0.05 | Above 5 % glare pixels, the sub-cell is ignored |
| `pixel.max_dark_frac` | 0.5 | Above 50 % black pixels, the sub-cell is ignored |
| `pixel.eps` | 0.01 | Small constant that keeps logs of dark values stable |

**Reference**

| Key | Default | Meaning |
|---|---|---|
| `reference.mode` | `card` | `card` = use the white/black card; `global` = bed-median correction |
| `reference.white_rect` | none | White patch pixel rectangle (required in card mode) |
| `reference.black_rect` | none | Black patch pixel rectangle (required in card mode) |
| `reference.trim` | 0.10 | Fraction trimmed from each end when averaging a patch |
| `reference.gain_max_ratio` | 2.0 | Larger lighting or gain swings than this are rejected, not corrected |

**Quality**

| Key | Default | Meaning |
|---|---|---|
| `quality.tint_max` | 0.30 | Allowed change of the card's green/magenta balance before a frame counts as "tinted" |
| `quality.fog_veil_delta` | 0.06 | How much the black patch may brighten (relative to white) before the frame counts as fogged |
| `quality.fog_contrast_drop` | 0.35 | Whole-bed texture loss (log) that also counts as fog |
| `quality.min_valid_frac` | 0.7 | Minimum share of usable sub-cells per frame |
| `quality.global_jump` | 0.15 | Per-sub-cell change between frames that counts as a "jump" |
| `quality.global_frac` | 0.5 | If more of the bed than this jumps at once, it is lighting/fog/watering, not mold |
| `quality.max_consecutive_global` | 6 | After this many global events in a row, report DEGRADED |
| `quality.dark_frame_level` | 0.02 | Median brightness below which the frame counts as "LEDs off" |

**Baseline**

| Key | Default | Meaning |
|---|---|---|
| `baseline.n_frames` | 6 | Good frames averaged (median) to make the baseline |
| `baseline.max_hours` | 12 | Time allowed to collect them |

**Rate**

| Key | Default | Meaning |
|---|---|---|
| `rate.window_hours` | 12 | History used to measure growth rate |
| `rate.min_points` | 5 | Fewest good frames in the window needed to trust a rate |

**Green rule**

| Key | Default | Meaning |
|---|---|---|
| `green.gs_on` | 0.20 | How much more green (vs red/blue, relative to baseline) turns a sub-cell green |
| `green.gs_off` | 0.12 | Level below which a green sub-cell switches back off |
| `green.abs_margin` | 0.05 | Card mode: green must exceed red and blue by 5 % in absolute terms |
| `green.cell_area_on` | 0.08 | Share of a cell that must be green to start counting (2 sub-cells) |
| `green.cell_area_off` | 0.04 | Share below which a green cell starts clearing |
| `green.n_on` | 3 | Consecutive good frames needed to flag green |
| `green.n_off` | 6 | Consecutive good frames needed to clear green |

**White rule**

| Key | Default | Meaning |
|---|---|---|
| `white.e_on` | 0.25 | How much whiter than the rest of the bed (all three channels) turns a sub-cell "white-active" |
| `white.e_off` | 0.15 | Level below which it switches back off |
| `white.rate_on` | 0.15 /day | Minimum speed of that whitening to switch on |
| `white.noise_k` | 4 | Noisy sub-cells need a change of at least 4x their own baseline noise |
| `white.abs_min` | 0.35 | Card mode: the sub-cell must actually look whitish (darkest channel at least 35 % of card white) |
| `white.cell_area_on` | 0.20 | Share of a cell that must be white-active (5 sub-cells) |
| `white.cell_growth_on` | 0.20 /day | The white area must also be growing at least this fast |
| `white.cell_area_off` | 0.10 | Share below which a white cell starts clearing |
| `white.n_on` | 4 | Consecutive good frames needed to flag white |
| `white.n_off` | 6 | Consecutive good frames needed to clear white |

**Persistence and cell**

| Key | Default | Meaning |
|---|---|---|
| `persistence.min_on_hours` | 2 | The n_on frames must span at least this long |
| `cell.min_valid_frac` | 0.6 | A cell with fewer usable sub-cells is UNKNOWN for that frame |

**Stage**

| Key | Default | Meaning |
|---|---|---|
| `stage.case_run_days` | 7 | Days after casing with stricter white thresholds (mycelium breakthrough) |
| `stage.case_run_factor` | 1.5 | How much stricter (multiplies `e_on` and `rate_on`) |
| `stage.pinning_day` | 7 | From this day after casing, small textured white blobs are treated as probable mushrooms |

**Mushroom**

| Key | Default | Meaning |
|---|---|---|
| `mushroom.blob_max_subcells` | 9 | Largest white cluster still allowed to be "a mushroom" |
| `mushroom.dT_min` | 0.34 | Texture increase (log; about 40 %) that marks a sub-cell as mushroom-like |

**Watering**

| Key | Default | Meaning |
|---|---|---|
| `watering.suppress_hours` | 3 | After a watering event, frames are logged but not used |

**Alarm**

| Key | Default | Meaning |
|---|---|---|
| `alarm.min_cells` | 1 | Flagged cells needed to raise an alarm |
| `alarm.latch` | true | The alarm stays raised until the farmer acknowledges it |
| `alarm.stale_hours` | 3 | With no good frame for this long, status = DEGRADED |

**Output**

| Key | Default | Meaning |
|---|---|---|
| `output.dir` | `mold_out` | Where logs, images, state and status go |
| `output.annotate_every` | 1 | Write an annotated image every Nth frame (latest is always written) |
| `output.keep_annotated_days` | 30 | Annotated images older than this are deleted at start-up |
| `output.debug_subcells` | false | Also save per-sub-cell features (`.npz`) for tuning |

The capture interval itself is set in `save_photos.py --interval`. **The recommended value is 3600 s (1 h).** All "frames" counts above assume about 1 h per frame. At a different cadence, scale `n_on`, `n_off` and `baseline.n_frames`. Rates are per day, so they need no change.

The program validates the config at start-up (types, ranges, card rectangles inside the frame, `on` > `off` for every pair). It refuses to run with a clear message on an error.

---

## 3. Failure modes and mitigations

| Failure | What it looks like | Mitigation in this design | Residual risk |
|---|---|---|---|
| **Lighting drift / AWB / AE** (not disabled in firmware) | All channels change by per-channel factors; sudden jumps when AWB re-settles | Linearise; then the card gives `g_c` (or the bed median in global mode); log-ratio features cancel the gains; frames with gains beyond 2x are rejected; `GLOBAL_EVENT` catches jumps. **Still fix firmware**: set fixed WB/exposure (`set_whitebal(0)`, `set_awb_gain(0)`, `set_exposure_ctrl(0)`, `set_aec2(0)`, fixed `set_aec_value`, `set_gain_ctrl(0)`) | AWB that is not a pure per-channel gain (non-linear tone curves, saturation boosts) leaves small residual colour shifts; the card measures them only at one colour |
| **First-frame green tint** | Whole image green | `REJECT_TINT` via the card balance; the firmware already discards warm-up frames | none significant |
| **LED glare / hot spots** | Clipped white spots that look like cobweb | Clipped-pixel exclusion per sub-cell; a diffuser is required (brief) | Partial clipping just below 250 still biases a sub-cell; it is static, though, so the growth requirement stops it alarming |
| **Lid fog / condensation** | Bed-wide loss of contrast, everything lighter and greyer: looks like global whitening | Veil index from the black patch; whole-bed texture drop; global-event check; fog frames are excluded, not used | **Partial fog** (droplets over one region) gives local whitening and softening, the same signature as cobweb. Growth persistence helps (fog comes and goes with heater cycles), but slow-forming patchy fog can false-alarm. Lid fog test still to do (requirements 2.3) |
| **Watering / misting** | Bed darkens, then lightens as it dries | `watering` events suppress frames for 3 h; bed-median subtraction removes uniform drying; the white rule needs whitening **above the bed**, so drying back to normal is not "growth" | Watering not logged as an event; very uneven wetting where one patch dries much faster than the rest |
| **Case-run mycelium** (days 0-7 after casing) | Bed-wide whitening, patchy at first | Bed-median excess removes the uniform part; case-run factor 1.5; growth must persist for N frames | **Main false-alarm source.** Patchy breakthrough is a genuine fast local whitening. Expect WATCH states in this period; real thresholds must come from a real case-run time-lapse |
| **Mushroom pins and caps** (from about day 7-10) | Small white/cream discs, growing quickly, with shadows | Size-limited, texture-increasing clusters are labelled `PROBABLE_MUSHROOM` and excluded; the green rule is not affected (caps are not green) | Clumps of caps larger than 9 sub-cells; cobweb growing on or next to caps is hidden; texture cue unproven |
| **Harvest** | Caps removed: sudden darkening | Decreases never trigger either rule; large removals trigger `GLOBAL_EVENT` | Areas cleared then regrow (next flush): pins again, same handling as above |
| **Shadows** | Fixed LEDs give fixed shadows; caps cast new shadows | Darkening does not trigger either rule; log ratios are gain-invariant | A shadow over a green patch lowers its intensity but not GS much |
| **Camera moved / lid bumped** | Every edge shifts; many sub-cells jump | `GLOBAL_EVENT`, then `DEGRADED` after 6; farmer re-baselines | Shift of 1-3 px gives only a small jump spread everywhere and is not caught; it raises texture noise. Mount the box rigidly; optional later: FFT phase-correlation check on the card region |
| **Camera or laptop off** | No new files | `stale_hours` raises DEGRADED; the state file allows a restart with no loss of baseline | Mold that grows during an outage is detected later (rates use real timestamps, so they stay correct) |
| **Clock jump** (laptop time changed) | Filenames out of order | Process frames sorted by timestamp; a frame older than the last processed frame is logged `REJECT_ORDER` | — |

---

## 4. Interface

### 4.1 Input

- **Photos:** `<photos_dir>/CAM1_YYYYMMDD_HHMMSS.jpg` (and `CAM2_...`), as written by `save_photos.py` and by `live_view.py --save-every`. Time = laptop clock, taken from the name; the file's modification time is the fallback if the name does not match. Files matching `latest_*` are ignored. Files are **read only**, never moved or edited.
- **Events:** `<events_file>`, a CSV with header `timestamp,camera,event,note`.
  - `timestamp` = `YYYY-MM-DD HH:MM:SS`, laptop local time.
  - `camera` = `CAM1`, `CAM2` or `ALL`.
  - `event` is one of `start`, `casing`, `rebaseline`, `watering`, `ack`, `harvest`. Harvest is logged only.
  - Written by the farmer (one line in a text editor), or later by the controller.
- **Command line:**
  - `python mold_detect.py --config mold_config.yaml [--once | --watch] [--replay DIR]`
  - `--once` processes all new files and exits.
  - `--watch` polls.
  - `--replay` processes a folder of historical or synthetic frames into a separate output dir. It is used for validation.

### 4.2 Frame log: `mold_out/log/<CAM>_frames.csv`

One row per input file.

| Column | Meaning |
|---|---|
| `timestamp` | ISO time from the filename |
| `file` | file name |
| `camera` | CAM1 / CAM2 |
| `frame_status` | OK, BASELINE_BUILDING, REJECT_*, SUPPRESSED_WATERING, GLOBAL_EVENT |
| `days_since_casing` | float, blank before casing |
| `gain_r`, `gain_g`, `gain_b` | card gains `g_c` (or the global offsets as exp(o_c)) |
| `tint` | tau(t) - tau_base |
| `veil` | V(t) - V_base (blank in global mode) |
| `texture_shift` | median dT over the bed |
| `bed_white_shift` | median WS over the bed (tracks case-run whitening) |
| `valid_subcells` | count |
| `global_jump_frac` | fraction of sub-cells that jumped |
| `n_green_active`, `n_white_active`, `n_mushroom` | sub-cell counts |
| `n_cells_watch`, `n_cells_green`, `n_cells_white` | cell counts |
| `system_status` | as in section 1.12 |
| `alarm_latched` | 0/1 |

### 4.3 Cell log: `mold_out/log/<CAM>_cells.csv`

One row per cell per `OK` frame (48 rows per frame).

| Column | Meaning |
|---|---|
| `timestamp`, `camera`, `cell_id`, `row`, `col` | identity |
| `n_valid` | usable sub-cells (0-25) |
| `mean_r`, `mean_g`, `mean_b` | median over the cell's sub-cells of `m_c` (card units, or linear 0-1) |
| `L_r`, `L_g`, `L_b` | median log ratios to baseline |
| `gs_max` | maximum green score in the cell |
| `e_max` | maximum white excess in the cell |
| `area_green`, `area_white` | A_G, A_W (0-1) |
| `rate_green`, `rate_white` | G_G, G_W (fraction of cell per day; blank if not enough points) |
| `n_mushroom` | mushroom-like sub-cells |
| `state_green`, `state_white` | CLEAR / WATCH / FLAGGED / UNKNOWN |
| `count_on`, `count_off` | current persistence counters (white, then green, separated by `/`) |
| `label` | combined label (section 1.11) |

Size: 48 rows/h x 24 x 17 days is about 20 k rows (about 3 MB) per cycle. That is fine for Excel and for the report plots.

### 4.4 Annotated image: `mold_out/annotated/<CAM>_YYYYMMDD_HHMMSS_annot.jpg` and `<CAM>_latest_annot.jpg`

- Drawn on the **original** frame, not the normalised one, with a 40 px text bar added below (640 x 520).
- **Grid:** thin dark grey cell lines. Excluded or masked cells are shaded dark grey and the reference card is boxed in blue.
- **Cell outlines:** WATCH = yellow, 1 px; WHITE_ANOMALY = magenta, 3 px (white would be invisible on white); GREEN_MOLD = red, 3 px; Trichoderma confirmed = red with a magenta inner line; UNKNOWN = dashed grey.
- **Sub-cell dots** (4 px): magenta = white-active, red = green-active, cyan = probable mushroom.
- Flagged cells carry the `cell_id` and the rate (for example `r2c5 W 0.35/d`) in their corner.
- **Text bar:** camera, timestamp, frame_status, system_status, days since casing, gains, counts of flagged cells.
- The latest image is written atomically: write to a temporary file, then `os.replace`. This allows `live_view.html` (or a copy of it) to show `<CAM>_latest_annot.jpg` next to the live photo.

### 4.5 State: `mold_out/state/<CAM>_state.npz` and `<CAM>_state.json`

- The `.npz` holds the baseline arrays, the per-sub-cell time series for the last `window_hours`, and the sub-cell states.
- The `.json` holds the cell machines and counters, the last processed timestamp, day0, the alarm latch and the processed-file list (a hash of the name).
- Both are written atomically after every frame, so a crash or power cut loses at most one frame.

### 4.6 Status for the controller: `mold_out/status.json` (atomic write)

```json
{
  "schema_version": 1,
  "updated": "2026-12-20T14:00:12",
  "system_status": "ALARM_WHITE",
  "recommended_action": "reduce_airflow_and_inspect",
  "message": "CAM1: white anomaly spreading in 2 cells",
  "cameras": [
    {
      "camera": "CAM1",
      "status": "ALARM_WHITE",
      "last_frame": "2026-12-20T14:00:00",
      "last_ok_frame": "2026-12-20T14:00:00",
      "hours_since_ok": 0.0,
      "baseline": {"event": "casing", "set_at": "2026-12-18T09:00:00", "frames": 6},
      "days_since_casing": 2.2,
      "alarm": {"latched": true, "active": true, "type": "white", "since": "2026-12-20T11:00:00"},
      "flagged_cells": [
        {"cell": "r2c5", "type": "white", "since": "2026-12-20T11:00:00",
         "area": 0.36, "rate_per_day": 0.41, "label": "WHITE_ANOMALY"}
      ],
      "watch_cells": ["r2c6"],
      "frame_counts_24h": {"ok": 21, "rejected": 2, "global_event": 1}
    }
  ]
}
```

- The **controller contract**, which the controller does not need to understand:
  - `system_status`: one of the six values;
  - `recommended_action`: `none`, `reduce_airflow_and_inspect`, `inspect_and_remove_patch` or `check_camera_lighting`;
  - `updated`, for a staleness check on the reader side.
- No laptop-to-controller link exists yet (requirements 1.15, gap 12). This file is the hand-over point for whatever link or status page is chosen. The detector never actuates anything itself.

---

## 5. Validation plan

### 5.1 Metrics

Ground truth comes per frame as a mask: a painted mask for synthetic data, or a hand-drawn polygon for real data. A cell is **truly positive** for rule X at time t if the ground-truth area of type X in that cell is >= 10 % of the cell. The cell **onset** is the first time it becomes truly positive.

| Metric | Definition | Target (synthetic) |
|---|---|---|
| Per-cell precision / recall / F1 | Over all (cell, OK-frame) pairs: predicted FLAGGED vs truly positive. A cell that is truly positive but still within the expected delay (onset + n_on frames) is not counted as a miss | precision >= 0.9, recall >= 0.9 |
| Event recall | Fraction of ground-truth mold patches that flag at least one overlapping cell before the run ends | 1.0 for growth >= 2 cm/day |
| Detection delay | First FLAGGED time - cell onset, in hours; report the median and the 90th percentile | median <= 12 h, p90 <= 24 h at 1 h cadence |
| False alarms per week | Distinct CLEAR->FLAGGED transitions in cells with no ground truth, divided by (OK hours / 168) | <= 1 per week per camera |
| Alarm false alarms per week | The same, at system level (latched alarms) | <= 0.5 per week |
| Gate accuracy | For injected disturbances: share of fog / tint / dark / duplicate frames given the right reject status; share of clean frames wrongly rejected | >= 0.95 caught, <= 2 % clean rejected |
| Minimum detectable growth | Slowest synthetic growth rate (mm/day radius) still flagged within 48 h | report the number, no target |

Also report a **threshold sweep**: precision/recall and false alarms per week while varying `e_on`, `rate_on`, `gs_on` and `n_on`. This shows the operating point is not cherry-picked.

### 5.2 Synthetic scenarios

A generator script paints over a base bed image to make hourly frame sequences of 7-14 days. Each frame is re-encoded as 640 x 480 JPEG quality about 12 to keep the real artefacts, with per-pixel noise added. Base textures:
- the HF green-mold crops (for green colour);
- procedurally generated brown and pale-peat textures;
- later, real chamber frames.

| # | Scenario | Expected result | Tests |
|---|---|---|---|
| S0 | Static bed, noise only, 14 days | No flags | Noise floor, false alarms per week |
| S1 | Per-channel gain random walk of ±20 %, plus 5 sudden AWB jumps and 3 exposure steps | No flags; jumps are GLOBAL_EVENT or corrected | Normalisation, card vs global mode |
| S2 | Fog: grey veil plus blur for 1-4 h, both bed-wide and on half the lid | Bed-wide fog is REJECT_FOG; half-lid fog: count false alarms | Fog gates; partial-fog risk |
| S3 | Watering: bed darkens 20-30 % and recovers over 3 h; with and without an event row; with uneven patches | No flags with the event; false alarms counted without it | Suppression, bed-median excess |
| S4 | Case run: uniform whitening over 7 days; then patchy breakthrough at several speeds | Uniform: no flags. Patchy: WATCH allowed, false alarms counted | Stage factor, bed excess |
| S5 | Cobweb: diffuse white blob, soft edges, growing radially at 0.5 / 1 / 2 / 4 cm per day, from random positions, on top of S4 | Flag; record delay vs rate | Primary white rule, growth rate |
| S6 | Trichoderma: white patch for 3-5 days, then a green centre growing outward | WHITE_ANOMALY, then GREEN_MOLD, "confirmed" | Both rules, the transition |
| S7 | Mushrooms: from day 8, pins (small bright discs with a shadow crescent) grow into 3-5 cm caps; harvest at day 14 | PROBABLE_MUSHROOM, no alarm; harvest gives no flag | Mushroom cue (honest: synthetic pins prove only the logic) |
| S8 | Glare: static clipped spot; also a spot just below clip | No flags | Clip handling, growth requirement |
| S9 | Bad frames: green-tint first frame, LEDs off, corrupt file, duplicate, out-of-order name | Correct reject status; no state change | Gates, robustness |
| S10 | Camera shift by 2, 8 and 20 px | 20 px: GLOBAL_EVENT, then DEGRADED; 2 px: measure the rise in false alarms | Known limitation |

**What synthetic data can prove:** that the code does what this document says (unit-level and end-to-end). It also shows robustness to the disturbances **as modelled**, how delay depends on growth rate, and the sensitivity of the thresholds.

**What it cannot prove:**
- that real cobweb, real mycelium and real pins look like the painted ones;
- that the defaults are right for the real chamber;
- that real fog or real AWB behave like the models;
- any biological detection claim.

### 5.3 Real datasets

**Hugging Face Trichoderma set** (`01-sample-data/downloads/hf-trichoderma`, 291 JPG; oyster-mushroom bags; phone camera; no labels; no healthy class; no time series).
- **Can:**
  1. Check that the **green score** separates green mold from its own substrate. Downscale each image to about 640 px on its long side and re-encode at JPEG quality 12. Hand-label about 30-40 images with rough rectangles (green region / substrate region). Treat the substrate median in each image as the "baseline", compute GS per 16 px sub-cell, and report an ROC/AUC per sub-cell and the GS value at which green sub-cells are found. This is the only real-data check of `green.gs_on`.
  2. Supply real green textures and colours for synthetic scenario S6.
- **Cannot:**
  - growth rate (single time point);
  - false alarms on a healthy bed (no healthy images);
  - Agaricus casing/compost colours (the background is straw/sawdust in plastic bags);
  - our lighting, our camera or our AWB (phone images already processed);
  - anything about cobweb.

**Mendeley bag set** (jrbx34k77g v2; 761 images: 299 healthy, 147 single-infected, 315 mixed green/black; arriving later).
- **Can:**
  - an image-level green-rule test **with a healthy class**: share of healthy images with any green-active sub-cell, giving a false-positive rate on a real non-moldy substrate, and recall on green-infected images, using the same within-image substrate baseline;
  - a check that **black mold does not trigger** the green rule (it should not) and is not detected (state as a limitation).
- **Cannot:** growth, a top-down view, Agaricus casing, cobweb, or our optics. The bag plastic adds glare and reflections that our setup does not have.

**Real chamber (the only real validation of the full method).**
1. A **no-mold run** of at least 7 days, including casing, case run and the first pins, at 1 h cadence with the card in place. This gives the real noise floor (`nB`), real case-run excess curves, real fog frequency and **real false alarms per week**. Use it to set `e_on`, `rate_on`, `case_run_factor` and the mushroom parameters.
2. **Staged positives** (safe, no introduced pathogen): cotton-wool wisps teased thinner and wider each day to imitate cobweb spread at a known rate; green felt or printed green patches (several shades, including dark green) added or enlarged on a schedule. Measure delay and recall against the known schedule.
3. Do **not** introduce Trichoderma or Cladobotryum on purpose (contamination risk to the farm and the lab). Any natural contamination is a bonus case and must be logged with photos.

---

## 6. Honest limitations

1. **No thresholds from the literature.** No published RGB thresholds exist for green mold on compost or cobweb on mycelium (search-papers.md). Every default above is an engineering starting point. It must be retuned on real chamber images, and the report must say so.
2. **The white rule cannot tell cobweb from early Trichoderma, and cannot reliably tell either from fast patchy mycelium.** It detects "local white growth that is faster than the rest of the bed". It is labelled WHITE_ANOMALY, not "cobweb".
3. **Green appears late.** Following AHDB, Trichoderma shows green 3-5 days after its white stage. A green flag therefore confirms established sporulation. It is not early warning. Early warning depends on the weaker white rule.
4. **Mushroom vs mold separation is heuristic** (blob size plus a texture rise) and unproven. Cobweb on or among caps will be missed or mislabelled during fruiting.
5. **Partial lid fog** can imitate a white patch. The fog test has not been done.
6. **A top-down camera sees the surface only.** Mold under the casing, at bed edges outside the ROI, or under caps is invisible. Smell and temperature cues (AHDB) are out of scope.
7. **Resolution.** At 640 x 480 with a wide lens, a sub-cell is about 17 mm. Spots smaller than about 1-2 cm are averaged away until they grow. The standard lens covers only a small part of the bed (requirements 2.1).
8. **AWB/AE are still on in the firmware.** The card handles per-channel gains but not non-linear processing. Fixing the sensor settings in firmware remains strongly recommended (it is outside this laptop-only scope).
9. **Global mode** (no card) cannot see changes that cover most of the bed, and it is weaker against fog. The card is recommended.
10. **Advisory only.** There is no link to the controller, so detection produces a status and a recommendation, not an action. The farmer must still log casing and watering events, or the baseline and suppression logic degrade.
11. **Validation ceiling.** Synthetic data and the two public sets prove the pipeline and the green-colour cue. Only a real chamber time series, with staged positives, can support any claim about detection on the actual farm. Within the project deadline, real contamination may never occur.

---

## 7. Implementation sketch (for the build helper)

About 500-600 lines of Python plus tests. Dependencies: numpy, Pillow (or OpenCV) and PyYAML only.

| Module | Content | About |
|---|---|---|
| `config.py` | load YAML, defaults, validation | 80 |
| `ingest.py` | file discovery, name parsing, ordering, events.csv | 70 |
| `features.py` | linearise LUT, sub-cell reshape, mean/std/validity, texture | 60 |
| `reference.py` | card patches, gains, veil, tint; global offsets; quality gates; global-event check | 90 |
| `baseline.py` | collect, median, MAD, store/load | 50 |
| `detector.py` | log ratios, GS/E/dT, Theil-Sen, sub-cell hysteresis, mushroom clusters (scipy-free 4-connected labelling, or `scipy.ndimage.label` if allowed), cell areas and rates, state machines, system status | 160 |
| `outputs.py` | two CSV writers, annotated image (PIL ImageDraw), atomic status.json, state save | 100 |
| `mold_detect.py` | CLI (`--once`, `--watch`, `--replay`) | 40 |

Test first: start with small hand-built arrays (a 2 x 2-cell ROI) where every formula can be checked by hand. Then add the synthetic scenarios S0-S10 as end-to-end tests with metric assertions.
