# Final independent audit: 07-proof-of-concept locked run and the documents built on it

Auditor: Opus, 2026-12-19. Read-only, except for this file. I did not run `poc_score.py --locked`, did no scoring and no training, and opened no TEST image. I read `split.csv` metadata and the TEST scores already in `locked-run-1/per-photo.csv`. I ran the unit tests with `-I -B -p no:cacheprovider`, so no files were written: **22 passed**.

## Verdicts per question
| Q | Topic | Verdict |
|---|---|---|
| 1 | Order and integrity | **PASS** |
| 2 | Numbers | **PASS** (every number matches; one wording issue is listed under Q3) |
| 3 | Honesty | **PASS-WITH-ISSUES** |
| 4 | Left-open items | **PASS-WITH-ISSUES** (two that matter for an examiner are not on the helper's list) |
| 5 | Shortcut and leakage | **PASS-WITH-ISSUES** (no leak found; two framing gaps) |

## Q1. Order and integrity: PASS
- **Hashes before the run.** Commit `9d8b0c0` (00:08:26) added PRETRAIN-HASHES.txt. `git ls-tree 9d8b0c0` holds no `locked-run-1`. `run.log` starts at 00:08:27, and `locked-run-1` was committed in `3b63212` (00:18:01).
- **Hashes still match the files on disk.** All 12 lines in PRETRAIN-HASHES.txt match:
  - PROTOCOL.md, the 3 code files, the test file and requirements.lock (paths relative to 07);
  - split.csv, leakflags.csv, v3lib.py and the two v3 comparison result.json files (paths relative to 15-mold-v3);
  - the weights file (`773525d5…`, re-hashed from the HF cache; it equals `meta.weight_sha256`).
- **Nothing in 07 changed after the hash commit.** `git diff 9d8b0c0 HEAD -- 07-proof-of-concept` lists only the 4 new locked-run-1 files. The report edits (fb5e769) touch only files outside 07. The working tree is clean for 07.
- **`locked-run-1/SHA256SUMS` matches.** All 3 files are OK.
- **Exactly one run.** There is one `locked-run-*` folder. The code refuses any second one (`locked_run_guard`, which globs `locked-run-*`). It writes result.json before per-photo.csv.
  - Residual risk, already disclosed: timestamps are local and self-asserted, with no push. A deleted earlier run cannot be ruled out externally. The 1-second gap between the hash commit and the run start, and a single 569 s log, are consistent with one run.
- **Review HIGH defects are fixed.**
  - H1: the rank text in section 4 is now "5th largest" for D-ZEN and "3rd largest" for D-MEND, and is tested by `test_threshold_rank_text_matches_code`.
  - H2: `has_both_sides` guards both the de-leak summary and the de-leak verdict, the de-leak text is in section 5 item 5, and `test_summarize_deleak_one_side_empty_does_not_raise` covers it.
  - H3: section 3 now discloses the dry run, and section 9 has the written predictions.
  - M1 to M4, M6, L1 to L3 and L7 are also done. M5 (push) was not done; this is disclosed in section 9.

## Q2. Numbers: PASS
I recomputed from `per-photo.csv` and `split.csv`:
- clusters by `cluster_key`, mean photo score per cluster, threshold `t` from result.json, alarm when the score is > t, AUC by Mann-Whitney;
- all 15,093 rows are TEST; `cluster_key` and `cls` match split.csv with 0 mismatches.

| Item | Recomputed | result.json |
|---|---|---|
| D-ZEN N=all | 652 pos / 167 neg clusters; AUC 0.998953; recall 650/652; false alarm 6/167; photo false alarm 7/213 | identical |
| D-MEND N=all | 128 / 89; AUC 0.782391; recall 24/128; false alarm 4/89 | identical |
| D-HF N=all | 4 / 5; AUC 0.35; 0/4; 0/5 | identical |
| M18K photo alarms (N=20 s0-4; N=50 s0-4; all) | 32, 34, 36, 37, 38 / 28, 32, 35, 33, 38 / 35 (of 45) | identical |
| M18K block alarms | N=20: 3/3 for all seeds; N=50: 2, 2, 3, 3, 3; all: 2/3 | identical |

**Every PoC number is checked against result.json** in:
- POC-REPORT tables 1 and 4 and section 5;
- the FINAL-REPORT PoC section;
- skeleton 7.8, 12 and 13;
- HANDOFF line 51.

What was checked:
- AUC, CIs, worst-seed lower bounds (0.990 / 0.991 / 0.998 and 0.55 / 0.60 / 0.72);
- the means at N = 20/50;
- the M18K range of 62 to 84 %;
- C1 0.43 [0.35, 0.50] and C2 0.82 [0.79, 0.84], recall 0.66, false alarm 0.08, bb 0.22;
- variant A on D-ZEN (1.000; recall CI [0.994, 1.000]; false alarm 0.066 [0.033, 0.115]);
- variant A on D-MEND (0.625 [0.548, 0.699], recall 0.852, false alarm 0.820);
- variant B (0.893 [0.843, 0.937], recall 0.711 [0.624, 0.788], false alarm 0.090);
- v2.2 (942 CANNOT_JUDGE; 127/143 and 81/91).

**No numeric mismatch.** Only one item is outside the audited documents: `15-mold-v3/INDEX.md` gives the ZEN false alarm as "~0.04-0.05", but the N = 50 mean is 0.057. It is cosmetic.

## Q3. Honesty: PASS-WITH-ISSUES
These are in good shape:
- "No real chamber" is stated in every document.
- The MEND FAIL always sits beside the ZEN PASS.
- The M18K false alarms appear in POC-REPORT, FINAL-REPORT, skeleton 7.8 and 12, and the handoff.
- The AUC ~1 shortcut caveat is in POC-REPORT section 3, skeleton 7.8 and 12, and the FINAL-REPORT limits.
- The v3-TEST-seen not-blind disclosure is in POC-REPORT, FINAL-REPORT and skeleton 7.8 and 12.

What is missing is listed in the defects below.

## Q4. Helper's left-open items
| Item | Matters to an examiner? |
|---|---|
| Hardware tasks kept (bench logs, pull-down, compile check) | **Yes, keep them.** They are the examiner's top gap and are now correctly marked "control box only, not mold". |
| Skeleton 7.2 and 7.4 wording (CAM1-5, reference card) | **Low.** CAM1-5 are synthetic cameras and 7.4 says so. The bigger stale item, 7.3, is not on the helper's list (D1). |
| Section 7 foregrounds v2.2 | **Medium.** It is acceptable only if section 7 says plainly which detector is the delivered, brief-compliant one and that v3 and the PoC are exploratory and use a CNN. Fixed by D3. |
| Ameer table (handoff section 1 has no 15-mold-v3 row; date 12-18) | **No** (not an examiner document). It is a nice-to-have. |

## Q5. Shortcut and leakage: PASS-WITH-ISSUES
- **D-ZEN split is interleaved, not "later photos".** By file-number order, 198 of 213 healthy TEST photos have a TRAIN frame within ±2.
  - I checked whether this inflates the result: at N = all, the median healthy TEST score is 7.13 with a ±1 TRAIN neighbour and 7.18 without one (169 vs 44 photos). At N = 20 it is 8.27 vs 8.38. So there is no measurable near-frame advantage, and N = 20 (about 3 % of bank photos) gives the same PASS.
  - It is still not a leak, but the PROTOCOL question ("flag disease on that site's *later* photos") was not tested as worded. TEST is contemporaneous with the bank. See D8.
- **C2 = 0.82.** A bank that knows nothing of Zenodo still separates Zenodo disease. So Zenodo disease photos are globally unusual (session, light, framing). This supports the shortcut caveat; the caveat must stay.
- **M18K.** The bank comes from 5 time-lapse blocks and TEST is 3 other blocks. 62 to 84 % of photos alarm. The most plausible reading, which I have not verified because I did not view images, is that normal crop development between blocks triggers a healthy-only bank. This is the most deployment-relevant negative, and the documents call it only "false alarms high". See D9.
- The de-leak removed 11 ZEN clusters and 1 MEND cluster, and the verdicts are unchanged. Same-bag leakage would favour MEND, which still FAILs. I found no other leak path: TEST rows were read only in locked mode, the threshold is VAL-only, and the bank is TRAIN-healthy only.

## Defects, ranked, with replacement text

### HIGH (fix before the thesis is written from the skeleton)

**D1. Skeleton 7.3 contradicts 7.8.** It says "Mendeley [23] download incomplete, unused", and Zenodo is absent. The PoC and v3 are built on both. Replace the clause "Mendeley [23] download incomplete, unused." with:
> Zenodo Agaricus disease set (controlled cabin; healthy plus bacterial blotch, cobweb, dry bubble, wet bubble), CC BY 4.0 [cite]; Mendeley mushroom-bag set (healthy, single- and mixed-infected bags, other species and camera) [23], CC BY 4.0, used in v3 and in the proof of concept (7.8).

**D2. Skeleton section 7 omits the supervised v3 verdict and reuses the name "v3" for the healthy-only detector.** Only flattering v3 numbers appear: A in-domain 1.000 and B 0.893. The pre-registered "Overall: NOT PASSED" is missing, as are the cross-domain FAIL (AUC 0.625, false alarm 0.82), the B FAIL (recall 0.711 < 0.75) and the M18K S2 FAIL (95.6 %). Insert before 7.8:
> 7.8a Supervised learned detector (v3; source 15-mold-v3/04-reports/FINAL-REPORT.md, locked-run-1, scored once). Pre-registered overall verdict: NOT PASSED. In-domain Zenodo (variant A): cluster AUC 1.000, a shortcut warning (one cabin, one light, class-wise sessions). Cross-domain Mendeley (variant A): FAIL, AUC 0.625 [0.548, 0.699], false alarm 0.82. Mendeley seen-domain (variant B): FAIL, recall 0.711. M18K healthy time-lapse: S2 FAIL, 95.6 % of photos flagged. The in-domain result may not be quoted without the cross-domain FAIL.

Then rename 7.8 "(v3; …)" to "(healthy-only proof of concept, after v3; …)". Apply the same rename in the abstract placeholder, 11 and 12 ("v3 healthy-only recipe" becomes "healthy-only recipe").

**D3. Undeclared departure from the brief.** Skeleton 1.4, R6 and 7.1 say "no CNN". v3 (EfficientNet-B0) and the PoC (frozen ResNet50 features) are CNNs, and no document declares this. Add to 7.4, after "Declare departures:":
> v3 and the proof of concept use pretrained CNNs (EfficientNet-B0; frozen ResNet50 features), which the brief's "no CNN" requirement (R6) excludes; they are exploratory public-data studies outside R6, not the delivered detector, which remains the RGB grid-cell v2.2.

### MEDIUM

**D4. C1 is called "below chance" while its CI touches 0.5, and C2 is ignored.** C1 is AUC 0.43 [0.351, 0.504].
- POC-REPORT section 3, replace "A bank from another site scores below chance (C1)" with:
  > A Zenodo bank scored on Mendeley is no better than chance (C1, AUC 0.43, 95 % CI 0.35-0.50)
- POC-REPORT section 5, replace "A bank built at one site scored below chance at another." with:
  > A bank built on the cabin data set was no better than chance on the bags (AUC 0.43, 95 % CI 0.35-0.50); the reverse direction reached 0.82 only because the cabin diseases stand out to almost any bank.

**D5. The VAL dry-run disclosure is missing in every document except PROTOCOL.** In POC-REPORT, line 20 ("predictions … all came true") reads as forecasting skill.
- Replace it with:
  > The predictions in PROTOCOL section 9 were written before TEST scoring but after a VAL dry run of the same code had shown VAL metrics for all domains, seeds and controls; they came true. They show the TEST run behaved like VAL, not independent foresight.
- In POC-REPORT section 3 "Not a blind test", FINAL-REPORT (line 38) and skeleton 7.8, after "not blind", add:
  > ; a VAL dry run of the same code was seen before the protocol was frozen.

**D6. POC-REPORT section 2 overclaims.** Replace "works in that setting, and the supervised model is not needed there." with:
> met its pre-registered gates in that setting (possibly helped by acquisition shortcuts, section 3); no claim is made that it replaces the supervised model.

**D7. The skeleton abstract and conclusion soften the outcome.**
- Abstract: replace "passes on one controlled cabin data set and fails or is inconclusive on the others" with:
  > meets its gates on one controlled cabin data set (AUC near 1, possibly an acquisition shortcut), fails on mushroom bags, is inconclusive on a small green-mold set and alarms on most healthy photos of a time-lapse set
- Section 13: replace "recipe works on one controlled cabin data set with about 20 healthy photos" with:
  > recipe met its gates on one controlled cabin data set with about 20 healthy photos (possibly via acquisition shortcuts)

### LOW
- **D8.** PROTOCOL section 0 asks about "later photos", but D-ZEN TEST is interleaved with the bank. In POC-REPORT section 3, add:
  > - Zenodo TEST photos are interleaved in capture order with the bank photos (not later in time), so this is not a test of a bank aging over a cycle.
- **D9.** POC-REPORT section 3, M18K bullet, append:
  > TEST blocks are other time points of the same crop, so normal growth between blocks may be what triggers the alarms (not verified).
- **D10.** FINAL-REPORT last paragraph: the logic is wrong (a same-site failure is not a carry-over failure). Replace "The cross-domain failure and the same-site MEND failure show that a model or bank from public photos does not carry over to another site;" with:
  > The cross-domain failure shows that a model from one public data set does not carry over to another, and the same-site Mendeley failure shows that even a bank built at the target site was not enough there;
- **D11.** HANDOFF line 56 is stale: Mendeley was downloaded and used. Replace it with:
  > - (Done: the Mendeley set was downloaded and used in the public-data proof of concept.)
- **D12.** HANDOFF line 51 has no not-blind clause and conflates the two v3 detectors. Replace "v3: a public-data proof of concept (healthy-only detector passes …elsewhere)" with:
  > v3 supervised: in-domain near-perfect, cross-domain FAIL, overall NOT PASSED; healthy-only proof of concept: meets its gates on one controlled Agaricus cabin data set with about 20 healthy photos (approach chosen after the v3 results were seen), fails on bags, inconclusive or high false alarms elsewhere
- **D13.** HANDOFF: the date is 2026-12-18 and section 1 has no `15-mold-v3/` row. This is optional.

## Final verdict (for the lead to relay)
The locked proof-of-concept run is clean: the hashes were frozen before the run and still match, there is exactly one run, all review HIGH defects were fixed, and every reported number recomputes exactly from per-photo.csv. The documents are honest on the main points (no real chamber; MEND FAIL beside ZEN PASS; M18K false alarms; not blind). But the report skeleton still needs three HIGH fixes before thesis text is written from it: it calls Mendeley "unused", drops the supervised v3 "NOT PASSED" verdict, and does not declare the CNN departure from the brief. It also needs medium fixes: C1 is called "below chance" while its CI reaches 0.5, and the VAL dry run is disclosed only in PROTOCOL. **Overall: PASS-WITH-ISSUES.**
