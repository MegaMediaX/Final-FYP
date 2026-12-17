# HF Trichoderma photos: v2 green rule check

**The labels are AI-made.** They come from an AI labelling pass, then AI rechecks and spot checks (`hf-labels/labels-clean-summary.md`). No human expert verified them. Rates below measure agreement with those labels, not with the truth, and a disagreement can be a label error.

## What was run

- Green rule of design v2 (per-pixel Rule B, s_min 0.1, hue 80-200 deg, V 0.15-0.9); a sub-cell (16 px) is active at F_G >= 0.15.
- An image fires when a 4-connected set of active sub-cells has area >= A_min (600 mm2). Area is the detector's rule: sum over the region dilated by one sub-cell of F_G x a(s), a(s) = 289 mm2 from the default ground width (680 mm), which is a guess. The photos have no known scale, so this is only a size filter of about 3 fully green sub-cells.
- Single photos: no reference card (gray-world normalisation, as in the detector's no-card path), no casing reference, no time series. The newness test and state machine are not exercised here (growth is not part of the green rule).
- Defaults only; nothing was tuned on these photos. The sensitivity table is for information.
- Selection: `keep=True` representatives of `labels-clean.csv` (one per duplicate group), colour_class green or none. Excluded rows, dark_ambiguous and black rows are left out.

## Firing rate per class (independent representatives)

| class (final label) | n | fired | rate | exact 95 % CI |
|---|---|---|---|---|
| green (green mold) | 11 | 10 | 0.91 | 0.59 - 1.00 |
| none (no mold) | 16 | 9 | 0.56 | 0.30 - 0.80 |

Any single active sub-cell (no size filter):

| class (final label) | n | fired | rate | exact 95 % CI |
|---|---|---|---|---|
| green (green mold) | 11 | 11 | 1.00 | 0.72 - 1.00 |
| none (no mold) | 16 | 15 | 0.94 | 0.70 - 1.00 |

## Same rule on every labelled photo (duplicates included)

Many photos are near-duplicates of each other (dup groups), so these counts are NOT independent and the intervals are too narrow. Shown only to see whether the representatives are typical.

| class (final label) | n | fired | rate | exact 95 % CI |
|---|---|---|---|---|
| green (green mold) | 143 | 127 | 0.89 | 0.82 - 0.93 |
| none (no mold) | 80 | 51 | 0.64 | 0.52 - 0.74 |

## Sensitivity (fired / n among the representatives)

| s_min | f_G | green: fired / n | none: fired / n |
|---|---|---|---|
| 0.1 (default) | 0.15 | 10 / 11 | 9 / 16 |
| 0.08 | 0.15 | 11 / 11 | 12 / 16 |
| 0.15 | 0.15 | 5 / 11 | 8 / 16 |
| 0.1 | 0.1 | 11 / 11 | 11 / 16 |
| 0.1 | 0.3 | 10 / 11 | 8 / 16 |

## Reading the result

- Green photos: 10 of 11 fired; no-mold photos: 9 of 16 fired.
- **The green rule alone is not specific on these photos**: it fires on a large share of the no-mold ones, so a single-photo green test cannot separate mold from no mold here. v2 does not alarm on colour alone: it also needs the casing-newness test (a sub-cell that was already green at casing never counts), which single photos cannot supply; growth is not required for green. Possible causes (not checked here): green-tinted light or backgrounds, wet substrate, grey-blue condensation. No threshold was changed because of this.
- No-mold photos that fired (file: label note):
  - IMG20230519141502.jpg: healthy mushrooms; pink marker writing
  - IMG20230519141600.jpg: white mycelium with small pins; no tint
  - IMG20230519142445.jpg: clean white mycelium
  - IMG20230519142501.jpg: white mycelium and mushrooms
  - IMG20230519142700.jpg: White mycelium with yellow exudate and ink writing
  - IMG20230519142838.jpg: Clean white mycelium with mushrooms
  - IMG20230519172215.jpg: white mycelium and pins; grey-blue is condensation
  - IMG20230519172350.jpg: oyster mushrooms on bag
  - IMG20230519172403.jpg: healthy bag with mushrooms; brown patch is wet substrate
- Green photos that did not fire: IMG20230519143023.jpg.
- Few independent photos, so the intervals are wide; no claim beyond the rates above is supported.
- Not tested: timing, growth, lighting changes, false-alarm rate on a real bed over weeks (needs the live camera).
