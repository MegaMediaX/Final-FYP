# synth - synthetic mushroom-bed time-lapse generator

Procedural 640x480 top-down bed images (compost, casing soil, white mycelium, mushroom caps)
turned into time-lapse sequences with known mold ground truth, for testing a grid-cell
growth-rate detector.

## Use
```
cd 03-code && source .venv/bin/activate     # pip install -r requirements.txt
python -m synth.generate --scenario list
python -m synth.generate --scenario green_fast --out /tmp/gf --seed 1 [--format png] [--frames N]
python -m synth.generate --scenario all --out ../04-tests-and-results/synthetic --seed 0
pytest tests
```
Deterministic: same scenario + seed + frame count gives byte-identical output.

## Scenarios
clean_baseline, green_slow, green_fast, cobweb, lighting_drift_only (must NOT trigger),
fog_only, watering_only, mushroom_growth_only, mixed. Edit `synth/scenarios.py` to add more.

## Output per scenario
- `frame_0000.jpg ...`
- `ground_truth.json`: `grid` (8 cols x 6 rows, 80 px cells), per frame `mold_present` (6x8 bool),
  `area_fraction` (6x8, fraction of cell covered by mold), `any_mold`, `total_area_fraction`;
  `events` list (type, start frame, centre px, growth_rate px/frame, per-frame radius).
  A cell is "present" when its mold area fraction >= `grid.present_threshold` (0.003).
- `scenario_config.json`: resolved config incl. seed.

## Mold model
- green (Trichoderma): starts whitish for `whitish_frames`, then ramps to green (rim stays paler); radius grows linearly.
- cobweb: fast-growing translucent fibrous white patch centred on a mycelium patch.
- Truth mask = mold alpha > 0.5, independent of lighting/fog/watering/noise (applied afterwards).

## v2 generator (design-v2 section 8.2)
`synth/camera.py` (ESP32 JPEG emulation), `synth/scenarios_v2.py`, `synth/generate_v2.py`; evaluation in `evaluate2.py`.
```
python -m synth.generate_v2 --scenario list
python -m synth.generate_v2 --scenario all --cams CAM1,CAM2 --out ../04-tests-and-results/synthetic-v2-data --jobs 4
```
Description, seeds and limits: `04-tests-and-results/synthetic-v2-README.md`. v1 scenarios above are unchanged
(only addition to v1 code: a `teal` branch in `effects.py`).
