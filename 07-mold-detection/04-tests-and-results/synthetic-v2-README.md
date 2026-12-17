# Synthetic data v2 and evaluation harness

Status: 17 Dec 2026. Implements `02-design/design-v2.md` section 8.2 (synthetic data) and the synthetic part of 8.4
(tune/test, exact intervals). Code: `03-code/synth/{camera,scenarios_v2,generate_v2}.py`, `03-code/evaluate2.py`;
tests: `03-code/tests/test_synth_v2.py`, `test_evaluate2.py` (146 tests pass in total, v1 tests untouched).
This is **rung 1** of the claims ladder (8.1): it checks logic, not real mold or real false-alarm rates.

## What v1 code changed
Nothing existing. Added: `synth/camera.py`, `scenarios_v2.py`, `generate_v2.py`, one `teal` branch in `synth/effects.py`
(reached only by the new `teal` event type). The nine v1 scenarios generate byte-identical output; their tests pass.

## Frames: ESP32-CAM JPEG emulation
Firmware `00-inbox-raw/extracted/Fyp-balamand/camerascode/camerascode_camera/camerascode_camera.ino`:
`jpeg_quality = 12`, `FRAMESIZE_VGA` (640 x 480). On the esp32-camera driver that is the OV2640 QS value, scale 0-63,
**lower = better**. PIL/libjpeg use 1-95, higher = better, so v1's "PIL quality 12" was far harsher than the camera.

Mapping chosen (**an assumption; no real CAM JPEG exists yet, so it is not measured**):
- Table scale = QS x 3.33 % of the standard Annex K table, using libjpeg's own rounding. QS 12 -> 40 % -> equivalent to
  **libjpeg quality 80** (PIL `quality=80`). QS 63 would be about libjpeg 24.
- Chroma 4:2:2 (PIL `subsampling=1`).
- Encoded with PIL `qtables=` and `subsampling=`, so the files carry those tables in their DQT and SOF0 headers.
- Replacement path: `synth.camera.tables_from_jpeg(real_cam1.jpg)` returns the real tables and sampling; pass them as
  `qtables=`/`subsampling=` (`generate_v2(..., qtables=..., subsampling=...)`), and regenerate. Until then, treat
  compression results as "about right", not "validated". If the real tables turn out much coarser, re-run.
- Test: the QS 12 files have a mean luma table value under half the base table and a PSNR several dB above PIL q12.

## Scenarios (all hourly, 640 x 480, 1 px = 1.0625 mm, i.e. 680 mm across the frame)
| Scenario | Frames | Contents |
|---|---|---|
| `nomold_17d` | 408 (17 days) | No mold. Whole-bed mycelium whitening (days 1-8, up to 50 % toward white, patchy), 4 growing mycelium patches, 12 mushroom pins appearing days 8-14 and growing to caps, lighting gain/colour-temperature cycle plus slow drift, per-channel white-balance wander (AR(1), ~3 % sigma), 4 short exposure (AE) steps of 6-10 %, watering every 2nd day (8-14 h decay), fog on ~70 % of days (3-5 h) plus one 10 h event |
| `mold_<substrate>_<v>mm_<pos>` x 36 | 336 / 168 / 96 for 1 / 3 / 10 mm/day | One mold event starting at frame 24, initial radius 8 px (8.5 mm, 240 mm2), radial growth v mm/day, same disturbance model as the 17-day run |

Substrates: `green_peat` (green, whitish for 12 h then green over 24 h, on bare casing; mycelium patches kept 170 px away),
`green_mycelium` (same, on a forced 95 px mycelium patch), `teal_peat` (teal, no whitish stage, on bare casing),
`cobweb` (translucent fibrous white on a forced 30 px mycelium patch). Speeds 1, 3, 10 mm/day. Positions in grid cell
(row 2, col 4): `centre` (360, 200), `edge` (400, 200, the boundary between two cells), `corner` (400, 240, four cells).
80 px = 5 sub-cells of 16 px, so the edge and corner starts also sit on sub-cell boundaries.
True area reaches 600 mm2 (a design `A_min`) 14-19 h after event start at 10 mm/day, 2.0-2.6 days at 3 mm/day and
5.8-7.8 days at 1 mm/day (the range is the start position and the bed's random rim shape); the 1 mm/day runs are long enough for a growth window but the white rule is *expected* to miss them
(`dA/dt` = 2 pi r v is about 100 mm2/day against `g_on` = 400).

## Two cameras
`CAM1` and `CAM2`: different bed realisation (rng stream), different frame-noise stream, sensor noise sigma 0.012 vs 0.016,
different lighting phase and amplitude, and different disturbance times (watering, fog, AE steps). Same scenario schedule
(event start, speed, position). Files are named `CAMn_YYYYMMDD_HHMMSS.jpg` from 2026-03-01 00:00 UTC, so
`input.cameras` and `filename_regex` of the v1/v2 configs match without index mode. Design intent: tune on CAM1, freeze the
config (hash), test on CAM2 (`evaluate2.py --frozen-hash`).

## Ground truth
Per scenario folder: `ground_truth.json` (v1 fields kept, plus `version: 2`, timestamps, `mm_per_px`, per-frame
`area_mm2`, per-event `area_mm2_per_frame` and `onset_frame` = first frame whose true area reaches 300 / 600 / 1200 mm2),
`masks.npz` (`subcell_coverage` float16 (T, 30, 40) = mold fraction of every 16 px sub-cell, `cell_area_mm2` (T, 6, 8),
`area_mm2` (T,)), `scenario_config.json`, and `events.csv` (operator log: `start` and every `watering`; never mold).
Truth mask = event alpha > 0.5 before any global effect, so it is independent of lighting, fog and noise.
Area uses 1.1289 mm2/px; the region mask is not the same as what the detector sees (the whitish rim, JPEG, fog).

## Seeds and reproduction
`--seed 0` for the delivered set (rng streams `[seed, 100 + camera]` for bed/events, `[seed, 1000 + frame, camera]` per frame;
disturbance schedules use fixed seeds `[777, cam]`, `[555, cam]`). Same inputs give byte-identical files (tested).
```
cd 03-code
python -m synth.generate_v2 --scenario all --cams CAM1,CAM2 --out ../04-tests-and-results/synthetic-v2-data --seed 0 --jobs 4   # ~4 min
python evaluate2.py --config <frozen.yaml> --frozen-hash <sha256>        # needs molddet2; writes synthetic-v2-evaluation.md
python evaluate2.py --reuse --config <frozen.yaml> ...                    # score existing outputs only
```
`evaluate2.py` runs `python -m molddet2.run --config CFG --frames DATA/<CAM>/<scenario> --out RUNS/<CAM>/<scenario>` and
reads `RUNS/.../log/<CAM>_frames.csv` (`timestamp,file,frame_status,system_status`). It exits with a clear message while
`molddet2` is not importable. `--engine molddet` scores the v1 engine on the same data.

## Metrics
- Detection: per event, k/n with exact two-sided Clopper-Pearson 95 % interval and one-sided 95 % lower bound, per
  substrate x speed, per speed, per start position, overall. Events whose true area never reaches `A_min` are excluded
  and counted.
- Delay: hours from the first frame with true area >= `A_min` (default 600; 300 / 1200 selectable) to the first alarm
  episode on or after the event start; negative = alarm before the area level. Median, quartiles, range, and the spread over
  start positions (grid-position independence).
- False alarms: alarm episodes (runs of identical `ALARM_*` status) on `nomold_17d` and, for mold runs, before the event
  starts; per camera-week with exact Poisson two-sided interval and one-sided 95 % upper bound (0 events on 2.43 weeks gives 1.23).
- CAM1 (tune) and CAM2 (test) are reported separately, never pooled. Config SHA-256 is printed.
- v1 vs v2 on the original nine scenarios (`04-tests-and-results/synthetic`), same episode rules.

## Size (not tracked in git)
Frames go to `04-tests-and-results/synthetic-v2-data/` (a `.gitignore` there ignores everything). Delivered set, seed 0:
CAM1 317 MB, CAM2 344 MB (37 sequences x 2, ~7,600 JPEGs per camera of about 45 kB; `nomold_17d` 17-19 MB each). Engine outputs
go to `synthetic-v2-run/` (also untracked). Only this README and the generated evaluation `.md` files belong in the repo.

## Honest limits
- Synthetic, by the designer: separability is set by the colours, alphas and noise chosen here. Per design 8.2 item 5 it must
  not be used to tune the five parameters, and the recall numbers are not real-world recall.
- The JPEG quality mapping and 4:2:2 sampling are assumptions (above). Sensor noise is a plausible sigma, not a measurement
  (design 8.2 item 2 needs ~30 real static frames).
- Mold is a clean disc with a smooth noisy rim; real Trichoderma and cobweb are ragged, fibrous, partly transparent and
  have no sharp truth boundary. Cobweb here is a translucent white patch on a pinned mycelium patch; contrast of cobweb on
  *fully* colonised casing (the hard case, 8.5) is not exercised, and green-on-mycelium sits on a patchy, not uniform, white patch.
- Mold events do not co-occur with mushroom pins in the short runs (mushrooms appear only in `nomold_17d`), so the mushroom
  vs white-anomaly split (design 5.4) is only tested for false alarms, never for a cobweb among caps.
- No reference card, no card faults, no lid droplets, no cases where the AWB/AE is locked, no watering darkening that is uneven
  by substrate, no shadow over a patch (design S1/S3/card-fault variants are not generated). Watering/fog are global.
- The 17-day run has one realisation per camera; two cameras share the same rule-based disturbance model, so CAM2 is a weak
  test (design 8.4.2). Start positions are three points in one cell, not independent replicates; the intervals do not cover
  generalisation to other cells, beds or seeds. More seeds are cheap (`--seed N`) if narrower intervals are wanted.
- `events.csv` lists watering only; fog and AE steps are unlogged, as in a real chamber. Lid openings and harvests are not simulated.
- The camera timestamps are exact hourly; real frames will drop, jitter and arrive late.
- `evaluate2.py` scores system-level alarms. It does not yet score region overlap or area accuracy against `masks.npz`
  (the masks are there for that); the latch hides further false alarms until `ack`, so the false-alarm count is a floor.

## Baseline already produced: v1 engine on the v2 data
`synthetic-v2-evaluation-v1-baseline.md` = `python evaluate2.py --engine molddet --config configs/synthetic.yaml --no-v1-compare`
(v1 code, its synthetic-tuned config, seed 0). It exercises the harness end to end and shows what v2 must beat: on CAM1
`nomold_17d` 9 false-alarm episodes in 2.43 camera-weeks (3.7 per week, upper 95 % bound 6.5), 16 of 36 mold events
detected (teal 0/9, cobweb 0/9). The CAM1/CAM2 "tune/test" labels in that file are only the default roles; v1 was not tuned on these streams.
The molddet2 report (`synthetic-v2-evaluation.md`) does not exist yet because `molddet2` was not importable when this was written.
