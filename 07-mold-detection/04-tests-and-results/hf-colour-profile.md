# Colour profile of the HF Trichoderma set (for the 8x6 grid-cell RGB mold detector)

Data: `01-sample-data/downloads/hf-trichoderma`, 291 JPG phone photos (Apache-2.0), read-only, no labels, no healthy-bag class.
Code: `03-code/profile_hf/profile.py` (per-cell features) and `analyze.py` (rules, sweeps, plots). Run both with `03-code/.venv/bin/python -I`.
Raw numbers: `hf-profile-data/stats.json`, `cells.npz`, `cells.csv`, `cellfrac.npy`.

## 1. Method

- Each image: EXIF-transpose, resize to 640x480 (INTER_AREA; portrait phone photos are squashed to landscape, so cell shapes are distorted but the colour statistics are not), tile 8 columns x 6 rows (80x80 px cells).
- Per cell: mean R, G, B; chromaticity r=R/(R+G+B), g, b; G/(R+B) (called gdi below); saturation and value of the cell-mean colour (max/min of the mean RGB). No grayscale conversion anywhere.
- The set has no labels. "Mold" below is my visual judgement of the 15 sampled images, so detection rates are not accuracy figures. They only show how often a rule fires.

## 2. What the images show (15 viewed, spread over the sorted file list)

Photos are phone shots (1080x1920 up to 2304x4096, portrait) of oyster-mushroom substrate bags in a dim grow house. Each carries a small "siva" watermark at the bottom-left.

| File | Observed |
|---|---|
| IMG20230519140627_01.jpg | Hanging bag with a white oyster fruiting body, concrete wall, no mold seen. Warm-yellow light. |
| IMG20230519141152.jpg | White fruiting body, dark bokeh background, no mold. Dim, cool tint. |
| IMG20230519141250.jpg | Close-up, bag filled with grey-green to teal Trichoderma patches over straw. The heaviest mold in the sample. |
| IMG20230519141501.jpg | Fruiting body, red marker writing, blue-grey wall behind. No mold. |
| IMG20230519141529.jpg | Close-up with faint pale grey-blue-green mold streaks on the bag. Low saturation. |
| IMG20230519141725.jpg | Bag close-up with one dark teal-green patch under wet plastic. |
| IMG20230519141851.jpg | Dim shot with scattered dark green-grey specks over straw. |
| IMG20230519142108.jpg | Hanging bag with a small grey-green patch near the top. |
| IMG20230519142330.jpg | Tight close-up with a few tiny teal specks. |
| IMG20230519142557.jpg | White mycelium and fruiting bodies, black marker writing, no mold. |
| IMG20230519143034.jpg | Dark, blurry close-up of wet plastic and straw. Possibly some dark contaminant, no clear green. |
| IMG20230519172248.jpg | Wet plastic with condensation droplets and a black patch. No green. |
| IMG20230519172502.jpg | Dark wet bag with condensation and a teal pole edge. No green mold seen. |
| IMG20230519172644.jpg | Bag with blue-green raffia straps and dark/black contaminated areas. |
| IMG20230519172928.jpg | Straw-covered bag with black patches and a bright green grass leaf in the foreground. A strong green distractor. |

Summary of what matters for colour:
- Substrate is white, cream, tan and orange (straw), so r is the largest chromaticity in almost every cell.
- Trichoderma here is mostly dull grey-green to blue-teal, not saturated green. It is often only a few percent of a cell, mixed with orange straw and under glossy plastic.
- Lighting is dim, mixed and uneven (grow-house, phone flash or none). Exposure varies a lot between shots and some cells are near black.
- Many framings are tight close-ups of the bag. Others show wall, floor, straps or other bags.
- Green and teal distractors are common: yellow-green raffia ties, blue/teal ties, a green grass leaf, blue-grey walls. Black contaminants (not Trichoderma) also occur.
- Roughly 6 of the 15 viewed show visible green mold: 141250 and 141725 clearly, and 141529, 141851, 142108 and 142330 faintly or in small amounts.

## 3. Cell colour statistics (291 images x 48 cells = 13,968 cells)

| Feature | p1 | p5 | p25 | p50 | p75 | p95 | p99 |
|---|---|---|---|---|---|---|---|
| r | 0.290 | 0.325 | 0.352 | 0.369 | 0.386 | 0.416 | 0.447 |
| g | 0.304 | 0.319 | 0.331 | 0.335 | 0.340 | 0.352 | 0.368 |
| b | 0.218 | 0.245 | 0.278 | 0.296 | 0.313 | 0.343 | 0.381 |
| G/(R+B) | 0.436 | 0.469 | 0.494 | 0.503 | 0.514 | 0.544 | 0.583 |
| saturation | 0.016 | 0.042 | 0.126 | 0.203 | 0.282 | 0.412 | 0.503 |
| value | 0.039 | 0.103 | 0.264 | 0.404 | 0.541 | 0.720 | 0.804 |

- Image-mean RGB (the whole set) is about (103, 94, 83), a warm cast. Median image R/B = 1.25 (p5-p95: 1.09-1.38), median image G/(R+B) = 0.506 (0.493-0.520).
- 9.6% of cells have V < 0.15 (too dark to judge) and 0.2% have V > 0.85.
- Green dominance in cell means is weak. Even in the worst image (141250), cell-mean G/(R+B) peaks near 0.53 and g-r is below 0 in most cells. Mold shifts a cell mean by only 0.01-0.05 in g or G/(R+B).

Figures:
- `hf-fig1-cell-feature-hists.png`: feature histograms, flagged cells in red.
- `hf-fig2-chromaticity-scatter.png`: g vs saturation and the (r,g) plane.
- `hf-fig3-threshold-sweeps.png`: cell-fraction sweep and the WB/exposure sensitivity.
- `hf-fig4-lighting-wb.png`: flagged cells vs image brightness, and the per-image WB spread.
- `hf-fig5-rule-overlay.png`: the rule on 12 of the sampled images (yellow = mold pixels, magenta = flagged cells).

## 4. Segmentation rules tried

**Rule A, cell-mean only** (the simple version): gdi >= 0.56, saturation >= 0.10, g-r >= 0, V in [0.15, 0.85]. It fires on 44 cells in 23 images (7 images with >= 3 cells). It is very conservative. It misses the faint mold in the viewed set, because a cell mean washes out the green when only 10-30% of the pixels are mold.

**Rule B, pixel-gated per cell (recommended)**: a pixel counts as "mold-coloured" if all of these hold:
- chromaticity g-r > 0 (green beats red; substrate and straw are red/orange-dominant, so this rejects them by construction)
- hue 80-200 degrees (green through teal; the mold here is teal-leaning)
- saturation >= 0.10
- V in [0.15, 0.90]

A cell is flagged when >= 15% of its 80x80 pixels are mold-coloured. Per-pixel colour is still RGB-derived (chromaticity and hue), with no grayscale. It is transparent and easy to port to the cell-mean version later. Mean cell G/(R+B) of flagged cells is only 0.51-0.59, which is why Rule A struggles.

Results on all 291 images (raw RGB):

| Flagged cells per image | images | share |
|---|---|---|
| >= 1 | 128 | 44% |
| >= 2 | 94 | 32% |
| >= 3 | 61 | 21% |
| >= 6 | 26 | 9% |
| >= 9 | 5 | 2% |

These are rates of the rule firing, not prevalence. The set contains no healthy class and my visual check found false positives (below).

Flagged-cell properties (p5 / p25 / p50 / p75 / p95): V 0.175 / 0.28 / 0.37 / 0.47 / 0.61; saturation 0.054 / 0.087 / 0.135 / 0.186 / 0.305; g 0.337 / 0.341 / 0.346 / 0.352 / 0.370; G/(R+B) 0.507 / 0.517 / 0.529 / 0.544 / 0.588.

Visual check on the overlay figure:
- Correct: 141250 (10 cells), 141725 (patch found).
- Missed: 141529, 141851, 142108 and 142330. The mold is too pale, dim or sparse (low saturation or small area).
- False positives: green raffia and teal straps (172644, 172928), the green grass leaf (172928), the bottom-left watermark cell (flagged in 6.9% of images), and dark wet bags with a blue-green cast (172502 is the highest in the set at 12 cells, with no real green mold seen).

## 5. Robustness across lighting

Sweeps (images with >= 1 flagged cell, rule B otherwise unchanged):

| Min mold-pixel fraction per cell | 0.05 | 0.10 | 0.15 | 0.20 | 0.30 | 0.40 |
|---|---|---|---|---|---|---|
| images >= 1 cell | 224 | 171 | 128 | 97 | 44 | 24 |
| images >= 3 cells | 170 | 105 | 61 | 36 | 18 | 9 |

| Min saturation | 0.05 | 0.10 | 0.15 | 0.20 |
|---|---|---|---|---|
| images >= 1 cell | 183 | 128 | 73 | 42 |

Synthetic perturbations (applied to every image before the rule):

| Perturbation | Raw RGB: mean flagged cells | raw: images >= 3 | raw: mean Jaccard vs baseline | Gray-world first: mean flagged cells | gw: images >= 3 | gw: mean Jaccard |
|---|---|---|---|---|---|---|
| baseline | 1.46 | 61 | n/a | 1.58 | 63 | n/a |
| warm (R x1.10, B x0.90) | 0.84 | 38 | 0.25 | 1.60 | 62 | 0.81 |
| cool (R x0.90, B x1.10) | 5.64 | 175 | 0.16 | 1.58 | 67 | 0.81 |
| dark (x0.7) | 1.17 | 48 | 0.74 | 1.20 | 44 | 0.65 |
| bright (x1.3) | 1.50 | 59 | 0.81 | 1.58 | 65 | 0.73 |

By natural brightness (image mean V terciles, edges 0.37 and 0.44): mean flagged cells 1.44 (dark), 1.51 (mid), 1.43 (bright), and 23% / 21% / 20% of images have >= 3 cells. There is no strong brightness bias in the set itself.

Conclusions:
- Raw-RGB hue/chromaticity thresholds are fragile to white balance. A +-10% R/B shift changes counts by 2-4x and nearly erases the overlap. This matters because phone auto-WB varies between shots (median image R/B spread 1.09-1.38).
- Normalising each frame by gray-world gains (scale so mean R = mean G = mean B) before the rule removes most of that. A +-10% WB shift then changes mean flagged cells by under 2%, with Jaccard about 0.8 (median 1.0).
- Exposure matters less. x1.3 is near-neutral, but dark (x0.7) loses about 25% of detections (mid-to-dark pixels fall below V 0.15 or lose saturation).
- Caveat on gray-world: it assumes the scene averages to grey. A frame that is mostly mold or mostly orange straw will be over-corrected. With a fixed enclosure and lighting on the real rig, use a one-off white-card or white-balance reference instead and keep gray-world only as a fallback.

## 6. Recommended starting thresholds

All applied after white-balance normalisation (gray-world as a fallback, white-card preferred on the rig).

| Parameter | Start | Range to tune | Basis |
|---|---|---|---|
| Green dominance, pixel level | g-r > 0, hue 80-200 degrees, S >= 0.10 | S 0.08-0.15; hue lower edge 75-90 (raise it to reject yellow-green ties) | Rule B above; S 0.15+ halves detections, S 0.05 adds 40% |
| Green dominance, cell-mean (simple version) | G/(R+B) >= 0.54 and g >= 0.345 and g-r >= 0 | gdi 0.52-0.58, g 0.34-0.36 | Cell baseline is 0.50 (p5-p95 0.47-0.54); flagged cells sit at 0.51-0.59 (median 0.53). Expect misses of faint mold. |
| Minimum affected fraction, per cell | >= 15% of cell pixels mold-coloured | 0.10-0.30 | Sweep table. 0.05 fires on 77% of images, 0.30 on 15%. |
| Minimum affected cells, per image | >= 3 of 48 cells (6%) | 2-6 | 61 images fire at 3, 26 at 6. Single-cell hits are mostly ties, leaves and watermark noise. |
| Valid brightness, per cell (V = max(R,G,B)/255) | 0.15-0.85 (pixel level 0.15-0.90) | low edge 0.10-0.20, high edge 0.80-0.90 | 9.6% of cells are below 0.15 (treat as "unknown", not "healthy"); flagged-cell V is 0.18-0.61 (p5-p95). |

Extra suggested guards (not tuned, no labels): mask the bottom-left watermark cell in this dataset, require persistence over several frames, and optionally ignore thin elongated vertical regions (raffia ties) and cells that are mostly blue (b > r).

## 7. Sources of error

- **White balance**: the largest effect measured. +-10% R/B swings counts by 2-4x without normalisation. Mold here is teal-grey, so a cool cast makes substrate look "green", and a warm cast hides mold.
- **Auto-exposure**: phone AE and HDR change brightness and saturation frame to frame. Dark frames lose saturation, and 10% of cells fall below V 0.15. Lock exposure and WB on the rig.
- **Shadows and glossy plastic**: shadow raises relative blue/green and lowers V (dark wet bags false-fire). Specular highlights on the bag plastic wash out colour in cells and fall outside the V range.
- **Mold appearance**: pale, grey, sparse mold (4 of the 6 mold images I viewed) has weak chromaticity shift, so thresholds high enough to reject distractors miss early growth. Mixed pixels inside a cell dilute cell-mean colour, which is why the pixel fraction is the better statistic.
- **Distractors**: green or teal ties, grass, painted or blue-grey walls, black contaminants and condensation.
- **Dataset limits**: no labels, no healthy class, a single site and one or few phones (not verified), so false-positive rates cannot be estimated. All thresholds are starting points to be re-tuned on labelled frames from the actual rig camera and lighting. Aspect-squashing to 640x480 and JPEG chroma subsampling add small errors.
