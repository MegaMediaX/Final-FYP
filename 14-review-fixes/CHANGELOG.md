# Change log, review-fix pass (2026-12-18)

Rule kept: no frozen code or config edited (hashes verified identical afterwards); the helpers that wrote this folder did not run git; the lead then committed these files locally (`fb17042` and `45f54f4`, not pushed, so `main` is ahead of `origin/main`). `00-inbox-raw`, `12-academic-review`, `06-deliverables` and `13-iot-architecture` were untouched by the fix helpers; the top-level `INDEX.md` was not edited by them but was edited by the lead (6 lines in `45f54f4`, see the next line).

## New files (14-review-fixes/)
| File | Why |
|---|---|
| INDEX.md, CHANGELOG.md | this folder's map and log |
| results-register.md | M1: single table of every headline number |
| analysis/scene_analysis.py, scene-analysis.json, scene-analysis.md | C3, H4, H5: within-HF comparison, scene-level exact intervals, scene-cluster bootstrap, ROC/AUC, M18K per block. Reads the committed CSVs only; numpy only; sorted-key JSON |
| analysis/untouched_score.py | H2: one-shot scorer with hash checks and fixed PASS/FAIL thresholds |
| analysis/untouched_score.py (2026-12-18, examiner N1/N2) | verdict INCONCLUSIVE when criterion 1 (cluster counts) is not met, per AMENDMENT 1 in untouched-test-protocol.md; new sha256 0dd8e61f...; local only, not pushed |
| untouched-test-protocol.md | H1, H2: untouched sets, minimum recall, maximum false-SUSPECT, FAIL conditions, hashes |
| reproduce/reproduce.sh, reproduce/rescore_photocheck.py | M5, L7: one-command tests, re-score, analysis and hash checks |
| licences.md | M8: dataset licences quoted |
| remaining-human-items.md | everything that needs the board, Ameer or human labels |

## Edited existing files
| File | Why |
|---|---|
| 07-mold-detection/05-reports/photo-check-report.md | C3/H1/H2/H3/H5/M2/M3/M4: status statement, declarations, within-HF and scene-level tables, "dark/ambiguous", M18K block-level CI, removed "upper bound for recall" |
| 07-mold-detection/05-reports/mold-detection-report.md | C3/H4: status box at top; section 7 reordered (real photos 7.1 first, then "7.2 Verification on synthetic data", old 7.1-7.7 now 7.2.1-7.2.7, old 7.8 now 7.1 with photo-check results); Mendeley statement fixed; v3 frame count 25,272; section 6.1 note on tuning deviation (M11); cross-reference 7.8 -> 7.1 |
| 07-mold-detection/INDEX.md | C3/M1: honest status line, 10/11 not 11/11, Mendeley state, photo-check numbers, test count 338 |
| 07-mold-detection/06-integration/INDEX.md | L4: Run block rewritten for molddet2 with correct relative paths (executed on a fake stream in scratch) |
| 07-mold-detection/01-sample-data/downloads/DOWNLOADS.md | M8: HF licence quoted and curators credited; M18K image licence marked unconfirmed |
| 07-mold-detection/04-tests-and-results/synthetic-v3-README.md | M1: "about 24,000" -> 25,272 (manifest sum) |
| 07-mold-detection/04-tests-and-results/{tuning-log-abandoned, synthetic-evaluation, synthetic-v2-evaluation-v1-baseline, v2-bugs, synthetic-v3-evaluation}.md | L6: superseded/note marker line at top; files not moved |
| 08-control-sim/docs/findings.md | M1: R4 now "about 2 s of millis()"; second read marked done |
| 08-control-sim/docs/traceability.md, 08-control-sim/INDEX.md | M1: "second read pending" -> done |
| 08-control-sim/tests/test_risk_cooler_boot.py, 09-firmware-review/model-patched/tests/baseline/test_risk_cooler_boot.py | L5: docstring added to one test; no logic, name unchanged (renaming would break ids in traceability.md) |
| 10-data-logging/INDEX.md | M9: note that the demo is idealised |
| requirements.lock in 07-mold-detection/03-code, 07-mold-detection/06-integration, 08-control-sim, 09-firmware-review/model-patched, 10-data-logging, 11-wifi-design | M5: pinned versions read from the venvs (new files) |

## Numbers found wrong (and fixed or to fix)
- 07 INDEX "fired on 11/11 green": correct is 10/11 (fixed).
- v3 frames "about 24,000": actual 25,272 (fixed in README; evaluation's "25,000" is rounded).
- findings.md R4 "about 1 s ... after power-on": about 2 s of millis() (fixed).
- Top-level INDEX.md (not edited by the fix helpers; the lead edited it in `45f54f4`, and a further 304-tests correction was applied on 2026-12-18 after the examiner re-review). Original list for the lead: 09 "198 tests" -> 200; 07 status "Real photos ... 11/11" if present -> 10/11; Mendeley "to be dropped in" -> incomplete download; mold detection described only as "synthetic or AI-labelled" -> add "not validated, fails to discriminate on public real photos".
- Checked and consistent: 06 48, 08 85, 09 200, 10 102, 11 127 (all re-run), 07 338 (see below).

## Verification after edits
- reproduce.sh all: hashes, M18K manifest (150 files), 06/08/09/10/11 suites, photo-check re-score (byte-identical CSVs), scene analysis: all PASS.
- 07 03-code suite (338): result appended below.
- 07 03-code suite re-run after all edits: 338 passed, 7 warnings, 410.70 s (0:06:50).
