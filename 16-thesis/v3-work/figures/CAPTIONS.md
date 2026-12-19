# v3 figures: captions, sources, placement

All made by `make_figs_v3.py` (300 dpi, 6.3 in wide = A4 text width, Okabe-Ito colour-blind-safe palette; insert at 100 % width).
Run from the project root: `15-mold-v3/.venv/bin/python -I 16-thesis/v3-work/figures/make_figs_v3.py`.
Thesis and old figures are unchanged. "New" figures need numbering and a List of figures entry.

## v3_01_architecture.png
**Caption:** System architecture of the growing box as recorded on 16 December 2026. Solid boxes are built (test status in each box); dashed boxes and lines are switched off, designed only or laptop-only. The system has not been run as a whole.
**Source:** THESIS.md sections 4.1-4.2, Table 5a (from hardware.md, plan.md, status.md); section 9.1 for the Wi-Fi link.
**Goes:** replaces Figure 1, section 4.1. Note: the old figure drew the grower's status page from the laptop; section 9.1 says the sensor board serves it, and this version follows 9.1.

## v3_02_control_bands.png
**Caption:** Firmware switching thresholds and hysteresis bands against the project targets (green), as read from the source code. No measured data.
**Source:** THESIS.md Table 3; `automatic_control_code.ino`.
**Goes:** replaces Figure 4, section 4.5.

## v3_03_control_state_machine.png (new)
**Caption:** Control state machine read from the firmware source: the AUTO/MANUAL mode and the four actuator rules with their minimum times and sensor-loss cut-offs. The fan rule is also forced off at once if both the CO2 and humidity readings are lost. Not verified on hardware.
**Source:** `00-inbox-raw/extracted/Fyp-balamand/sensorcode/automatic_control_code/automatic_control_code.ino` (control module); `08-control-sim/docs/findings.md`.
**Goes:** section 4.5, after the control-bands figure (also supports Table 5, findings 01 and 02).

## v3_04_detector_pipeline.png
**Caption:** Processing stages of the RGB grid-cell detector v2.2. Frames that fail a gate (stage 6) never enter references, growth rates or persistence counters. The output is advisory only.
**Source:** `07-mold-detection/02-design/design-v2.md` sections 1, 2, 3, 7.
**Goes:** replaces Figure 7, section 7.2. Note: it shows the v2 design pipeline; the v2.1/v2.2 changes (watering pause) are not drawn.

## v3_05_poc_protocol_flow.png (new)
**Caption:** Protocol of the healthy-only proof of concept: choose on validation data, freeze, hash, score the test set once, then audit. The approach was not blind and the timestamps are self-asserted.
**Source:** `15-mold-v3/07-proof-of-concept/PROTOCOL.md` sections 0, 9, 10; THESIS.md section 7.8.
**Goes:** section 7.8, after the "Integrity" paragraph.

## v3_06_photocheck_rates.png
**Caption:** Share of held-out public photos flagged SUSPECT by the v2.2 photo check, with exact 95 % intervals. Mold photos are not flagged more often than no-mold photos (AUC 0.598, 95 % CI 0.477-0.693; scene-level Fisher p = 1.0). Labels are AI-made.
**Source:** THESIS.md Table 8 (`14-review-fixes/results-register.md` A1-A4, A5, A7).
**Goes:** replaces Figure 9, section 7.6.

## v3_07_poc_auc_vs_n.png
**Caption:** Healthy-only detector: test cluster AUC for each seed against bank size N, with 95 % bootstrap intervals. Note the different vertical scales: the D-ZEN axis is strongly zoomed. The gates were decided at N = all.
**Source:** `15-mold-v3/07-proof-of-concept/locked-run-1/result.json`.
**Goes:** replaces Figure 10, section 7.8.

## v3_08_poc_score_histograms.png (new)
**Caption:** Distribution of test cluster scores (mean of photo scores) at N = all, as a share of each class, with the threshold set on validation data. D-ZEN classes separate well; on D-MEND they overlap and most diseased clusters fall below the threshold.
**Source:** `locked-run-1/per-photo.csv` (read only, no rescoring); threshold from `result.json`. The script checks that AUC, hits and false alarms equal the locked values.
**Goes:** section 7.8, after Table 11.

## v3_09_poc_roc.png (new)
**Caption:** Cluster-level ROC curves of the healthy-only detector at N = all. Points mark the frozen operating threshold with exact 95 % intervals; dotted line is chance.
**Source:** same as v3_08; AUC intervals from `result.json`.
**Goes:** section 7.8, next to v3_08. Optional if space is short.

## v3_10_results_summary.png (new; can replace Figure 11)
**Caption:** All detector approaches on public photos: cluster AUC with 95 % intervals where reported, and the verdict for each test. No result comes from the project's chamber or camera. A PASS holds only for that dataset and must be read with the FAIL rows and controls.
**Source:** `15-mold-v3/04-reports/FINAL-REPORT.md`, `POC-REPORT.md` sections 1 and 4; THESIS.md Table 8.
**Goes:** section 7.9 (or replaces Figure 11, section 7.8). Notes: the v2.2 value is a photo-score AUC with cluster bootstrap on the HF held-out split, on different data from the other rows, so it is not a head-to-head comparison; its "NO SEPARATION" wording follows section 7.6, not a pre-registered gate. Synthetic v1/v2 logic checks are left out on purpose.

## v3_11_recall_false_alarm.png (new)
**Caption:** Recall and false-alarm rate at the frozen thresholds, with exact 95 % intervals and the pre-registered cross-domain gates (dashed). The cross-domain CNN reaches its recall only by alarming on 82 % of healthy clusters. The D-ZEN in-domain CNN had stricter gates of its own (recall ≥ 0.90, false alarm ≤ 0.10) than the lines drawn.
**Source:** `FINAL-REPORT.md` table; `03-results/locked-run-1/result.json` (seen-domain false-alarm interval); PoC `result.json`.
**Goes:** section 7.8, after Table 11.

## Not redrawn
Figures 2, 3, 5, 6 (Ameer's files), 8, 12 and 13 (outputs of project tools) are not own-made diagrams or result charts from these result files, so they were left as they are.
