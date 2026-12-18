# Synthetic v3 (fresh CAM3 stream): data description and pre-registration

17 Dec 2026. Generator: `03-code/synth/scenarios_v3.py`, `generate_v3.py` (new, additive; v2/v2b code paths unchanged, checked by pinned digests in `03-code/tests/test_synth_v3.py` and the v2b digest test). Data: `synthetic-v3-data/` (git-ignored; regenerate with the command below; `manifest.csv` and `CAM*/card_rects.yaml` are tracked). Specified by `05-reports/diagnosis-cobweb-suppression.md` section 6. No detector was run on this data when the parameters were fixed.

    cd 03-code && .venv/bin/python -m synth.generate_v3 --scenario all --out ../04-tests-and-results/synthetic-v3-data --jobs 12

## Pre-registration record (fixed before the first detector run)

- Generator files (sha256 prefix): scenarios_v3.py `92c3237dbbfd2ddc`, generate_v3.py `a3f8799ed0fb984e`, effects.py `f639c64e192c1ae2`, bed.py `1b28bca799db3521`, card.py `74466f42ee38fbc4`, generate_v2.py `a7bee9a6a3910abc` (hashes of the files as generated; scenarios_v3.py hash is the one at the time of this README).
- Detector under test: frozen molddet2, config hash is to be recorded by whoever runs evaluate2 (current `molddet2/defaults.yaml` `69c190896048a232`, `configs/v2.yaml` `47211c5c4fbb6a99`; the diagnosis requires the config tuned on CAM1 only). This README does not verify that those files are the frozen config.
- Run once; report whatever comes out. Seeds below. Scenario list: `synthetic-v3-data/manifest.csv` (69 scenarios, columns give seed, frames, set, watering model, light variant, edge, ground, rim, speed, position).

## Streams, seeds, sizes

| Stream | Bed + frame-noise seed | Disturbance timeline seed | Light phase seed | Card (white rect) | Scenarios |
|---|---|---|---|---|---|
| CAM3 | 303 | [777, 2] | [555, 2] | (251,418,275,466) | 65, full matrix |
| CAM4 | 404 | [777, 3] | [555, 3] | (247,412,271,460) | 2 (no-mold) |
| CAM5 | 505 | [777, 4] | [555, 4] | (252,422,276,470) | 2 (no-mold) |

Seeds 101/202 (v2b) and 0 (v2) are not reused. Frames: 1 per hour, 640 x 480 JPEG (ESP32 quality), 1 px = 1.0625 mm, 1 px2 = 1.129 mm2. No-mold, cobweb and white-control runs are 408 frames (17 days). Green runs: 216 frames (10 mm/day, 9 days) or 312 frames (3 mm/day, 13 days), event from day 3. Total 25,272 frames (sum of `n_frames` in `manifest.csv`; corrected from "about 24,000", review M1), roughly 1 GB.

## Scenarios

1. **No-mold, three independent beds.** `nomold_A_17d` on CAM3, CAM4, CAM5: model A (v2/v2b watering, fog and AE timeline model, independent draw per camera) with the old light. Independent camera-weeks for the false-alarm bound are these three runs (51 bed-days). `nomold_B_17d` on each camera repeats the same bed with model B (below): a sensitivity run, NOT independent of the A run on that bed. CAM3 also has `nomold_card_17d` (healthy), `nomold_card_dirty_17d`, `nomold_card_shadow_17d`, `nomold_card_removed_17d` (v2b card faults, model A) and three contrast runs: `nomold_C` (B + moderate 1.4x light), `nomold_D` (B + old light), `nomold_E` (A + gentle light).
2. **Disturbance models.** A: v2b model (watering every 2nd day, red darkening 14-22 %, decay 8-14 h, fog on 70 % of days, 4 AE steps). B: watering daily, red darkening 5-12 % (depth 0.09-0.22), decay 10-18 h (longer drying), same fog and AE draws as A. Light: old = v2 (amplitude 0.08 per day, drift -0.0004/h, colour term); gentle = amplitude 0.05, no drift, 1.11x per-day max/min (AE-locked LED chamber); moderate = amplitude 0.17, no drift, 1.41x. Parameters were chosen by reasoning (a 5-12 % darkening after a light daily watering; an LED chamber with locked exposure), not from detector output.
3. **Green** (`green_peat|mycelium|teal_<3|10>mm_<centre|edge|corner>`): 18 runs, event from day 3, 10 mushroom pins appearing while it grows, card healthy, model A. Two `_wB` repeats (peat, 3 and 10 mm/day, centre; model B + gentle light) test "no green activation on wet casing".
4. **Cobweb in the cropping phase** (`cobweb_<bare|myc>_<soft|sharp>_<5|10|20|40>mm_<centre|edge|corner>`): start day 10-14 (drawn per scenario, in the manifest), radial speeds 5, 10, 20, 40 mm/day, on bare casing (patches kept 170 px away) and on mycelium-covered casing (patch r0 95 px under it). 24 soft-edge runs (SOFT: smoothstep halo, rim 5-15 mm drawn per scenario, irregular outline from the shape and fibre fields). 4 sharp-edge contrast runs (old 3 px edge; bare and mycelium, 5 and 20 mm/day, centre). 3 `_wB` repeats (bare, soft, 5/10/40 mm/day, centre, model B + gentle light). `cobweb_bare_soft_10mm_centre_capcover`: six caps under the cobweb. Backdrop is the v2 no-mold run (12 caps from day 8, fruiting whitening, mycelium patches), casing event at frame 0, pinning event logged at the first cap.
5. **White negative controls** (CAM3, model A): `white_breakthrough` (6 fast mycelium patches), `white_fruiting` (whitening up to 0.9 from day 6), `white_pinclumps` (3 clumps of 5 touching caps with stipes), `white_harvest` (14 caps picked at frame 360, `harvest` event in events.csv).

## Files per scenario folder

Frames `CAMn_YYYYMMDD_HHMMSS.jpg`, `ground_truth.json` (event, `area_mm2_per_frame`, onset frames at 300/600/1200 mm2, per-frame cell fractions, disturbance schedule), `masks.npz` (sub-cell coverage, per-cell mm2, total mm2), `scenario_config.json` (includes the `v3` label block), `events.csv` (start, casing, pinning, [harvest], watering; no mold truth), `events_no_casing.csv`, `card_rects.yaml`, `card_truth.json`, `mushroom_truth.json`. Per camera: `synthetic-v3-data/<CAM>/card_rects.yaml`. Same layout as v2b so `evaluate2.py` can read it with `--cams CAM3` etc. (evaluate2 was not edited and its handling of CAM3-5 has not been tested here).

Ground truth: the mold or cobweb mask is `alpha > 0.5`; for soft cobweb that is the half-opacity contour, so the rim extends beyond the truth area (the visible halo is larger than the truth by about half the rim). Mushroom area is separate and does not enter the mold truth.

## Pre-registered metrics and pass criteria (copied from the diagnosis, section 6, "proposed")

- No-mold: alarm episodes (expect 0) with the exact Poisson bound over the independent camera-weeks; WATCH episodes per week (white policy noise).
- Healthy runs: DEGRADED <= 5 % of frames; paused (watering) frames <= the generator's physical time above 5 % darkening + 2 h per watering; REJECT_FOG > 0 on fog frames; re-anchors attributable to fog = 0.
- Green: recall not worse than v2b (8/8 per camera) and median delay below the v2b 19 h; no green activation on wet casing (scenario 2b).
- Cobweb: WATCH recall by speed (delay curve against speed as design 5.3 asks), PROBABLE_MUSHROOM on halo-rendered cobweb = 0, cobweb never raises an alarm under the WATCH-only policy.
- Report the white-evaluable share (OK frames with a rolling reference and both growth windows) per run, as a standing metric.

## Honest limits

- Everything is rendered by this generator: no real cobweb, fog, watering, lighting or camera. The suppression and lighting numbers need a real 17-day no-mold cycle with every watering logged; cobweb needs real images (the project has none).
- Differences from the diagnosis text: three beds are three cameras (CAM3-5) with their own card positions, not three beds under one camera; only CAM3 has the mold matrix. "Dirty-card and card-removed" runs exist once, on CAM3. Green uses 3 and 10 mm/day only (as v2b), start day 3 rather than day 1 so a mature reference exists.
- The old light's per-day swing (1.17x) is not larger than the 1.4x moderate variant; the old model is "harsh" through its -0.0004/h drift (about 16 % over 17 days, about 1.4x total max/min) and colour term. The gentle variant removes drift, not just swing.
- Model B's darkening range is the red channel only; green and blue channels darken slightly less, as in v2.
- The three beds share one procedural generator and noise model, so they are independent in seeds, not in the sense of different physical beds; the Poisson bound over 51 bed-days is optimistic about independence.
- White controls: pin clumps are discs with a simple stipe, harvest just removes the caps (no soil disturbance); these are crude confounders.
- The cobweb halo is a design choice (rim 5-15 mm, smoothstep); the real appearance is unknown, so soft-vs-sharp results bracket, not predict, real behaviour.
- Cap overlap is ignored in `mushroom_truth.json` area.
