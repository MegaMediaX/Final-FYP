# Opus final audit of mold v3 (read-only, 2026-12-18)
Scope: the protocol, the code, the hashes, the git history, the recomputed numbers and FINAL-REPORT.md. No test image was opened. No training or scoring script was run. Only `per-photo.csv`, `split.csv`, the JSON and CSV results and the sha256 records were read.

## Verdicts
| # | Question | Verdict |
|---|---|---|
| 1 | Protocol adherence and TEST isolation | PASS-WITH-ISSUES |
| 2 | Numbers | PASS (every quoted figure matches) |
| 3 | Selection | PASS (C5 chosen correctly by a rule fixed before any result) |
| 4 | Honesty of FINAL-REPORT.md | PASS-WITH-ISSUES (omissions, one misleading sentence) |
| 5 | Leakage and shortcuts the report missed | PASS-WITH-ISSUES |

### 1. Protocol adherence: PASS-WITH-ISSUES
- **Order of events (git history in `..`).**
  - 8b899ea, 19:02: protocol.
  - 1ce0389, 19:33:21: manifests, splits, code, DEVIATIONS 1-7 and PRETRAIN-HASHES.
  - CV logs run from 19:35 to 20:23.
  - 27d76cc, 20:30:20: SELECTION.json, models and FROZEN.txt.
  - The test feature caches were created later: `03-results/cache/test-D-ZEN-*.npy` at 20:31:14, and the other test caches at 20:31:52 to 20:32:02.
  - 9782f9c, 20:32:18: locked-run-1.
  - 5a64049, 20:36: report, baseline and DEVIATIONS item 8.
  - So TEST was not scored and its features were not computed before FROZEN.txt existed.
  - TEST images were opened earlier, at about 19:09-19:30, by `build_manifests.py` and `leakcheck.py` (sha256, dHash, generic ResNet-50 embeddings). PASS-CRITERIA 10-H1 explicitly allows this, and no labels or v3 model were involved.
  - All timestamps are self-asserted. Nothing is externally anchored, and the report labels them that way.
- **Code reads only TRAIN/VAL.**
  - `02-code/train_cv.py:79` uses `load_pool({"D-ZEN","D-HF","D-M18K"}, {"TRAIN","VAL"})`.
  - `02-code/final_train.py:104` loads TRAIN and VAL separately and asserts that no row has split TEST.
  - `02-code/v3lib.py:169-181` names each cache after the sha256 of its path list, so TEST rows cannot leak in through a cache.
  - The threshold comes from VAL only (`final_train.py:139-141`). VAL is never used for fitting, which satisfies 10-C1. There is no early stopping (fixed epochs). One seed is used, which satisfies M1.
  - Variant B's D-MEND VAL has 44 healthy clusters (`models/B/config.json`), at least 20, so the H4 fallback was correctly not needed. The H4 fallback is not implemented in the code, but here it did not matter.
- **Hashes, recomputed on disk.**
  - FROZEN.txt: 14 of 15 match. This includes the git-ignored `models/A/net.pt` and `models/B/net.pt`.
  - **`00-protocol/DEVIATIONS.md` FAILS** in both FROZEN.txt and PRETRAIN-HASHES.txt. The recorded value 4c9ad8... equals the file in commits 1ce0389 and 27d76cc. The on-disk file changed afterwards when item 8 was appended in 5a64049. That diff is append-only: items 1-7 are byte-identical to the pre-training version.
  - Consequence: `score_locked.py:check_frozen` would now abort. Anyone who re-verifies FROZEN.txt sees a mismatch. Nobody has disclosed this.
  - PRETRAIN-HASHES.txt: 11 of 12 match (the same DEVIATIONS failure).
  - `locked-run-1/SHA256SUMS`: 3 of 3 match. `baseline-v22-run-2/SHA256SUMS`: 2 of 2 match.
  - SPLIT-HASHES.txt: recomputed as sha256 of the sorted `dataset|path` list of the 1,302 TEST photos. It gives c0cf764e..., which matches.
  - The v2.2 frozen files listed in `../14-review-fixes/untouched-test-protocol.md` section 4 (photocheck.py, photocheck.yaml, photocheck-v1.yaml) still match on disk. `07-mold-detection` has no uncommitted change.
- **Smaller adherence issues.**
  - (a) DEVIATIONS.md's header still says "all written ... BEFORE any model was trained". That is false for item 8.
  - (b) `weights-hashes.txt` was written at 20:30, after CV, against DEVIATIONS item 7 ("before any fit"). The file itself admits this.
  - (c) `run_all_cv.sh` (19:33) and `baseline_v22.py` were not part of the pre-training commit or any hash list. The run-1 version of `baseline_v22.py` was never committed and is lost.
  - (d) `baseline_v22.py` does not check the v2.2 frozen hashes before it scores, although the old protocol (section 4) requires scoring to abort on a mismatch. I confirmed the hashes match, so this is a process gap, not a result change.
  - (e) P4 requires macro-F1 to be reported. It is in neither `result.json` nor the report.

### 2. Numbers: PASS
I recomputed every cluster-level number from `locked-run-1/per-photo.csv` and `split.csv`: cluster score = mean of the photo scores, alarm if score > threshold. Every per-photo row matches `split.csv` on split, class and cluster (0 mismatches).
| Variant / dataset | clusters pos/neg | AUC | recall | false alarm | result.json |
|---|---|---|---|---|---|
| A D-ZEN (t = 0.06288) | 652/167 | 1.000 | 1.000 | 0.0659 (11/167) | identical |
| A D-MEND | 128/89 | 0.625 | 0.8516 | 0.8202 | identical |
| B D-MEND (t = 0.8024) | 128/89 | 0.8930 | 0.7109 | 0.0899 | identical |

All report figures match:
- `result.json`: the bootstrap and Clopper-Pearson intervals, T2 recalls bb 0.970, cw 0.964, db 0.907, wb 0.978, M18K mean 0.605 and ZEN healthy mean 0.049.
- `baseline-v22-run-2/result.json`: 213 + 729 = 942 CANNOT_JUDGE, D-MEND healthy SUSPECT 81/91 = 89.0 %, mold 127/143 = 88.8 %.
- Selection: CV range 0.99913 (C6) to 0.99989 (C7). 13 flagged test photos (ZEN 12, MEND 1).

"De-leaked changes nothing" is accurate. The largest shift is A D-ZEN false alarm 0.066 → 0.063.

### 3. Selection: PASS
- The tie rule ("within 0.005, then the smaller model") is in DEVIATIONS item 4 as committed in 1ce0389 at 19:33:21, before the first CV log (19:35).
- The SELECTION.json phrase "fixed ... before C8 finished" understates this: the rule was in fact fixed before C1 started.
- All 8 pooled AUCs (`cv/C*/metrics.json`) lie within 0.00076 of the top value (C7 0.99989). All 8 tie, and C5 (4.0M parameters) is the smallest, so C5 is correct.
- The pooled metric is not the "mean" metric of PASS-CRITERIA section 5, but DEVIATIONS 4 overrides that legitimately.
- Problem (not a breach): the metric is saturated by D-ZEN, which has 1,941 pooled clusters. Per-source CV already showed that C5 was one of the worst candidates outside Zenodo:
  - D-HF CV AUC: C5 0.818, against C3 0.916 and C8 0.895.
  - C5's out-of-fold D-M18K healthy mean score was 0.59, and 98 % of photos were above the later threshold. C3 had 0.006 and 2 %, C7 had 0.069 and 23 % (`cv/C5/oof.csv`, `cv/C3/oof.csv`, `cv/C7/oof.csv`).
  - The report's "CV could not choose between candidates" is therefore only true of the pre-registered metric.

### 4. Honesty: PASS-WITH-ISSUES
Good:
- The cross-domain FAIL sits in the same table as the in-domain result.
- "Overall NOT PASSED" is stated.
- Variant B is labelled seen-domain (H3).
- The AUC 1.000 is called a shortcut warning.
- The baseline rerun is disclosed.

Issues:
1. **S2 verdict is missing.**
   - D-M18K (healthy only) photo false alarm: variant A 0.956 (43/45), all 3 of 3 blocks flagged. The gate is ≤ 15 %, so **S2 FAILS**.
   - The verdict table has no S2 row. The pre-registered "SECONDARY: S1-S3" line is not printed. S3 (CANNOT_JUDGE coverage) is not stated as "not built".
2. **D-HF healthy is hidden behind INCONCLUSIVE.**
   - Variant A flags 5 of 5 healthy D-HF clusters (photo false alarm 0.96). S1 is correctly INCONCLUSIVE, but this false alarm should be shown.
3. **The variant A D-MEND recall of 0.852 is presented without context.**
   - It meets the X3 recall gate only because the D-ZEN threshold is 0.063: almost everything alarms. Readers can take it as a partial success.
   - The table gives no interval for it: [0.778, 0.908].
4. **"It learned what healthy in the Zenodo cabin looks like, not what mold looks like" is stated as fact, but it is partly a property of the selected candidate.**
   - M18K was in variant A's training pool as healthy. Even so, C5 scores M18K healthy at 0.90 on VAL (`models/A/val-scores.csv`) and 0.59 out-of-fold. Other candidates did not do this.
   - This failure was visible before TEST was opened, and it was not mentioned.
   - The report should say the failure was visible on VAL and CV for C5, and that it is not established for the approach in general.
5. **The variant B verdict word is missing.**
   - By X1-X3, B is FAIL: X2 passes (0.893, lower 0.843), X3 recall 0.711 < 0.75 fails, false alarm 0.090 passes. The report only says "below the recall gate".
6. **The in-domain wording does not use the L2 phrase.**
   - The table does not say "new photos not matched to any training specimen, same cabin and farms". There is also no caveat that D-ZEN clusters are mostly single photos: 2,351 of 2,729 clusters are singletons.
   - "Gates met" is consistent with P1-P4. Formally the line is PASS: P1 met, P2 AUC 1.0/1.0, P3 recall 1.000 with false alarm 0.066, P4 all ≥ 0.80.
   - The false-alarm interval reaches 0.115, above 0.10. Only the point value is gated, but this should be shown. Macro-F1 is missing (P4).
7. **Baseline harness disclosure is adequate in substance, but the record contradicts itself.**
   - `baseline-v22-run-1/NOTE.txt` says "no rerun". DEVIATIONS 8 and run-2 show that a rerun happened.
   - The run-1 code was not committed.
   - Is it a protocol breach? Run 1 wrote a result and did not crash. Read literally, 10-M1 and old protocol 6.3 (written for `score_locked.py`) would make the second folder a violation.
   - In substance it is harmless. The frozen v2.2 files are hash-identical. Only the output parsing in the harness changed. Run 1's stored output was truncated and unparsed (`status-summary.json` shows all photos UNPARSED), so no verdict could have been seen. The v3 models were scored once.
   - I classify it as a disclosed procedural deviation, not a breach. The report should say "second output folder" explicitly.
8. **The frozen hash mismatch on DEVIATIONS.md is not disclosed** (see question 1).

### 5. Leakage and shortcut risks: PASS-WITH-ISSUES
- **D-ZEN acquisition shortcut.**
  - Each class is its own folder and session (`w0_hl/...` style). File numbers are sequential, and neighbouring frames go to different splits (`w0hl_0001` is TEST, `w0hl_0002` is TRAIN).
  - D-ZEN has no EXIF time, and dHash grouping was disabled (DEVIATIONS 1). Only the authors' specimen groups and an embedding check at the 99th percentile protect against near-frame leakage.
  - Perfect AUC with interval [1.000, 1.000] at both mean and max aggregation, while healthy mean score is 0.05 and disease scores are 0.97-0.99, is consistent with session or background cues as much as with disease.
  - The report names the risk but still prints "gates met" in the table with no caveat in that row.
- **Variant A threshold from D-ZEN VAL only.** This was pre-registered for X3, so it is legitimate. But t = 0.063 sits just above the healthy-Zenodo score mass, so any domain shift moves healthy scores over it. The cross-domain false alarm of 0.82 is partly a threshold-transfer effect. AUC 0.625 shows that ranking also fails, so the FAIL stands either way.
- **Source shortcut (M3).**
  - In training, D-HF is mostly mold and D-M18K is all healthy. M3 requires per-source score distributions and a statement that S1 and S2 are weakened. `result.json` has the distributions, but the report never mentions M3.
  - The opposite failure also appeared: M18K healthy was flagged despite being a training source. This points to the class-balanced sampler: healthy is dominated by D-ZEN (306 TRAIN clusters against 5 M18K blocks), and the non-square M18K photos are distorted by the 224×224 resize (DEVIATIONS 3).
- **D-HF.** 4 mold and 5 healthy test clusters, AI labels, and the residual leak from mixed scenes (DEVIATIONS 2). All of this is disclosed.
- **D-MEND, variant B.** Same-bag leakage inflates B (disclosed). Variant B still failed X3.

## Defects ranked by severity
1. **HIGH**: the S2 FAIL (M18K false alarm 95.6 % against ≤ 15 %) is absent from the verdict table. The pre-registered SECONDARY line is not printed.
2. **HIGH**: `00-protocol/DEVIATIONS.md` no longer matches FROZEN.txt or PRETRAIN-HASHES.txt, so `score_locked.py` would now abort. This is not disclosed. The frozen version is commit 27d76cc, sha256 4c9ad8cf...
3. **MEDIUM**: the C5 failure on healthy M18K was visible in CV out-of-fold scores (0.59 mean) and on VAL (0.90) before TEST was scored. It is not reported, and the report generalises it to "the detector".
4. **MEDIUM**: variant A's D-MEND recall of 0.852 is shown without saying it comes from a near-zero threshold. Variant B lacks an explicit FAIL verdict.
5. **MEDIUM**: the DEVIATIONS.md header ("all written before any model was trained") is false for item 8. `baseline-v22-run-1/NOTE.txt` ("no rerun") contradicts run-2. The run-1 harness code is not preserved.
6. **LOW**: P4 macro-F1 is not reported. The in-domain false-alarm upper bound of 0.115 is not shown in the table. The L2 wording is not used.
7. **LOW**: `weights-hashes.txt` was written late (self-disclosed). `run_all_cv.sh` and `baseline_v22.py` are unhashed. The baseline harness skips the v2.2 hash check. The H4 fallback is not implemented (not triggered).
8. **LOW**: the SELECTION.json phrase "fixed before C8 finished" undersells the real pre-registration.

## Recommended wording fixes for FINAL-REPORT.md
1. In-domain row, Result cell: append "; false-alarm 95 % upper bound 0.115; macro-F1 not computed". In the Verdict cell, replace "gates met" with "**PASS on P1-P4 gates** (new photos not matched to any training specimen, same cabin and farms; AUC 1.000 is a shortcut warning, see below)".
2. Cross-domain row, Result cell: replace "recall 0.852" with "recall 0.852 [0.778, 0.908] (only because the D-ZEN threshold is 0.063, so nearly everything alarms)".
3. Variant B row, Verdict cell: replace "below the recall gate even when seen" with "**FAIL** (X3 recall 0.711 < 0.75; X2 and false alarm pass); seen-domain, not a generalisation claim".
4. Add a row: "Secondary D-M18K (healthy only, one farm) | S2 photo false alarm <= 15 % | variant A 0.956 (43/45 photos), 3/3 blocks flagged | **FAIL**". Add a line under the table: "SECONDARY: S1 INCONCLUSIVE (also: 5/5 healthy D-HF clusters flagged by A), S2 FAIL, S3 not built."
5. Under "What this means in plain words", replace "It learned what 'healthy in the Zenodo cabin' looks like, not what mold looks like." with "The selected model (C5) learned what 'healthy in the Zenodo cabin' looks like. It flags healthy M18K beds even though M18K was in its training data (VAL mean score 0.90, CV out-of-fold 0.59), and this was visible before the test was opened. Some other candidates did not show this (C3 out-of-fold M18K mean 0.006), so the cross-domain failure belongs to this model and selection rule, not to learned detectors in general."
6. Under "Selection", replace "CV could not choose between candidates; selection was essentially by size." with "The pre-registered metric (pooled AUC, dominated by Zenodo) could not separate the candidates, so selection was by size. Per-source CV results did separate them: C5 was among the weakest on D-HF (AUC 0.818 against 0.916 for C3) and on healthy M18K. A future protocol should gate selection on per-source performance."
7. Under "Honest limits", add:
   - "`DEVIATIONS.md` was amended (item 8) after FROZEN.txt was written, so its sha256 no longer matches FROZEN.txt or PRETRAIN-HASHES.txt. The frozen version is commit 27d76cc (sha256 4c9ad8cf...). Items 1-7 are byte-identical to it."
   - "The v2.2 baseline was written to a second output folder after the first harness run produced unparseable output. The v2.2 code hashes are unchanged and no baseline verdict was visible from run 1. The run-1 harness code was not kept, and `baseline-v22-run-1/NOTE.txt` ('no rerun') is superseded by DEVIATIONS item 8."
   - "D-ZEN clusters are mostly single photos (2,351 of 2,729), file numbers are sequential within class folders, and adjacent frames fall in different splits. Near-frame leakage is checked only by the embedding test."
   - "M3 source shortcut: in training, D-HF is mostly mold and D-M18K is all healthy, so S1 and S2 are weakened evidence."
8. In `00-protocol/DEVIATIONS.md`, change the header to "items 1-7 written ... BEFORE any model was trained; item 8 written after locked scoring".
