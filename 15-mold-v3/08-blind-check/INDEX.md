# 08-blind-check

Purpose: one-shot blind test of the healthy-only anomaly detector on a dataset never used in training,
threshold selection, or earlier evaluation.

- research/CANDIDATES.md : survey (2026-12-19) of public cultivated-mushroom healthy/diseased image sets
  not already used, with licence, counts, leak risk and a ranking. Metadata only; nothing downloaded.

Rules: no tuning after the blind run; dedupe against all earlier sets (perceptual hash) before scoring.
