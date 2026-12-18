# 06-better-approach: what would actually work on Marven's own camera (started 2026-12-18)
Request (Marven, verbatim): "Search for a better way". Scope: approaches that work on HIS chamber camera, not only on public datasets. Local commits only, nothing pushed or sent. The v3 locked TEST stays locked (no rescoring); prototypes use TRAIN/VAL rows only.

## HANDOVER (lead context was ~90% full when this started)
- v3 state: see ../INDEX.md and ../04-reports/FINAL-REPORT.md (commit e1cdf23). Verdict: in-domain gates met (Zenodo), cross-domain FAIL (Mendeley AUC 0.625), M18K healthy flagged 95.6%.
- Helper budget at start of this task: Opus 3, Sonnet 19, Haiku 97 left (Opus 2/5 used; Sonnet 1/20; Haiku 3/100).
- Plan: 4 Sonnet research briefs (research/R1..R4.md) + 1 Sonnet prototype (prototype/, healthy-only anomaly detection, VAL only) -> 1 Opus synthesis (RANKING.md: expected accuracy, data needed, Nitro vs ESP32, effort, evidence quality; smallest real-photo set).
- Next lead step after helpers finish: read RANKING.md, commit, tell Marven.

## Layout
| Path | Content |
|---|---|
| research/R1-anomaly.md | PatchCore/PaDiM/EfficientAD/AnomalyDINO, healthy-only |
| research/R2-vlm.md | CLIP/SigLIP/DINOv2 few-shot, local VLMs |
| research/R3-temporal.md | change-over-time, growth-rate segmentation, domain adaptation |
| research/R4-sensors-farms.md | gas/VOC/CO2/humidity, existing mushroom-farm systems |
| prototype/ | healthy-only anomaly prototype and results (VAL only) |
| RANKING.md | final ranked recommendation (Opus) |
