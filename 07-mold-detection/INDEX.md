# Mold detection: Index
Part of Final-FYP (see ../INDEX.md). Laptop-side software only: view camera photos, split into grid cells, compare RGB over time, flag mold, log.
Hard rules: no compiling, uploading or touching any Arduino/ESP32 board. Received files are read-only. All new code lives here.
Last updated: 2026-12-17 (autonomous run, deadline Fri 2026-12-18 19:06 UTC).

## Status in one paragraph
**The v2 time-lapse detector (molddet2) is designed and verified on synthetic data only. The photo check was tuned and evaluated on public real photos only (negative result, never verified on synthetic data). Neither is validated, and the photo check fails to discriminate on public real photos** (held-out HF: SUSPECT 4/40 no-mold vs 2/57 green-mold and 6/74 pooled mold; AUC about 0.6, interval spans 0.5). All numbers: `../14-review-fixes/results-register.md`.

Design v1 was built and evaluated (`molddet`), then an Opus critic judged the design not ready (3 Critical). Design v2 fixes the five main points; `molddet2` implements it (v2.2 after an Opus code review and a pre-registered CAM3 test). All labels on the real photos are AI-made with small independent spot checks. Real-chamber accuracy is NOT proven: nothing here uses a real mold time-lapse.

| Folder | Contents | Status |
|---|---|---|
| `00-requirements/` | What the docs require of mold detection, camera constraints | done |
| `01-sample-data/` | samples.md, 3 search reports, shortlist.md, `downloads/` (HF Trichoderma 291 JPG; Mendeley: only a partial 207 MB zip that fails the integrity test; Marven to provide a valid zip, reserved as untouched test set) | HF done, Mendeley incomplete (unusable) |
| `02-design/` | `plan.md`, `design.md` (v1), `design-review.md` (critic), `design-v2.md` | v2 done |
| `03-code/` | `molddet/` (v1 baseline), `molddet2/` (v2), `synth/`, `evaluate.py`, `evaluate2.py`, `hf_check.py`, `profile_hf/`, `configs/` | built; evaluation running |
| `04-tests-and-results/` | synthetic evals, HF colour profile, HF smoke/check reports, `hf-labels/` (labels and checks), `synthetic-v2-data/` (generated images, git-ignored, about 660 MB) | in progress |
| `05-reports/` | Code review, diagnosis, fix reports v2.1/v2.2, FYP chapter draft | in progress |
| `06-integration/` | Camera frame-stream reader into the detector, static viewer (48 tests, 99% coverage) | done |

## Key results so far (all synthetic or AI-labelled, see caveats in each report; synthetic = verification, not validation)
- v1 default settings: 4 of 5 no-mold scenarios raised false alarms; after one in-sample tuning change recall was 0.73 (cobweb 0.42). On the 17-day no-mold run v1 gave about 3.7 false-alarm episodes per week and caught 16/36 mold events (teal and cobweb 0/9 each).
- Real photos (labels-clean, 27 usable one-per-scene images): v2 green rule fired on 10/11 green and 9/16 no-mold photos (after the v2.0 review fix; 13/16 before; the earlier "11/11" was the no-size-filter row, wrong), so the rule alone is not specific on single photos.
- Label quality: Opus spot checks agreed 90% (yes) and 85% (no); re-check found 19 of 148 (about 12.8%) of the first "no/unsure" images actually show mold. The 291 photos form only 28 distinct scenes.

- v2 on fresh synthetic (CAM2, tuned on CAM1 only): 0 false alarms, green 8/8, cobweb 0/4 (overall 8/12), but 34% frames suppressed.
- v2.1 on CAM3-5 (pre-registered, one scoring): 0 false alarms in 41 camera-weeks, green/teal 18/18 (median delay 4 h), cobweb WATCH-only 22/25; FAILED 3 criteria (engine crash, DEGRADED on daily watering, mushroom label on soft cobweb).
- v2.2 regression re-score on the same CAM3-5 (NOT independent): all 3 fixed; PAUSED share still about 40% of healthy frames (relabel of suppression). 304 tests at the time; the suite is 338 now.
- Cobweb by colour/shape alone is not realistic at this resolution: reported as a known limit, WATCH-only 'white anomaly'.

## Photo check (single photo, added 2026-12-18)
NORMAL / SUSPECT / CANNOT_JUDGE from one photo, regions drawn, never an alarm: `python -m molddet2.photocheck PHOTO --out DIR` (03-code/molddet2/photocheck.py, README in 03-code). Report `05-reports/photo-check-report.md`, results `04-tests-and-results/photocheck/`. Held-out HF scenes (seen during rule design, so not unseen): SUSPECT on no-mold 4/40 (10 %), green mold 2/57 (3.5 %; 1 of 6 scenes), pooled mold 6/74 (8.1 %): no demonstrated discrimination (scene-cluster AUC 0.60, 95 % 0.48 to 0.69). M18K 0/75 SUSPECT is silence on one farm (5 time-lapse blocks; block-level upper bound 52 %), not discrimination; its photo-level CI 0-4.8 % is too narrow. Old single-photo green rule fired on 49/75 healthy. 338 tests pass (this suite, 03-code). Scene analysis: `../14-review-fixes/analysis/scene-analysis.md`; untouched test protocol: `../14-review-fixes/untouched-test-protocol.md`.

## Labels (04-tests-and-results/hf-labels/)
`labels-01..10.csv` (Haiku first pass), `labels-merged.csv`, `spotcheck-*.md` (Opus), `recheck-1..5.csv` (Sonnet), `labels-clean.csv` + `labels-clean-summary.md` (final, with dup groups). Status of every label: AI-labelled, unverified by a human.

## Helper register
| Helper | Model | Job | Output | Status |
|---|---|---|---|---|
| req | Sonnet | Requirements from the docs | 00-requirements/requirements.md | done |
| samples | Haiku | Catalogue sample images | 01-sample-data/samples.md | done |
| search x3 | Haiku/Sonnet | GitHub/HF, Kaggle/Roboflow, papers | 01-sample-data/search-*.md | done |
| synth | Sonnet | Synthetic generator (9 scenarios) | 03-code/synth | done |
| designer v1 | Opus | Algorithm design | 02-design/design.md | done |
| profiler | Sonnet | Colour profile of HF photos | 04-tests-and-results/hf-colour-profile.md | done |
| builder v1 | Sonnet | molddet v1 + eval | 03-code/molddet, synthetic-evaluation.md | done |
| critic | Opus | Adversarial design review | 02-design/design-review.md | done |
| labelers x10 | Haiku | First-pass image labels | hf-labels/labels-NN.csv | done |
| spot-checkers x3 | Opus | Independent label checks | hf-labels/spotcheck-*.md | done |
| rechecks x5 | Sonnet | Re-check 148 no/unsure images | hf-labels/recheck-N.csv | done |
| cleaner | Sonnet | Clean labels, dup groups | hf-labels/labels-clean.* | done |
| designer v2 | Opus | Redesign with 5 fixes | 02-design/design-v2.md | done |
| builder v2 | Sonnet | molddet2 | 03-code/molddet2 | done |
| synth v2 + eval | Sonnet | 17-day run, 36 mold runs, evaluate2 | 03-code/synth, evaluate2.py | done |
| integration (WP4) | Sonnet | Frame-stream reader | 06-integration/ | done |
| evaluator | Sonnet | Tune CAM1, freeze, test CAM2 | synthetic-v2-evaluation.md | done |
| code reviewer | Opus | Review molddet2 vs design v2 | 05-reports/code-review-v2.md | done |
| fixers v2.1, v2.2 | Sonnet | Fix review and diagnosis findings | 05-reports/fixes-v2.1.md, fixes-v2.2.md | done |
| synth v2b, v3 | Sonnet | Card, casing, mushroom data; CAM3-5 set | 04-tests-and-results/synthetic-v2b/v3-README.md | done |
| diagnosis | Opus | Why cobweb missed and 28% degraded | 05-reports/diagnosis-cobweb-suppression.md | done |
| scorer CAM3 + regression | Sonnet | Pre-registered v2.1 score; v2.2 re-check | synthetic-v3-evaluation*.md | done |
| report writer | Sonnet | FYP chapter draft | 05-reports/mold-detection-report.md | done |
| report auditor | Opus | Check every number, fix 8 errors, verify commands | 05-reports/report-audit.md | done |

## Open decisions (not ours)
Ameer: lock white balance and exposure in camera firmware; add black/white reference card; log casing and watering events; hourly capture. Marven: drop Mendeley zip; human check of the test split of labels.
