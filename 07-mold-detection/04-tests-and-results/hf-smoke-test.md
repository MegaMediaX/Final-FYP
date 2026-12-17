# HF Trichoderma smoke test of molddet

Data: 291 phone photos in `01-sample-data/downloads/hf-trichoderma` (read only, no labels, no healthy class, single time point). Script: `03-code/smoke_hf.py`. Config: design defaults (the colour-profile helper's thresholds are for a different, pixel-gated absolute rule; its hint to normalise by a within-image reference is what the bed-median baseline below does).

## (a) Within-image snapshot check of the green score (design 5.3)

Method: resize to 640x480, per-image bed median = baseline, GS per 16 px sub-cell, sub-cell active at GS >= green.gs_on (0.20), cell flagged when >= 8 % of its sub-cells are active. No persistence or growth (single frame).

- images with >= 1 flagged cell: 67/291 (23%); with >= 3 flagged cells: 22 (8%)
- helper's pixel rule B (>= 15 % mold-coloured pixels in a cell): images with >= 3 flagged cells: 61
- images flagged (>= 3 cells) by both: 9; by GS only: 13; by rule B only: 52
- cell-level AUC of GS (max over the cell's sub-cells) against rule-B cell flags (a proxy label, not ground truth): 0.64
- GS over all valid sub-cells: median -0.149, 95th pct 0.026, 99th pct 0.123

Overlay of the six most-flagged images: `hf-smoke-overlay.png`.

## (b) Plumbing run of the CLI pipeline

10 distinct photos (every ~29th file) resized to 640x480 JPEG q12 and treated as hourly frames of one camera, run through `run_pipeline`. They are different bags, so this is not a time series and says nothing about detection; it only shows the code runs on real phone JPEGs.

- frame statuses: ['BASELINE_BUILDING', 'BASELINE_BUILDING', 'BASELINE_BUILDING', 'BASELINE_BUILDING', 'BASELINE_BUILDING', 'BASELINE_BUILDING', 'OK', 'REJECT_LIGHTING', 'REJECT_LIGHTING', 'GLOBAL_EVENT']
- final system status: WATCH
- outputs: `hf-smoke/run/` (logs, annotated JPEGs, status.json)

## What this does and does not show

- Shows the green score is computable on real compressed photos and is dominated by a small tail of sub-cells; how often it fires and how it overlaps the helper's rule is above.
- Does not show accuracy: no labels, no healthy bags, phone AWB/HDR, bag-plastic glare, a different substrate (straw/sawdust, not casing), a different camera. Using the image's own median as baseline is optimistic (it removes global colour cast by construction), and mold covering most of the frame would be normalised away.
- Nothing here tests growth rate, persistence, the white rule or false alarms on a healthy bed.
