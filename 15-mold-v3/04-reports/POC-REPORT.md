# Proof-of-concept report: healthy-only mold detector on public data, 2026-12-19
Decision (Marven, 2026-12-18): no real chamber will ever be tested. This FYP part is a proof of concept on public data only. Numbers are copied from `07-proof-of-concept/locked-run-1/result.json` (one locked run; v3 rows from `03-results/locked-run-1/result.json`, not rescored). Timestamps are self-asserted, not externally anchored. Nothing pushed or sent. Method and gates: `07-proof-of-concept/PROTOCOL.md`.

**Setup.** Healthy-only PatchCore-style detector (frozen ResNet50, memory bank of N healthy TRAIN photos of one dataset, threshold from that dataset's healthy VAL photos, no diseased photo ever seen). Each public dataset stands in for "a new site". Unit = cluster, 95 % intervals as in the protocol. The camera, scene, crop and labelling effects cannot be separated.

## 1. Verdict per domain (N = all unless stated)
| Domain (stand-in for a new site) | N curve (20 / 50 / all) | Cluster AUC [95 % CI] at N = all | Recall [CI] | False alarm [CI] | Verdict |
|---|---|---|---|---|---|
| D-ZEN (Agaricus, one controlled cabin, 4 diseases; 652 disease and 167 healthy clusters) | mean AUC 0.996 / 0.997 / 0.999; worst-seed AUC lower bound 0.990 / 0.991 / 0.998 | 0.999 [0.998, 1.000] | 0.997 [0.989, 1.000] (650/652); N=20/50 means 0.986 / 0.990 | 0.036 [0.013, 0.077] (6/167); N=20/50 means 0.053 / 0.057 | **PASS**. Sufficient N = 20 (meaning 20 or fewer; smaller N not tested) |
| D-MEND (Mendeley, bags, other species and camera; 128 mold and 89 healthy clusters) | 0.646 / 0.713 / 0.782; worst-seed lower bound 0.55 / 0.60 / 0.72 | 0.782 [0.717, 0.843] | 0.188 [0.124, 0.266] (24/128); N=20/50 means 0.12 / 0.19 | 0.045 [0.012, 0.111]; N=20/50 means 0.06 / 0.05 | **FAIL** (AUC < 0.85, lower bound < 0.75, recall < 0.75). N curve: not reached |
| D-HF (green mold, phone photos) | N = 20 and all only (37 healthy TRAIN photos) | 0.35 [0.00, 0.75] | 0/4 [0, 0.60] | 0/5 [0, 0.52] | **INCONCLUSIVE** (4 mold and 5 healthy test clusters). No claim |
| D-M18K (healthy-only time lapse, labels assumed) | n/a | no positives | n/a | Photos alarmed: 78 % (35/45) at N = all, 62 to 84 % across N and seeds; blocks alarmed 2 of 3 at N = all (3 of 3 at N = 20). Threshold from only 2 healthy VAL clusters; per-day analysis impossible (no timestamps) | NOT APPLICABLE. The old S2-style line (photo false alarm <= 15 %) is **not met** (not a gate here) |

Controls (reported, not gated; negative controls expected to behave as predicted before scoring):
| Control | Result | Reading |
|---|---|---|
| C1: ZEN bank scored on MEND TEST | AUC 0.43 [0.35, 0.50]; recall 0/128 | No better than chance, below 0.5 in point value. A bank from another site is useless here, which is what was predicted |
| C2: MEND bank scored on ZEN TEST | AUC 0.82 [0.79, 0.84]; recall 0.66; false alarm 0.08; blue-blotch recall only 0.22 | Well above chance, predicted because Zenodo diseases are very visible to any bank. Still far below the same-site ZEN bank (0.999) |

The predictions in PROTOCOL section 9 were written before TEST scoring but after a VAL dry run of the same code had shown VAL metrics for all domains, seeds and controls; they came true. They show the TEST run behaved like VAL, not independent foresight.

## 2. What it proves
On one controlled Agaricus cabin data set (D-ZEN, one cabin, one light, centred single specimens), a detector set up from as few as 20 healthy photos of the same site separates healthy from four diseases: cluster AUC 0.996 at N = 20, recall about 0.99, false alarm about 0.05, all above the pre-registered gates. So the setup recipe, "collect healthy photos of the site, build a memory bank, set the threshold on held-out healthy photos of the same site", met its pre-registered gates in that setting (possibly helped by acquisition shortcuts, section 3); no claim is made that it replaces the supervised model.

## 3. What it does NOT prove
- **No real chamber.** No chamber, box or chamber camera photo was used and none will be. Nothing here is validated for a real chamber.
- **Mendeley bags are not beds, and the recipe fails there.** Same-site bank, same-site threshold: AUC 0.78, recall 0.19. The recipe is therefore not general; it worked on one data set and failed on the other usable one.
- **Zenodo is a controlled cabin** with probable class-wise capture sessions, so part of the near-perfect score may be a session or lighting shortcut. AUC about 1 may reflect that shortcut, not mold sensitivity.
- **M18K false alarms are high** (78 % of healthy photos, 2 of 3 blocks at N = all). The false-alarm level needed for daily use is not met on this time lapse (its "healthy" labels are assumed, and the threshold rests on 2 VAL clusters). TEST blocks are other time points of the same crop, so normal growth between blocks may be what triggers the alarms (not verified).
- Zenodo TEST photos are interleaved in capture order with the bank photos (not later in time), so this is not a test of a bank aging over a cycle.
- **D-HF is too small** (4 and 5 test clusters) to say anything.
- **Cross-domain transfer fails.** A Zenodo bank scored on Mendeley is no better than chance (C1, AUC 0.43, 95 % CI 0.35-0.50), and the v3 supervised model trained on Zenodo also fails on Mendeley (AUC 0.625, false alarm 0.82).
- **Drift is untested**: nothing here shows the bank stays valid when light, lens or substrate change.
- **Not a blind test of the approach**; a VAL dry run of the same code was seen before the protocol was frozen. The v3 locked TEST results had been seen before this approach was chosen. The configuration, gates and metrics were frozen before scoring, with self-asserted timestamps, not externally anchored (no push, per project rule).
- Cluster definitions for ZEN and MEND are structural or fallback; same-bag leakage into MEND is probable and only partly checked (the de-leaked rows agree with the main rows).

## 4. Comparison rows (reused, not rescored)
| Row | Cluster AUC | Recall | False alarm |
|---|---|---|---|
| Healthy-only, in-domain D-ZEN (N = all) | 0.999 | 0.997 | 0.036 |
| v3 supervised variant A, in-domain D-ZEN | 1.000 [1.000, 1.000] | 1.000 [0.994, 1.000] | 0.066 [0.033, 0.115] |
| v2.2 colour check, D-ZEN | all 942 test photos CANNOT_JUDGE | n/a | n/a |
| Healthy-only, same-site D-MEND (N = all) | 0.782 | 0.188 | 0.045 |
| v3 supervised variant B, D-MEND seen domain (trained on Mendeley TRAIN) | 0.893 [0.843, 0.937] | 0.711 [0.624, 0.788] | 0.090 |
| v2.2 colour check, D-MEND (photo level) | no separation | flags 127 of 143 mold photos (89 %) | flags 81 of 91 healthy photos (89 %) |
| v3 variant A on D-MEND (cross-domain context only) | 0.625 [0.548, 0.699] | 0.852 | 0.820 |

**Fairness caveat.** The v3 supervised models were trained with labelled mold and disease photos; the healthy-only detector never saw a diseased photo, sets its threshold from healthy VAL photos, and its bank size differs per row. No row-by-row winner is claimed. The comparison only shows that a detector needing healthy photos alone is in the same range as the supervised model on D-ZEN, and clearly below the supervised variant B on D-MEND. Different gates, thresholds and (for v3) different TEST scoring runs apply.

## 5. Recommended thesis wording
> "As a proof of concept on public data, a healthy-only anomaly detector was built from N healthy photos of a data set and its alarm threshold set on held-out healthy photos of the same data set. On one controlled Agaricus cabin data set (Zenodo), N = 20 or fewer healthy photos sufficed to separate healthy from four diseases (cluster AUC 0.996 to 0.999, recall 0.99 to 1.00, false-alarm rate 0.04 to 0.06). The same recipe failed on a second data set of mushroom bags (AUC 0.65 to 0.78, recall 0.12 to 0.19), could not be assessed on a small green-mold set, and raised false alarms on most healthy photos of a time-lapse set. A bank built on the cabin data set was no better than chance on the bags (AUC 0.43, 95 % CI 0.35-0.50); the reverse direction reached 0.82 only because the cabin diseases stand out to almost any bank. These results come from public photographs only; no real growing chamber or chamber camera was tested, near-perfect scores on the cabin data set may reflect acquisition shortcuts, and the approach was chosen after the supervised models' test results had been seen. The work therefore shows that the recipe can work in a controlled setting, not that it works in a real chamber."

Do not write "validated", "works on beds", "detects mold in the chamber" or quote the ZEN PASS without the MEND FAIL and the two controls beside it.

## 6. Source files
`07-proof-of-concept/locked-run-1/result.json` (run hash list `SHA256SUMS`), `07-proof-of-concept/PROTOCOL.md` sections 0, 6, 8, 9, `03-results/locked-run-1/result.json`, `06-better-approach/RANKING.md`.

## Amendment 2026-12-20 (dated; earlier text kept as written)
This qualifies "No real chamber" in section 3. On 2026-12-20 the two chamber cameras worked and photos of the real bed now exist. Two of them were scored informally against the public-photo bank: about 19.7 and 17.6, against a threshold of 8.9. This is the expected domain shift (the bank has never seen this camera, light or bed). It is **not** a disease result, a false-alarm rate or a test of the system. All results and the wording in section 5 are unchanged; "no real
growing chamber or chamber camera was tested" still applies to them.
