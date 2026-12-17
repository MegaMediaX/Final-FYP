# Synthetic data v2b: reference card, casing/pinning events, mushrooms in mold runs

Status: 17 Dec 2026. Answers code-review-v2.md H1 (no card in the synthetic data), H2 (no casing event) and the
mushroom-split gap. Data: `04-tests-and-results/synthetic-v2b-data/` (git-ignored, 277 MB, 6,432 frames).
Code: `03-code/synth/{card,scenarios_v2b,generate_v2b}.py`, tests `03-code/tests/test_synth_v2b.py` (16 tests).
Rung 1 of the claims ladder: it exercises logic, it is not real mold or a real false-alarm rate.

## What changed in existing code (additive, defaults unchanged)
- `synth/effects.py`: `apply_globals(..., overlay=None)`; the overlay paints the card after the lighting step.
- `synth/generate_v2.py`: `generate_v2(..., cfg=None)`, an optional card overlay in `render_v2`, optional `log_events` rows in
  `events.csv`. A pinned test shows an existing v2 scenario is byte-identical (frames, ground truth, events) to before.
- `scenarios_v2.py`, `bed.py`, `camera.py`, `molddet2/`, `evaluate2.py`: untouched. `synthetic-v2-data` not touched or reused.

## Card
Board 72 x 64 px at bed level in grid cell `r5c3` (bottom, central width), a light-grey patch (24 x 48) and a black patch
(24 x 48), 12 px apart. Fixed rectangles in every frame; CAM2 is shifted by (-6, -6) px.

| | CAM1 | CAM2 |
|---|---|---|
| white_rect | [254, 416, 278, 464] | [248, 410, 272, 458] |
| black_rect | [290, 416, 314, 464] | [284, 410, 308, 458] |

Rendering: it gets the same lighting gain and colour-temperature cycle, white-balance wander and AE steps as the bed, then
fog veil, blur, sensor noise and JPEG. It is not darkened by watering (kept dry). Albedos (encoded, unit gain): white 0.66
(about 168/255, in the design's 160-180 plan), black 0.16, border 0.34, plus a fixed +-1.2 % matte texture.
`card_rects.yaml` (per scenario folder and per camera at `CAMn/card_rects.yaml`) is a config overlay with the molddet2 key names:
`grid.exclude_cells: [r5c3]`, `card.mode: card`, `card.white_rect`, `card.black_rect`; it loads with `molddet2.config.load_config`
(tested). Not set: `white2_rect`/`black2_rect`, `card.ae_locked` (the synthetic camera has auto exposure and WB, so keep it false).

## Events
`events.csv` per run: `start` and `casing` at the first frame, `pinning` at the first visible cap (runs that have caps), and
the `watering` rows as in v2. `events_no_casing.csv`: `start` and `watering` only, the casing-missing path (stage `unknown`,
no pinning, so no mushroom split); point `input.events_file` at it. Rows are not in time order; the loader sorts them.

## Scenarios (hourly, 640 x 480; disturbance model as in v2)
| Scenario | Frames | Contents |
|---|---|---|
| `nomold_card_17d` | 408 | v2 no-mold run, healthy card, 12 pins days 8-14 |
| `nomold_card_dirty_17d` | 408 | card yellows (blue -10 %, green -2 %) and gets brown blotches over 72 h from frame 144, stays dirty |
| `nomold_card_shadow_17d` | 408 | left half of the white patch shadowed by 45 %: frames 106-111 (6 h) and 248-277 (30 h) |
| `nomold_card_removed_17d` | 408 | card absent frames 198-227 (30 h): bare bed in its place |
| `moldmush_{green_peat,green_mycelium,cobweb}_{3,10}mm_{centre,edge}` x 12 | 168 (3 mm/day), 96 (10 mm/day) | the v2 mold run of that name (start frame 24, r0 8 px) plus 10 mushroom pins appearing during growth (days 2-5 at 3 mm/day, days 1-3 at 10 mm/day), healthy card |

1 mm/day, `teal_peat` and `corner` runs are not regenerated (long or redundant); add them in `scenarios_v2b.py` if needed.
Truth per folder: `ground_truth.json` (same format and meaning as v2: mold only, caps and card never count),
`masks.npz`, `card_truth.json` (rectangles, faults, per-frame state `ok/dirty/shadow/removed` and severity),
`mushroom_truth.json` (cap centres, final radii, appearance frame, summed cap area per frame, overlap ignored).

## Seeds and sizes
Fresh seeds: **CAM1 = 101, CAM2 = 202** (v2 data used seed 0). Bed, cap positions and frame noise follow the seed; the
watering/fog/AE schedules and light parameters use the fixed v2 seeds `[777, cam]`, `[555, cam]`, so the disturbance timeline
equals the v2 one (not new). The card texture seed is fixed `[909, cam]`. Deterministic (tested).
Sizes: CAM1 133 MB, CAM2 145 MB, 16 scenario folders x 2 cameras, 6,432 JPEGs. Regenerate (about 70 s with 6 jobs):
```
cd 03-code && source .venv/bin/activate
python -m synth.generate_v2b --scenario all --cams CAM1,CAM2 --out ../04-tests-and-results/synthetic-v2b-data --jobs 6
```
Use: `python -m molddet2.run --config <frozen.yaml> --config card_rects.yaml` style overlays depend on how run.py merges
configs; `load_config` takes one file, so merge the fragment into the frozen YAML.

## Checked, with molddet2.card (read only)
Card health on the delivered files, first frame as installation: `nomold_card_17d` 39 of 408 frames fail (all `uniformity`, fog
frames, about 10 %; CAM2 38 plus 1 contrast). Dirty run: 271 fail (the 264 frames after the fault start plus fog). Shadow: 75
(36 more than clean). Removed: 62, of which 30 fail `contrast`. The chroma-drift check did not fire in these runs even
though the dirty card is yellowed, because the injected loss is small next to the white-balance wander (review H5).

## Honest limits
- No real mold, no real card photo. Synthetic mold is a painted disc; the card is flat patches with fixed albedos.
- Card response is applied in encoded space like the rest of the generator (gain multiplies encoded values); a real
  camera multiplies in linear light, so the card's linear level moves more than here (gain^2.2). The ratio of card to bed
  stays consistent, which is what card units need.
- The JPEG mapping (QS 12 to libjpeg 80, 4:2:2) is an assumption inherited from v2, not measured on a real CAM file.
- Card rectangles, albedos, shadow and dirt models are invented to be plausible; real condensation, splashes and glare are not modelled.
- Mushrooms are matte discs with a drop shadow; no stipes, clustering, veils or flushes, and the pinning event is written
  exactly at the first cap, which a farmer would only approximate.
- Disturbance timeline is the v2 one; the same fog and watering hours recur for a camera across scenarios.
- Mold truth is the event alpha > 0.5, as in v2; mushroom overlap on mold is not subtracted from it.
