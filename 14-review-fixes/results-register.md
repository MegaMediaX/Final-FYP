# Results register (review item M1): one table of every headline number

Date 2026-12-18. Every INDEX file and report should copy numbers from here. Last verified by re-running the suites or recomputing from the cited file; "Verified" says how. Unit of analysis matters: a photo-level interval is NOT a scene-level one.
Key to "Indep.": yes = data independent of design/tuning; NO = same project generated/saw the data or labels; n/a = not a rate.
Key to "Label source": AI = labelled by AI helpers, no human check; gen = generator ground truth; assumed = assumed, not checked.

## A. Real-image results (read these first)
| # | Quantity | Value (95 % CI) | Unit of analysis | Dataset | Synthetic/real | Label source | Source file | Indep.? | Verified |
|---|---|---|---|---|---|---|---|---|---|
| A1 | Photo-check SUSPECT on HF no-mold, held-out | 4/40 = 10.0 % (2.8 to 23.7 %, photo level, too narrow) | photo (11 scenes) | HF Trichoderma (oyster, phone) | real | AI | photocheck/per-photo-held.csv | NO (scenes seen in rule design, H1) | recomputed 2026-12-18 |
| A2 | SUSPECT on HF green mold, held-out | 2/57 = 3.5 % (0.4 to 12.1 %) | photo (6 scenes) | HF | real | AI | same | NO | recomputed |
| A3 | SUSPECT on HF dark/ambiguous mold, held-out | 4/17 = 23.5 % (6.8 to 49.9 %) | photo (2 scenes) | HF | real | AI (14 dark_ambiguous + 3 black) | same | NO | recomputed |
| A4 | SUSPECT on HF pooled mold, held-out | 6/74 = 8.1 % (3.0 to 16.8 %) | photo (8 scenes) | HF | real | AI | same | NO | recomputed |
| A5 | Scene-level any-SUSPECT: green / pooled mold / no-mold | 1/6 (0.4 to 64.1 %); 3/8 (8.5 to 75.5 %); 3/11 (6.0 to 61.0 %) | scene | HF | real | AI | 14-review-fixes/analysis/scene-analysis.json | NO | script |
| A6 | Rate difference mold minus no-mold (scene-cluster bootstrap) | pooled: -18.7 to +10.1 points; green only: -23.0 to +3.6 | scene | HF | real | AI | same | NO | script, seed 20261218 |
| A7 | AUC of flagged-area score, mold vs HF no-mold, held-out | 0.60 (scene-cluster bootstrap 0.48 to 0.69); green only 0.58 (0.44 to 0.67) | photo, CI over scenes | HF | real | AI | same | NO | script |
| A8 | Photo-check SUSPECT on M18K held-out | 0/75 (photo-level 0 to 4.8 %, too narrow); block level 0/5 (0 to 52 %) | photo / time-lapse block | M18K Growth sample (Agaricus, farm camera) | real | assumed healthy | per-photo-held.csv; scene-analysis.json | partly (different domain) | recomputed |
| A9 | Old single-photo green rule fired on M18K held-out / HF no-mold / HF green | 49/75 = 65 %; 24/40 = 60 %; 52/57 = 91 % | photo | M18K, HF | real | assumed / AI | photo-check-report.md; per-photo-held.csv | NO | file |
| A10 | v2 green rule on HF, one photo per scene | green 10/11 fired (0.59 to 1.00); no-mold 9/16 (0.30 to 0.80) | scene (one photo each) | HF | real | AI | 04-tests-and-results/hf-check-v2.md | NO | file. The earlier "11/11" is WRONG (no-size-filter row) |
| A11 | Same, all labelled photos | green 127/143 (0.89); no-mold 51/80 (0.64) | photo (duplicates) | HF | real | AI | hf-check-v2.md | NO | file |
| A12 | HF label counts | 160 mold, 80 no_mold, 51 excluded; 291 photos = 28 scenes (upper bound) | photo | HF | real | AI | hf-labels/labels-clean-summary.md | n/a | file |
| A13 | Label quality | spot-check agreement 90 % yes, 85 % no, 45 % unsure; 19 of 148 first-pass no/unsure were mold (12.8 %) | photo (60 spot-checked) | HF | real | AI vs AI | labels-clean-summary.md | n/a | file |
| A14 | Photo-check dev (tuning, optimistic) | healthy 0/75; HF no-mold 5/40; green mold 4/86 (scene recall 1/7); frozen dev scene recall 1.7 % | photo | M18K + HF | real | AI/assumed | per-photo-dev.csv; FROZEN.txt | NO (used for tuning) | file |

## B. Synthetic results (verification of code logic only; self-generated; NOT real rates)
| # | Quantity | Value (95 % CI) | Unit | Dataset | Label | Source | Indep.? |
|---|---|---|---|---|---|---|---|
| B1 | v1 default: no-mold scenarios with false alarms; v1 rate | 4 of 5; 3.7 per week (upper 6.5) | scenario / camera-week | synth v1, v2 | gen | synthetic-v2-README.md | NO |
| B2 | v2 (tuned CAM1, tested CAM2, once): false alarms | 0 in 2.43 camera-weeks per camera, rate [0, 1.52]/wk, one-sided upper 1.23 | camera-week | synth v2b | gen | synthetic-v2-evaluation.md | NO (same generator) |
| B3 | v2 CAM2 green / cobweb | green 8/8, cobweb 0/4; 34 % frames suppressed | event | synth v2b | gen | synthetic-v2-evaluation.md | NO |
| B4 | v2.1 on v3 (CAM3-5, pre-registered, once): false alarms, 3 independent beds | 0 in 7.29 camera-weeks, [0, 0.51]/wk, upper 0.41 | camera-week | synth v3 | gen | synthetic-v3-evaluation.md | NO (seeds only) |
| B5 | Same, all 17 no-mold/card-fault/white runs | 0 in 41.29 camera-weeks, [0, 0.09], upper 0.07 (not independent runs) | camera-week | synth v3 | gen | same | NO |
| B6 | Green/teal detection, median delay | 18/18 (0.81 to 1.00), median 4 h | event | synth v3 | gen | same | NO |
| B7 | Cobweb WATCH (never an alarm) | 22/25 (0.69 to 0.97); 27 of 32 incl. other set | event | synth v3 | gen | same; mold-detection-report.md 8.4 | NO |
| B8 | v2.1 failed pre-registered criteria | 3 (engine crash, DEGRADED on daily watering, mushroom label on soft cobweb) | criterion | synth v3 | gen | synthetic-v3-evaluation.md | n/a |
| B9 | v2.2 regression re-score | all 3 fixed; PAUSED about 40 % of healthy frames (39.8 %, max 53.2 %). NOT independent | frame | synth v3 | gen | synthetic-v3-evaluation-v2.2.md | NO |
| B10 | v3 size | 69 scenarios, 25,272 frames (manifest sum; "24,000" and "25,000" both loose) | frame | synth v3 | n/a | synthetic-v3-data/manifest.csv | n/a |
| B11 | v2b size | 6,432 frames over 2 cameras | frame | synth v2b | n/a | synthetic-v2b-README.md | n/a |

## C. Test suites (re-run 2026-12-18 on this machine; test counts check code logic, not accuracy)
| Package | Tests | Coverage | Notes |
|---|---|---|---|
| 07-mold-detection/03-code (molddet, molddet2, synth, photocheck) | 338 pass (304 old + 34 photo-check) | molddet2 97 %, photocheck.py 96 %, photocheck_eval.py 69 % | about 8-10 min; re-run at end of this fix pass, see CHANGELOG |
| 07-mold-detection/06-integration | 48 pass (verified today) | 99 % | fake streams only |
| 08-control-sim | 85 pass (verified today) | 99.8 % line (473/474) | model of the .ino text, not firmware |
| 09-firmware-review/model-patched | 200 pass (verified today); "198" was before review fixes | 99.7 % | 13 diffs apply (git apply --check), never compiled |
| 10-data-logging | 102 pass (verified today), 21 checks | 98 % | synthetic fixtures |
| 11-wifi-design | 127 pass (verified today); "99" was the 2026-12-17 count | 99 % | mock and spec; board numbers estimated |

## D. Other numbers
| Quantity | Value | Source | Note |
|---|---|---|---|
| Cooler start after boot (R4) | about 2 s of millis() (1.5 to 2.3 s depending on setup overhead; about 3 s with no DS18B20); NOT "about 1 s", NOT "after power-on" | 08-control-sim/docs/opus-fidelity-check.md | corrected in findings.md |
| Frozen config hashes | tuned-cam1.yaml bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d; photocheck-v1.yaml 584ccbf76931177933a25e7285cc3e383cf5c36b1e611dfd618d0b6fe0367393 | FROZEN.txt; sha256sum today | match |
| Mendeley set | INCOMPLETE: partial zip about 207 MB, fails integrity; no results use it | DOWNLOADS.md | |
| M18K | 150-photo sample of 2121, 1580x697, 5 held-out blocks of 15 | DOWNLOADS.md | image licence unconfirmed (licences.md) |

## E. Corrections to carry into the top-level INDEX.md (lead edits that file)
- Line 29: 09 has 200 model tests (not 198). Line 31 (11-wifi) already says 127, correct; the 99 appears only in 11-wifi-design/INDEX.md as a dated history note.
- 07 summary: "Real photos ... 11/11" must read 10/11; mold detection is "designed and verified on synthetic data, not validated; fails to discriminate on public real photos".
- "mold-detection report 304 tests, 97 % coverage": the suite is 338 tests, molddet2 coverage 97 %.
- Mendeley is "incomplete download (unusable)", not "to be dropped in".
