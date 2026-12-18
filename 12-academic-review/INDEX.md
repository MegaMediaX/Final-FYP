# 12-academic-review: Index

Independent, sceptical examiner-style review of everything in Final-FYP (2026-12-18). Read-only on the project: these two files are the only ones written. Tests and re-runs were done in a scratch copy with the project's own venvs. No board, no serial port, nothing pushed or sent.

| File | Contents |
|---|---|
| `INDEX.md` | This file: what is here and the verdict summary |
| `review.md` | Full review: verdict and mark band, 28 severity-ranked issues with evidence and fixes, top 10 fixes, strengths, claims-vs-evidence table, things not to claim in the viva |
| `review-2.md` | Re-review after the fix pass (commits fb17042, 45f54f4): still major revisions, band 50-58 %, integrity hold stays; 28 issues = 9 FIXED, 12 PARTLY, 7 NOT FIXED; 11 new issues (3 Medium: Mendeley untouched set unscorable as specified, pre-registration commit not pushed, literature review misreads [14]); reproduce.sh passes in scratch; 26 references checked |

## Verdict summary
**Major revisions. Provisional band 45-55 % as evidenced now; 60-68 % reachable with fixes 1-6. Integrity hold until an AI-use and personal-contribution statement exists.**

Issues: Critical 4, High 6, Medium 11, Low 7.

Critical: (C1) AI authorship and student contribution undeclared; (C2) no physical-system evidence (no bench logs, nothing compiled or run on hardware); (C3) mold detection fails on real photos: held-out HF no-mold flagged 4/40 (10 %), more than green mold 2/57 (3.5 %), so no discrimination, and the 0/75 healthy result reflects a near-silent detector; (C4) no report, literature review or references (`06-deliverables/` is empty).

Strong points: freeze-and-hash, pre-registration, exact intervals, published negative results, and real reproducibility.

## What the reviewer verified
- Test suites (scratch copy): 03-code 338 passed (molddet2 97 %); 06-integration 48; 08-control-sim 85 (line coverage 99.8 %); 09 model-patched 200; 10-data-logging 102; 11-wifi-design 127. All pass.
- Photo-check counts and Clopper-Pearson intervals recomputed from `per-photo-held.csv`: all match. Synthetic Poisson bounds (7.29 and 41.29 camera-weeks) and binomial CIs (8/8, 18/18, 22/25, 10/11, 9/16) recomputed: all match.
- Photo-check held-out re-scored in scratch: `per-photo-held.csv` and `per-photo-dev.csv` byte-identical, summary JSON semantically identical (key order differs).
- Pre-registration hashes match the current files.
- v3 synthetic scenario `CAM3/nomold_A_17d` regenerated: 416 of 416 files byte-identical.
- Firmware diffs: 13 of 13 pass `git apply --check` on a scratch copy; the baseline is byte-identical to the received .ino.
- Photo-check dev tuning re-run in scratch: same chosen values, identical frozen config hash (`584ccbf7...`), `tuning-dev.json` identical.
