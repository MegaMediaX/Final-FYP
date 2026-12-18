# v3 pass criteria and split rules (pre-registered)

Written 2026-12-18 BEFORE any v3 model was trained and before any image of D-ZEN or D-MEND was opened, hashed or scored (only dataset metadata/CSV files were read: Zenodo record text, the authors' specimen-group CSV, file names). Status: DRAFT until the lead commits this file locally. Nothing is pushed, so the commit time is self-asserted (section 9).
It adds to, and does not replace, `../../14-review-fixes/untouched-test-protocol.md` (see its Amendment 2, same date). For v3 this file governs; the old protocol keeps governing the frozen v2.2 photo check.

## 1. What v3 is
A learned image classifier (pretrained CNN or ViT, probed or fine-tuned). Each photo gets class probabilities and a binary score s = P(any mold or disease). It replaces the colour-rule photo check for single photos; the v2.2 time-lapse detector is untouched.
Tasks: (T1) healthy vs mold/disease, binary, the headline. (T2) disease class among healthy / bacterial blotch / cobweb / dry bubble / wet bubble / green-or-black mold, only for classes with dataset-native labels. A class with no data is written "no data", never faked.

## 2. Datasets, roles, labels (licences and sources: `../01-data/DATASETS.md`)
| Id | Dataset | Labels | Role |
|---|---|---|---|
| D-ZEN | Zenodo 20260929, Agaricus bisporus, white-light subset only (domain `ab009`, 3,195 photos, 912x912, enclosed cabin, commercial farms in Turkiye). Classes healthy, bacterial blotch (bb), cobweb (cw), dry bubble (db), wet bubble (wb). CC BY 4.0 | the dataset's own class folders | train / val / **PRIMARY locked test** |
| D-MEND | Mendeley jrbx34k77g v2 (healthy 299, single-infected 147, mixed-infected 315; green and black mold on cultivation bags; Bangladesh; species not stated) | its own class folders | cross-domain locked test; part also train for variant B |
| D-HF | HF Trichoderma oyster set, 291 photos, about 28 scenes | AI labels (hf-labels/labels-clean.csv), unverified by a human | train / val / secondary test (green mold) |
| D-M18K | M18K growth sample, Agaricus beds, assumed healthy | assumption | healthy negatives and a false-alarm check |
UV and mixed-light photos (domains ab010, ab011) are NOT used: the chamber camera uses visible light, and the same specimen appears under all three lights (leakage). Only ab009 is used, so no specimen appears twice across illuminations.
Mapping for D-MEND: mold = single- or mixed-infected; healthy = healthy. Mapping for D-ZEN binary: any disease class = positive.

## 3. Clusters, not photos
D-ZEN: cluster = `specimen_id` from the authors' `specimen_groups.csv` (reconstructed by them at threshold 0.97), merged with my own dHash Hamming <= 8 matches (file data only, no learned model). D-MEND, D-HF, D-M18K: dHash Hamming <= 10 OR same class folder with file numbers / EXIF time within 10 minutes, merged transitively; M18K clusters = time-lapse blocks as in 14-review-fixes. A cluster that mixes classes is dropped and listed. Cluster = unit of splitting, intervals and headlines.

## 4. Split (deterministic, fixed before data is opened)
Within each (dataset, class) group, clusters are ordered by `sha256("v3-split-20261218:" + dataset + ":" + cluster_key)` and allocated first 55 % TRAIN, next 15 % VAL, last 30 % TEST (whole clusters; at least 1 each if the group has >= 3 clusters). `../01-data/make_splits.py` implements exactly this; the TEST list is hashed once in `../01-data/manifests/SPLIT-HASHES.txt`.
- TEST photos are never used for training, augmentation fitting, threshold, model choice, early stopping or design. Only `../02-code/score_locked.py` reads them.
- D-HF note: its scenes were viewed in earlier sessions during colour-rule design and its labels are AI labels, so D-HF is secondary evidence only.
- D-MEND note (supersedes the "whole U1" wording of the old protocol, see its Amendment 2): D-MEND TEST (30 % of clusters) is the locked cross-domain test. D-MEND TRAIN/VAL (70 %) may be used for training and validation by variant B only.

## 5. Candidates and selection (fixed budget, no test peeking)
At most 8 candidate configurations (backbone x head x augmentation), written in `../02-code/CANDIDATES.md` before the first training run. Selection uses cluster-grouped cross-validation on TRAIN+VAL of D-ZEN, D-HF, D-M18K only (and D-MEND TRAIN+VAL for variant B). Rule: highest mean cluster-level AUC on T1; ties go to the smaller model. The chosen config is trained once, the operating threshold is set on VAL (6, P3), then model file, config and threshold are hashed into `../03-results/FROZEN.txt`. `score_locked.py` aborts if any hash differs and writes a result only once per output folder. A Variant A (no D-MEND data) and a Variant B (with D-MEND TRAIN/VAL) are each frozen and each scored once; both are reported; the same candidate list serves both.

## 6. Criteria (fixed now). Cluster score = mean of the image scores in the cluster.
**IN-DOMAIN, D-ZEN TEST (Agaricus, dataset-native labels), frozen Variant A:**
- P1 enough data: >= 10 healthy and >= 10 diseased specimen clusters in TEST, and >= 5 clusters in each of bb, cw, db, wb. Otherwise INCONCLUSIVE for the missing part (stated, not a pass).
- P2 T1 separation: cluster AUC >= 0.95 and lower end of the 95 % cluster bootstrap >= 0.90.
- P3 T1 operating point (threshold set on D-ZEN VAL as the lowest threshold with healthy-cluster false-alarm <= 5 %): on TEST, diseased-cluster recall >= 0.90 and healthy false alarm <= 0.10.
- P4 T2 per class: cluster recall >= 0.80 for each of bb, cw, db, wb (exact Clopper-Pearson interval reported; the interval's lower end is shown but the gate is the point value), macro-F1 reported.
**CROSS-DOMAIN, D-MEND TEST (green and black mold, other species, camera and country):** frozen Variant A and Variant B, same T1 thresholds as P2/P3 but relaxed for domain shift, declared now:
- X1 enough data: >= 10 mold and >= 10 healthy clusters. Else INCONCLUSIVE.
- X2 cluster AUC >= 0.85 and lower bootstrap end >= 0.75.
- X3 with the threshold fixed beforehand (A: from D-ZEN VAL; B: from D-MEND VAL): mold-cluster recall >= 0.75 and healthy false alarm <= 0.20.
**SECONDARY:** S1 D-HF TEST (AI labels): cluster AUC point >= 0.80, lower end > 0.50; fewer than 5 mold clusters = INCONCLUSIVE. S2 D-M18K (healthy only, one farm): photo false-alarm <= 15 %, exact upper bound on block-level false-alarm reported. S3 a CANNOT_JUDGE output, if built, covers <= 30 % of TEST photos.
**Verdict lines (always all printed together):** `IN-DOMAIN (D-ZEN, Variant A)`: PASS if P1-P4 hold, FAIL if P1 met and any of P2-P4 fails, else INCONCLUSIVE. `CROSS-DOMAIN (D-MEND TEST)`: per variant PASS / FAIL / INCONCLUSIVE from X1-X3. `SECONDARY`: S1-S3. Nobody may quote an in-domain PASS without the cross-domain line next to it. The headline words for Marven are "works on new Agaricus specimens from the same cabin and farms" (in-domain) and "works / does not work on a new species, camera, farm" (cross-domain).
**Comparison, no gate:** frozen v2.2 photo check (hashes in the old protocol) scored once on D-ZEN TEST and once on D-MEND TEST.

## 7. Statistics
Cluster bootstrap 95 % percentile interval, 4000 resamples, seed 20261218, resampling clusters within class; exact Clopper-Pearson for cluster counts; Mann-Whitney AUC on cluster scores; no photo-level interval is a headline. Report every number even if it fails.

## 8. Allowed and not allowed
Allowed: pretrained weights (HF, torchvision, timm; licence recorded), augmentation, CV on TRAIN+VAL, at most 8 candidates, one frozen config per variant. Not allowed: any use of TEST images or labels for any decision; re-scoring after a FAIL with changed code (a new version needs a new locked set); relabelling TEST; dropping TEST clusters after seeing scores (only the pre-declared mixed-cluster drop applies); mixing D-ZEN UV/mixed photos into training.
Known weakness stated now: D-ZEN is an enclosed, controlled-light cabin with centred single specimens; a good result there says little about open chamber beds. Real chamber photos are still needed (remaining-human-items).

## 9. Timestamp honesty
No push is allowed in this job, so the local commit time is self-asserted. Hashes in `../03-results/FROZEN.txt` and `SPLIT-HASHES.txt` make later edits detectable to anyone later given the commit id. The same lead wrote the criteria and the scorer; an independent Opus review of this file is recorded in `../05-reviews/opus-protocol-review.md` and was done before any image was opened.

---

## 10. Fixes from the independent Opus review (2026-12-18, `../05-reviews/opus-protocol-review.md`), written before any image was opened. Where they differ from sections 1-9, section 10 governs.
- **C1 threshold is never in-sample.** The final model of each variant is trained on TRAIN only. The operating threshold is set on VAL (the model never saw VAL). VAL is used for nothing else after that. No model is ever refit on TRAIN+VAL.
- **H1 duplicates.** Before the split, for every dataset: sha256 per file; 64-bit dHash of the image under all 8 rotation/flip variants; exact and near duplicates (Hamming <= 6 on any variant pairing) are compared across classes and across all photos. Copies that sit in different classes are label noise: all copies are dropped and listed in `manifests/dropped.csv`. Same-class near duplicates are merged into one cluster (together with the authors' `specimen_id`). After the split, for each TEST photo the cosine similarity to its nearest TRAIN photo is computed with a generic frozen ImageNet embedding (no labels, no v3 model); TEST photos whose nearest-TRAIN similarity is above the 99th percentile of the TRAIN-to-TRAIN-other-cluster similarity are flagged, and every headline is also reported with those clusters removed ("de-leaked" row).
- **H2 collapse guard.** If the largest cluster of a class exceeds 2 % of that class, or more than 2 % of photos would be dropped, the dHash merge is skipped for that dataset and only `specimen_id`, exact/rotated/flipped duplicates (Hamming <= 2) are used. The flow table (photos, dropped, clusters, per-split counts, cluster-size histogram) is written to `manifests/FLOW.md` before the split is frozen.
- **H3 naming.** The D-MEND TEST line of Variant B is called "D-MEND seen-domain (B)", never cross-domain. Only Variant A can support "works on a new species, camera, farm". A and B are never combined, and a headline never quotes B because A failed.
- **H4 D-MEND clusters and threshold.** D-MEND clustering adds the 8-variant hash and the generic-embedding nearest-neighbour check. The hash split is stratified by the three folders (healthy, single-infected, mixed-infected). If D-MEND VAL has fewer than 20 healthy clusters, the "<= 5 % false alarm" threshold rule is replaced by the lowest threshold at which healthy VAL clusters have false-alarm <= 10 % AND the threshold is not below the 90th percentile of healthy D-MEND VAL image scores; this fallback is declared now.
- **H5 weights.** Only generic pretrained weights (ImageNet or self-supervised web-scale). No checkpoint fine-tuned on any mushroom data (not the Zenodo authors' models, not Mendeley-based models). Source and sha256 of every weight file are recorded in `../02-code/CANDIDATES.md` before training.
- **M1 forking paths.** One fixed seed per candidate (20261218), no seed re-runs; early stopping only on VAL; CV folds assigned by the same sha256 rule on cluster keys; hyperparameters exactly as in CANDIDATES.md. Before the first training run, sha256 of CANDIDATES.md, make_splits.py, score_locked.py and the manifests are written to `../03-results/PRETRAIN-HASHES.txt` and committed. A new output folder for `score_locked.py` counts as a violation (as in old protocol 6.3), unless the first run crashed before writing a result and the crash is explained.
- **M2 verdicts.** Any INCONCLUSIVE sub-gate means that verdict line cannot be PASS (it is reported "PASS on gates met, INCONCLUSIVE on ..."). T2 class = argmax of the cluster-mean class probabilities.
- **M3 source shortcut.** In training D-HF is all mold and D-M18K all healthy, so the source predicts the label. Per-source score distributions are reported and S1/S2 are described as weakened by this.
- **M4 S1.** Needs >= 5 clusters of each class (mold and no-mold) in D-HF TEST, else INCONCLUSIVE. D-HF's no-mold labels are AI labels with about 13 % known error.
- **L1** Mean cluster score gates; max is reported as a sensitivity check. **L2** The in-domain wording is "new photos not matched to any training specimen, same cabin and farms", never "new specimens". P1's ">= 5 per class" is expected to be easily met on D-ZEN (about 135-180 clusters per class in TEST); it is retained but is not evidence; P4 is the meaningful gate there.
- **Reproducibility records:** sha256 of every dataset archive; per-file sha256 manifests; dropped and duplicate lists; the flow table; environment lock (`pip freeze`); GPU determinism flags; all 8 candidates' CV results; weight hashes; thresholds; the full run log of `score_locked.py`.
- **Timestamp (replaces 9, last sentence):** the old Amendment 1 item 6 wanted the commit hash sent to the supervisor. Sending is forbidden in this job, so every v3 result is labelled "timestamp self-asserted, not externally anchored".
