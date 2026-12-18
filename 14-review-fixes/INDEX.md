# 14-review-fixes: fixes for the independent academic review (12-academic-review/review.md)
Date 2026-12-18. Scope: only what software and documents can fix. Nothing needing the board, Ameer or human labels is faked; see `remaining-human-items.md`.

| File | Contents | Review ids |
|---|---|---|
| `results-register.md` | one table of every headline number, with unit, dataset, real/synthetic, label source, source file, independence | M1 |
| `analysis/` | `scene_analysis.py` (+ json/md outputs): within-HF comparison, scene-level exact intervals, cluster bootstrap, ROC/AUC, M18K per block; `untouched_score.py` | C3, H4, H5 |
| `untouched-test-protocol.md` | pre-registered untouched test (Mendeley, real chamber photos), minimum recall, max false-SUSPECT, FAIL conditions, hashes | H1, H2 |
| `reproduce/` | `reproduce.sh {tests-fast,tests-mold,rescore,analysis,hashes,data,all}`, `rescore_photocheck.py` | M5, L7 |
| `licences.md` | HF and M18K licences quoted, what is and is not confirmed | M8 |
| `remaining-human-items.md` | checklist of items needing Marven, Ameer, the board, human labels, a git commit | C1, C2, C4, H3, H6, M6-M10 |
| `CHANGELOG.md` | every file edited and why | all |

Headline: mold detection is designed and verified on synthetic data, not validated, and does not discriminate on public real photos (held-out HF: SUSPECT 4/40 no-mold vs 6/74 mold; AUC 0.60, 95 % 0.48 to 0.69). Pinned versions: `requirements.lock` in each package folder.
Run everything quick: `bash 14-review-fixes/reproduce/reproduce.sh all` (about 20 s; the 338-test mold suite is `tests-mold`).
