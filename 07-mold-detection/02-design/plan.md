# Mold detection: plan (draft for Marven's approval)
Inputs: 00-requirements/requirements.md, 01-sample-data/samples.md.

## What the docs fix
RGB grid cells with sub-cells, no grayscale, no CNN, runs on the laptop, growth rate per cell over time is the primary method, baseline resets at casing, results logged. Camera: ESP32-CAM OV2640, 640x480 JPEG, photos reach the laptop through save_photos.py / live_view.py. Mold targets: Trichoderma (green on brown) and cobweb (white on white mycelium, colour alone cannot separate it).

## Pipeline (laptop, Python, no hardware needed)
1. Ingest JPEGs from the save_photos.py output folder (timestamp from filename or file time).
2. Grid: 640x480 -> cells (proposal 8x6, each with 4x4 sub-cells). Per-cell mean R, G, B and simple ratios (G/(R+B), brightness).
3. Baseline per cell, reset at casing.
4. Rate of change per cell over time. Flag a cell when its rate and absolute shift both pass thresholds for N consecutive captures. Cobweb: flag on fast growth of bright area, not on colour.
5. Output: CSV log, annotated image with flagged cells, a status flag the controller could read later.
6. Config file for all thresholds (nothing hard-coded).

## Phases and helpers (only what the job needs)
| Phase | Work | Helpers |
|---|---|---|
| 1 Design | Algorithm and thresholds, failure modes (lighting drift, fog, shadows) | 1 Opus |
| 2 Build | Pipeline, config, CLI, unit tests (TDD) | 2 Sonnet |
| 3 Test data | Synthetic image generator (paint mold-like growth over time), optional public dataset search | 1 Sonnet, up to ~10 Haiku for batch runs |
| 4 Validate | Run on synthetic and any real photos, metrics, false-alarm study, code review | 1 Opus reviewer, 1 Sonnet |
| 5 Report | Write-up for the FYP report | 1 Sonnet |
Total about 2 Opus, 5 Sonnet, ~10 Haiku. Well under the cap.

## Hard limit
No real mold or mushroom-bed photo exists in the files, and the CAM test frames are blurred or green. Results from synthetic or public images prove the pipeline, not the real chamber. Real validation needs the camera running over a bed (Ameer's hardware).
