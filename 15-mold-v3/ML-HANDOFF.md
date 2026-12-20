# Mold and disease detection: AI / ML work done (as of 2026-12-19)

All paths are relative to /home/marven/Documents/Final-FYP/. Results below come from public datasets only. No real chamber was tested.

## 1. Stages

| Stage | Where | What | Outcome |
|---|---|---|---|
| v1, v2.x | 07-mold-detection/ | Rule-based photo check (no CNN) | v2.2 does not separate mold from healthy on real public photos |
| v3 supervised | 15-mold-v3/ (00 to 05) | 8 candidates, 5-fold grouped CV, final EfficientNet-B0, frozen, then test scored once | NOT PASSED |
| Research | 15-mold-v3/06-better-approach/ | Anomaly, VLM, temporal and sensor options; RANKING.md | Recommends a healthy-only detector |
| Proof of concept | 15-mold-v3/07-proof-of-concept/ | PatchCore-style detector, pre-registered, scored once | Passes on one dataset only |
| Blind check | 15-mold-v3/08-blind-check/ | Searched for unused public data | Not run; one Roboflow candidate, zip is on the MacBook |
| Demo | 15-mold-v3/09-demo-tuesday/ | Capture, bank build, live page with heatmap | Tests pass; never run with a real camera |

## 2. Data
- D-ZEN: Zenodo Agaricus bisporus, white light (healthy and 4 diseases).
- D-MEND: Mendeley mushroom-bag photos (healthy, mold).
- D-HF: Hugging Face Trichoderma set (AI-made labels, very small).
- D-M18K: healthy-only growth time-lapse (image licence unconfirmed, local use).
- Splits by sha256 hash into 55/15/30 TRAIN/VAL/TEST, in whole clusters. Metrics are per cluster with confidence intervals.

## 3. v3 supervised result (locked test, scored once)
- In-domain D-ZEN: AUC 1.000, recall 1.000, false alarm 0.066 (shortcut warning).
- Cross-domain D-MEND: AUC 0.625, false alarm 0.82. FAIL.
- D-MEND with its own training data (variant B): AUC 0.893, recall 0.711. FAIL on recall. Photos of one bag probably sit in both training and test, so this is optimistic.
- M18K healthy: 95.6 % of photos flagged (variant A). FAIL.
- D-HF: inconclusive.

## 4. Healthy-only proof of concept (locked, scored once)
- resnet50.a1_in1k features (layer2+3), 256 px, 10 % coreset memory bank, nearest-neighbour patch distance, threshold from that site's healthy validation photos.
- D-ZEN: PASS. AUC 0.996 / 0.997 / 0.999 with 20 / 50 / all healthy photos.
- D-MEND: FAIL. AUC 0.65 / 0.71 / 0.78, recall 0.12 to 0.19.
- D-HF: inconclusive. M18K: 62 to 84 % of healthy photos alarm.
- A bank from the wrong site was no better than chance on D-MEND.

## 5. Claims that are allowed
- The healthy-only recipe works on one controlled Agaricus set.
- It is NOT validated for any chamber, does not transfer across sites, and is not a blind test (v3 test results had been seen). Timestamps are self-asserted.
- v3 and the proof of concept use CNNs, a departure from the original "no CNN" requirement.

## 6. Do not
- Rescore any locked run (locked-run-* folders) or edit PROTOCOL or hashes.
- Push, send, or quote these results as chamber accuracy.

## 7. Read next
15-mold-v3/INDEX.md, 15-mold-v3/04-reports/POC-REPORT.md, 15-mold-v3/04-reports/FINAL-REPORT.md, 15-mold-v3/07-proof-of-concept/PROTOCOL.md, 15-mold-v3/05-reviews/.

## 8. Update 2026-12-20
On 2026-12-20 the two chamber cameras worked and photos of the real bed now exist. Two of them were scored informally against the public-photo bank: about 19.7 and 17.6, against a threshold of 8.9. This is the expected domain shift (the bank has never seen this camera, light or bed). It is **not** a disease result, a false-alarm rate or a test of the system. These two photos are no longer untouched data. Nothing in sections 3 to 6 changes.
