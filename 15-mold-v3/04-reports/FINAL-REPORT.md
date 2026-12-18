# Mold v3 final report, 2026-12-18
All timestamps are self-asserted, not externally anchored. Test photos were scored once (`03-results/locked-run-1`, commit 9782f9c). Nothing pushed or sent.

## Verdict (pre-registered lines, always read together)
| Line | Gate | Result | Verdict |
|---|---|---|---|
| IN-DOMAIN, D-ZEN TEST, variant A (Agaricus, white light, one cabin) | cluster AUC >= 0.95, lower >= 0.90; recall >= 0.90 with false alarm <= 0.10; per-class recall >= 0.80 | AUC 1.000 [1.000, 1.000]; recall 1.000 [0.994, 1.000]; false alarm 0.066 [0.033, 0.115]; recall bb 0.970, cw 0.964, db 0.907, wb 0.978 | PASS on P1-P4 gates (new photos not matched to any training specimen, same cabin; false-alarm upper bound 0.115 exceeds 0.10; macro-F1 not computed). AUC 1.000 is a shortcut warning |
| CROSS-DOMAIN, D-MEND TEST, variant A (other species, bags, other camera) | AUC >= 0.85, lower >= 0.75; recall >= 0.75; false alarm <= 0.20 | AUC 0.625 [0.548, 0.699]; recall 0.852 [0.778, 0.908] (only because the D-ZEN-set threshold is 0.063, so nearly everything alarms); false alarm 0.820 [0.725, 0.894] | **FAIL** |
| D-MEND seen-domain, variant B (trained on Mendeley TRAIN) | not a generalisation claim | AUC 0.893 [0.843, 0.937]; recall 0.711 [0.624, 0.788]; false alarm 0.090 | **FAIL** (recall 0.711 < 0.75), even though the domain was seen |
| Secondary S1, D-HF (green mold, phone photos) | S1 | 4 mold and 5 healthy clusters only; all 5 healthy clusters flagged by variant A | INCONCLUSIVE |
| Secondary S2, D-M18K healthy-only time-lapse | photo false alarm <= 0.15 | variant A flags 95.6% of photos and 3 of 3 blocks (B: 31.1%) | **FAIL** |
| Secondary S3 | | not built | not run |

**Overall: NOT PASSED.** The in-domain result may not be quoted without the cross-domain FAIL beside it.

## What this means in plain words
- On the controlled Agaricus cabin photos the detector separates healthy from mold and all four diseases almost perfectly. The old v2.2 colour check cannot judge those photos at all (all 942 test photos CANNOT_JUDGE).
- It does not carry over to a new species, camera and setting. Variant A flags 82% of healthy Mendeley bags, and also flags healthy HF and M18K photos (M18K healthy mean score 0.61 against 0.05 for Zenodo healthy). The chosen model (C5) learned what "healthy in the Zenodo cabin" looks like, not what mold looks like; this was already visible before the test: C5 scored M18K healthy at 0.59 out of fold and 0.90 on VAL, and was among the weakest on D-HF in CV (AUC 0.818 vs 0.916 for C3).
- Even trained on Mendeley (B), recall is 0.71. The v2.2 check on Mendeley flags 89% of healthy and 89% of mold photos, so it does not separate them either.
- An AUC of 1.000 in-domain is a warning sign of acquisition shortcuts (one cabin, one light, class-wise sessions), not proof of reliability.

## Selection
Eight candidates, 5-fold cluster CV on the variant A pool. Pooled cluster AUC 0.9991 to 0.9999 for all eight, so the pre-registered tie rule (within 0.005, then fewer parameters) selected C5 EfficientNet-B0 (4.0M parameters). The pre-registered pooled metric could not choose between candidates, so selection was by size; per-source CV (M18K, D-HF) did separate them, and the rule did not use it.

## Honest limits and deviations
- `00-protocol/DEVIATIONS.md` items 1 to 8, including: dHash unusable on Zenodo and M18K (duplicate control by specimen IDs and an embedding check; 13 of 1,302 test photos flagged, de-leaked rows are in result.json and change nothing); D-HF has 4 and 5 test clusters; Mendeley same-bag leakage inflates variant B only; the v2.2 baseline harness failed once (disclosed) and was rerun from fixed code (`baseline-v22-run-2`).
- D-M18K labels are assumed healthy; D-HF labels are AI-made; D-HF licence Apache-2.0, Zenodo CC BY 4.0, Mendeley CC BY 4.0 as recorded, M18K image licence unconfirmed (local use only).
- The in-domain data is a controlled enclosed cabin. It says little about open chamber beds.

- DEVIATIONS.md was edited after scoring (item 8 appended); its frozen version is commit 27d76cc, so its hash in FROZEN.txt no longer matches the file. Baseline run-1 left a second output folder (`baseline-v22-run-1`, unusable). D-ZEN clusters are mostly single photos (2,351 of 2,729) and sequential frames can sit in TRAIN and TEST; near-frame leakage is checked only by the embedding test. Source shortcuts (cabin, lighting, session) are not excluded. P4 macro-F1 not computed. The Opus audit is `05-reviews/opus-final-audit.md`.

## What still needs real chamber photos
Human-labelled photos from the real chamber camera (healthy and each disease, several beds, several days and lighting conditions, split by bed or day). Without them the system cannot be called good enough for the chamber. With them, fine-tune the existing model on a TRAIN part and test on held-out beds. The cross-domain failure is the argument for collecting them.
