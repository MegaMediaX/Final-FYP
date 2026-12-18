# PROTOCOL: "new site" proof of concept, healthy-only detector (written 2026-12-18, revised 2026-12-19 after the independent pre-registration review and the VAL dry run; before any TEST image is scored)

Status: pre-registered. Everything below is fixed before the locked run. The code is `code/poc_score.py` (+ `poc_lib.py`, `poc_bank.py`), tested by `code/tests/`. Where this text and the code disagree, the disagreement is a deviation and must be disclosed (see section 9).

## 0. Decision and question
Decision (Marven, 2026-12-18): no real chamber will ever be tested. The FYP is a proof of concept on public data only.
Question: if a new site is set up with a healthy-only detector, how many healthy photos from that site are needed, and does it then flag disease on that site's later photos? Each public dataset stands in for "a new site" (camera, scene, crop and labelling together; the proof of concept cannot separate the camera effect from the others): the detector is built from N healthy TRAIN photos of that same domain, the alarm threshold is set on that domain's VAL, and that domain's locked TEST is scored once.

## 1. Method (the only primary method)
Exactly the VAL prototype `../06-better-approach/prototype/patchcore_proto.py`, re-implemented in `code/poc_bank.py`:
- Backbone `resnet50.a1_in1k` (timm, frozen ImageNet weights, no mushroom data), fp16, `features_only`, layers 2 and 3.
- 3x3 average pooling on both maps, layer3 bilinearly upsampled to the layer2 grid, concatenated (1536 ch), reduced to 512 by `adaptive_avg_pool1d`.
- Whole image resized to 256x256 (bicubic, aspect not kept, no crop) -> 32x32 = 1024 patches per photo.
- Memory bank = all patches of the N chosen healthy TRAIN photos, reduced to 10 % (`int(0.10 * patches)`) by greedy k-center on a 128-d Gaussian random projection (start patch and projection drawn from a torch generator seeded with the subset seed).
- Image score = max over the photo's patches of the L2 distance to the nearest bank patch. Cluster score = mean of the photo scores in the cluster. Alarm = cluster score > threshold.
- Positive class = anything not healthy. Labels used: healthy TRAIN photos only (for the bank); VAL labels only to set the threshold.
- Nothing else is primary. No other backbone, coreset size, resolution, layer choice or score function is run in the locked run. Any other backbone later is EXPLORATORY, labelled so, scored on a new folder, never merged into the headline.

## 2. Domains, roles and splits
Splits, clusters and class labels come from `../01-data/manifests/split.csv` (frozen; hash in section 10). Nothing is re-split.

| domain | healthy vs | TRAIN healthy ph | VAL healthy / positive clusters | role |
|---|---|---|---|---|
| D-ZEN | bb, cw, db, wb (Agaricus, controlled cabin) | 410 | 84 / 327 (four classes pooled) | gated |
| D-MEND | mold (bags; "single-infected" and "mixed-infected" pooled as positive) | 164 | 44 / 65 | gated |
| D-HF | mold (AI labels) | 37 | 3 / 2 | reported, INCONCLUSIVE by design (v3 rule: fewer than 10 clusters on a side) |
| D-M18K | nothing (healthy only, labels assumed) | 75 | 2 / 0 | false-alarm report only, no AUC, no gate; the v3 S2 line (photo false alarm <= 15 %) is printed as "met / not met (not a gate here)". Block false alarm on VAL is 0 by construction (t = max healthy VAL block) |

(VAL counts are from FLOW.md and `split.csv`; they are not a TEST peek.) TEST is read only by the locked run.

**D-M18K time information, stated plainly.** EXIF is absent in 0/150 photos (FLOW.md), file names are camera counters (`DSCF####.JPG`) with no date, and the dataset gives no frames-per-day. The only time structure is the time-lapse block: 15 frames, 14 counter steps apart, one block = one cluster (10 blocks: 5 TRAIN, 2 VAL, 3 TEST). **A per-day false-alarm rate is NOT possible**, and I will not invent a block-to-day mapping. Reported instead: per block (alarmed block yes/no, alarmed photos of 15, block score), pooled block false-alarm with exact Clopper-Pearson (3 TEST blocks: the interval is very wide), pooled photo false-alarm with Clopper-Pearson that treats photos as independent and is therefore optimistic (labelled so). The labels are an assumption (nobody inspected the beds); an alarm on D-M18K is "a false alarm if the assumption holds".

## 3. Bank sizes and subsets
N in {20, 50, all}. "all" = every healthy TRAIN photo of the domain (ZEN 410, MEND 164, HF 37, M18K 75).
- N = 20 and N = 50: 5 fixed subsets, drawn with `random.Random(seed).sample(healthy TRAIN rows in split.csv order, N)`, seeds **0, 1, 2, 3, 4**. The greedy coreset uses the same seed. Report mean, minimum and maximum over the 5 seeds, and every individual seed in `result.json`.
- N = all: one bank, seed 0 (the greedy start is the only randomness).
- If a domain has fewer than N healthy TRAIN photos the configuration is skipped and reported "SKIPPED" (D-HF has 37 healthy photos, so D-HF N=50 is skipped).
- All configurations of all domains (4 domains x N levels x seeds, plus 2 controls) are scored in ONE run. Prototype seeds 0-2 for ZEN and MEND were looked at on VAL during the prototype, and the dry run (`dryrun/`, 2026-12-19 00:00) then showed VAL metrics for all seeds 0-4, all N, all domains and both controls. These are VAL numbers with an in-sample threshold; no TEST score has been computed. Subsets are photo-level draws, so for D-HF/D-M18K (few, large clusters) a subset can come from only a few blocks; this is part of what is measured.

## 4. Threshold
Per domain and per (N, seed): score that domain's VAL with that bank, form cluster scores (mean photo score per `cluster_key`), and take the (floor(0.05 * n) + 1)-th largest healthy VAL cluster score as t, n = number of healthy VAL clusters. Alarm if cluster score > t. This is the same rule as `../02-code/final_train.py::threshold_for` (reimplemented as `poc_lib.threshold_for`, unit-tested).
- D-ZEN n = 84 (floor(4.2) = 4, so the 5th largest), D-MEND n = 44 (floor(2.2) = 2, so the 3rd largest).
- n < 20 (D-HF n = 3, D-M18K n = 2): the same formula gives floor(0.05n) = 0, i.e. t = the maximum healthy VAL cluster score. The v3 H4 fallback (10 % false alarm and 90th percentile rule) is NOT used because it was written for D-MEND and would be a new free choice here. Consequence, stated in advance: with 2-3 healthy VAL clusters the threshold is fragile and optimistic (it guarantees zero VAL false alarms); D-HF and D-M18K false-alarm numbers are therefore reported, never gated, and never described as validated.
- The threshold of a photo-level number is the same t (secondary, section 5).

## 5. Metrics (cluster = unit; primary)
For each (domain, N, seed) on TEST:
1. Cluster AUC (Mann-Whitney on cluster scores, `v3lib.auc_mw`) with 95 % percentile bootstrap, 4000 resamples, seed 20261218, resampling positive and negative clusters separately (`v3lib.boot_auc`).
2. Cluster recall = positive clusters with score > t, and cluster false alarm = healthy clusters with score > t, both with exact Clopper-Pearson 95 % intervals (`v3lib.clopper`).
3. D-ZEN per-class cluster recall for bb, cw, db, wb (Clopper-Pearson), reported, not gated. D-MEND is one positive class.
4. Secondary photo level: photo AUC, photo recall and photo false alarm at the same t (photos treated as independent; no headline).
5. De-leaked row: every TEST cluster with at least one photo flagged `True` in `../01-data/manifests/leakflags.csv` is removed (cluster-level; thresholds and scores unchanged) and 1-4 are recomputed. If de-leaking leaves no positive or no healthy cluster in a domain, the de-leaked row is reported as "NOT_APPLICABLE (one side empty after de-leak)" and no de-leaked seed summary is computed. The headline is the "all clusters" row; the verdict line must also print the de-leaked verdict by the same rule, and if they differ the report says so.
6. N = 20 / 50: for each metric mean, min, max over the 5 seeds (`summarize_seeds`). Per-class recall with fewer than 5 TEST clusters in a class is labelled "not testable" (`per_class_testable`). No pooled CI across seeds is claimed; the per-seed bootstrap interval is the uncertainty on the test clusters, the seed range is the uncertainty from which photos were chosen.
7. Computed once, from the final per-photo scores; no metric is recomputed after reading results.

## 6. Pass rule (written now)
Per domain, at N = all (single bank), cluster level, "all clusters" row (v3 cross-domain gates X1-X3 reused):
- Enough data: at least 10 positive and 10 healthy TEST clusters, else INCONCLUSIVE (this makes D-HF INCONCLUSIVE by design: 4 mold and 5 healthy test clusters).
- AUC >= 0.85 and lower 95 % bootstrap bound >= 0.75, recall >= 0.75, false alarm <= 0.20 (point values for the last two).
- All four hold -> PASS; enough data and any fails -> FAIL; D-M18K has no positives -> NOT_APPLICABLE (false alarms reported only). Only D-ZEN and D-MEND can PASS or FAIL.
- Verdict lines for D-ZEN and D-MEND are always printed together with the control lines (section 8) and the "what it does not prove" line (section 7). Nobody may quote a PASS without them.

**How many healthy photos are enough** (N curve; read only for domains with a PASS/FAIL verdict): N is "sufficient" if (mean AUC over seeds >= 0.85) AND (the WORST seed's AUC lower bound >= 0.75) AND (mean recall >= 0.75) AND (mean false alarm <= 0.20). For N = all this is the gate itself. The answer is the smallest N in {20, 50, all} that is sufficient; if none, **"not reached"**. An answer of 20 means 20 or fewer (smaller N were not tested). The worst-seed rule takes 5 lower bounds at N = 20/50 but one at N = all, so it is stricter for small N; this is deliberate. It is an answer for that domain only: "20 healthy photos" for D-ZEN says nothing about D-MEND or a real chamber. N = 20/50 are reported, not gated: a domain's PASS/FAIL is decided at N = all. A domain may have N = 20 sufficient but N = all FAIL (that is printed as such, not hidden).

## 7. Comparison rows (reused, not rescored)
Copied verbatim by the locked run from `../03-results/locked-run-1/result.json` (v3 supervised): Variant A `D-ZEN` (in-domain, no D-MEND data) and Variant B `D-MEND` (seen-domain: B was trained on D-MEND TRAIN; never called cross-domain). Variant A on `D-MEND` (the cross-domain failure) is kept, but printed only in a separate "cross-domain context" block (`cross_domain_context` in `result.json`) next to control C1, never in the in-domain comparison table. Both source files are hashed (section 10). From `../03-results/baseline-v22-run-2/result.json`: the v2.2 photo-check counts, copied whole. **Fairness caveat, printed beside every comparison:** the v3 supervised models were trained with labelled mold/disease photos; the healthy-only detector never saw a diseased photo, sets its threshold by the section 4 VAL rule, and its bank size differs per row. A row-by-row "winner" is not claimed; the comparison shows whether a detector that needs only healthy photos from the new site is in the same range as one trained on labelled disease.

## 8. What this does and does not prove
Does: on two public mushroom-cultivation datasets, with healthy photos from the same site (camera and scene), a healthy-only detector at the stated sizes does or does not meet the stated gates, and how the result changes with N (pre-registered, one run).
Does not prove: anything about a real chamber (none will be tested); that a bag photograph (Mendeley, not a mushroom bed) transfers to beds; that a controlled cabin (Zenodo, centred single specimens, controlled light) resembles a chamber; that the healthy bank stays valid when light, lens or substrate change (drift is untested); that any dataset in which "healthy" is assumed (M18K) is truly healthy. The result is likely optimistic for the method in an easy same-acquisition setting (for D-ZEN probably helped by class-wise capture sessions, see control C2), not a prediction for Marven's beds.
Cross-domain transfer is not part of this proof of concept. Pre-registered negative control, reported not gated: (C1) bank from all D-ZEN healthy TRAIN photos (seed 0), threshold from D-MEND VAL by the section 4 rule, scored on D-MEND TEST; (C2) bank from all D-MEND healthy TRAIN photos (seed 0), threshold from D-ZEN VAL, scored on D-ZEN TEST. Expectation written now, from VAL only: C1 AUC at or below 0.5 (the prototype saw 0.38 on VAL), C2 well above chance (0.86 on VAL, because ZEN diseases are very visible to any bank). If C1 TEST AUC is above 0.5 with CI lower bound above 0.5, I will say the control did NOT behave as predicted; it will not be explained away. C2 behaves as predicted if its TEST AUC lower bound is > 0.5.

## 9. Honesty section
- **Not a blind test of the approach.** The v3 locked TEST sets were already scored by v3 models (`locked-run-1`) and I saw those results; the decision to try a healthy-only same-domain detector was informed by them (cross-domain failure of v3, in-domain strength). So the choice of approach is NOT blind. What is pre-registered is the exact configuration, thresholds, gates and metrics, and that these healthy-only scores on TEST have not been computed or read before this document is hashed.
- **VAL-informed choices.** Greedy over random coreset, 10 %, 256 px, resnet50 layers 2+3 were chosen on VAL only (prototype REPORT.md); the prototype also looked at VAL for subset seeds 0-2. TEST was never opened for the prototype or for this code. `--dry-run` mode asserts it loads no TEST row; it sets the threshold on VAL and evaluates on VAL (in-sample), so its numbers are plumbing checks, kept in `dryrun/`.
- **Peek-limits.** In writing this protocol I read key names (not values) of the v3 `result.json` files and `split.csv` counts for TRAIN/VAL; cluster counts per split for TEST come from FLOW.md (existing frozen table). The D-M18K and D-HF TEST healthy/positive cluster counts (3 healthy; 5 healthy and 4 mold) are from that table.
- **Timestamp and anchoring.** The protocol hash and the commit timestamp are self-asserted and not externally anchored. The independent review (`../05-reviews/opus-poc-protocol-review.md`, M5) recommended anchoring them by pushing PROTOCOL.md, the code and PRETRAIN-HASHES.txt to the GitHub remote before the locked run; the owner did not authorise this (project rule: local commits only), so no external lower bound on the freeze date exists. The hashes in section 10 make later edits detectable to anyone given the local commit id; they do not prove when this file was written.
- **Predictions written now from the VAL dry run (so the outcome is not a surprise and cannot be re-framed later):** D-ZEN very likely PASS with N-curve "20"; D-MEND very likely FAIL (VAL AUC 0.78 at N = all, recall 0.12 at a 5 % VAL false-alarm threshold, both below the gates), N-curve "not reached"; D-HF INCONCLUSIVE; D-M18K photo false alarm on TEST likely well above 0 (30 % on VAL even with an in-sample threshold; against the old v3 S2 line of 15 % this is reported as "not met", not a gate here); C1 at or below 0.5. A D-MEND FAIL is the expected, pre-registered result and will be reported as such, not as a harness problem.
- **Dropped gate.** v3 had S2 (photo false alarm <= 15 %) for the mold domain; here D-M18K has no gate. It is printed as "met / not met (not a gate here)" so the reader can compare.
- **One run.** The locked run is executed once into a folder that must not exist. The code refuses a locked run if any `locked-run-*` folder already exists, except a crash rerun naming the crashed folder (`--crash-rerun-of`), which must have no `result.json`. No reruns with changed code, no change of threshold or seed list after results. Metrics are written only after all configurations are scored, and `run.log` carries no metric, so a crash cannot leak partial numbers.
- **Harness crash.** If the process crashes before `result.json` exists, it is handled as in `../00-protocol/DEVIATIONS.md` item 8: fix the harness only for the crash (no change to method, thresholds, seeds, gates), re-hash, rerun into a new folder (`locked-run-2`), and disclose it in a DEVIATIONS entry. The crashed folder is not read for results. A crash after `result.json` exists is not a crash: that file is the run. `result.json` is written before `per-photo.csv`; a folder without `result.json` contains no score file.
- **Known weaknesses stated now.** Cluster definitions for D-ZEN and D-MEND were built in "structural"/"fallback" mode (FLOW.md; same-bag leakage into D-MEND is probable, only partially checked by the de-leaked row); AI labels for D-HF; 4 ZEN-specific disease classes pooled for the gate; the 3 D-M18K TEST blocks and 3-5 D-HF clusters cannot support any claim.
- **Allowed and not allowed after the run.** Reporting every number, including failures. Not allowed: re-scoring with other settings in the same folder, dropping TEST clusters other than the pre-declared de-leak, relabelling, picking a "better" seed or N after the fact, quoting a PASS without the control and caveat lines.

## 10. PRETRAIN-HASHES (the lead fills `PRETRAIN-HASHES.txt` before the locked run)
The locked run refuses to start unless `07-proof-of-concept/PRETRAIN-HASHES.txt` exists and every line matches. Format: `<sha256>  <name>`; names relative to `07-proof-of-concept/` (PROTOCOL.md, code/...) or to `15-mold-v3/` (01-data/...). `python -I code/poc_score.py --print-hashes` prints candidate lines. Use the exact lines printed by `--print-hashes`; no comments on hash lines (a comment becomes part of the name and the check fails). Required entries (all enforced by the code):
```
<sha256>  PROTOCOL.md
<sha256>  code/poc_score.py
<sha256>  code/poc_lib.py
<sha256>  code/poc_bank.py
<sha256>  code/tests/test_poc.py
<sha256>  requirements.lock                 (pip freeze of ../.venv, created 2026-12-19)
<sha256>  02-code/v3lib.py                  (statistics reused; already in ../03-results/PRETRAIN-HASHES.txt)
<sha256>  01-data/manifests/split.csv       (expected 06f4f1b39d3699a6ebde83d4db8a1f26605d9f8f6f0969646c53ea69e86e9544)
<sha256>  01-data/manifests/leakflags.csv   (expected 1e00afde5e17037082aa87baef80dbfdb9111f2f9fd495e40e23e5ea4aa76fc0)
<sha256>  03-results/locked-run-1/result.json      (v3 comparison source)
<sha256>  03-results/baseline-v22-run-2/result.json (v3 comparison source)
<sha256>  WEIGHTS:resnet50.a1_in1k          (model.safetensors; FLOW.md records 773525d5821de224f8f30c33377b7a795d7863e08522698200d3217d3f2a41bb)
```
`result.json` meta also records the python/torch/timm/CUDA versions (the GPU nearest-neighbour path is not bit-deterministic). Run command (locked, once): `.venv/bin/python -I code/poc_score.py --locked --outdir locked-run-1`.

## 11. Outputs
`locked-run-1/result.json` (all numbers, per-seed, controls, cross-domain context block, M18K block table with the S2 "met / not met" line, verdicts, N-curve answers, comparison rows), `per-photo.csv` (domain/control, N, seed, split, path, cluster, class, score), `run.log` (configuration names and timings only). The report written after the run quotes `result.json` only.
