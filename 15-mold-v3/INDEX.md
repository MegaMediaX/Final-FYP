# 15-mold-v3: learned mold/disease detector (started 2026-12-18)
Marven's brief: "perfect the system that detects mold and diseases, because it's not acceptable." Budget 5 Opus, 20 Sonnet, 100 Haiku helpers in total. Local only: no push, nothing sent to Ameer, no paid services.
Why: v2.2 colour-rule photo check fails on real photos (scene AUC about 0.60, 3.5 % of mold photos caught; `../14-review-fixes/results-register.md`). v3 replaces it with a pretrained CNN/ViT trained on public real photos.

## Status (updated as the run goes; see end of file)
Protocol written and under independent Opus review; data downloading. No model trained, no test image opened yet.

## Layout
| Folder | Contents |
|---|---|
| `00-protocol/` | `PASS-CRITERIA.md` pre-registered criteria, splits, statistics (committed before any image is opened). Old protocol: `../14-review-fixes/untouched-test-protocol.md` (Amendment 2 added, dated). |
| `01-data/` | `DATASETS.md` (sources, licences), `search-reports/` (3 Haiku reports), `manifests/` (clusters, splits, hashes), `raw/` (git-ignored downloads) |
| `02-code/` | `CANDIDATES.md` (pre-registered models), `make_splits.py`, training/scoring scripts, `fetch_mendeley.sh` |
| `03-results/` | CV results, `FROZEN.txt` hashes, locked-test results (written once) |
| `04-reports/` | final report, what still needs real chamber photos |
| `05-reviews/` | Opus protocol review, final audit |
| `.venv/` | Python 3.14 env (torch, timm, scikit-learn), git-ignored |

## Helper register (budget used / allowed: Opus 1/5, Sonnet 0/20, Haiku 3/100)
| Helper | Model | Job | Output | Status |
|---|---|---|---|---|
| search-hf | Haiku | Hugging Face dataset search | 01-data/search-reports/01-huggingface.md | done |
| search-repos | Haiku | Zenodo/Figshare/Kaggle/Roboflow search | .../02-repositories.md (found Zenodo 20260929) | done |
| search-papers | Haiku | papers and GitHub | .../03-papers-github.md | done |
| protocol review | Opus | adversarial review of PASS-CRITERIA before data is opened | 05-reviews/opus-protocol-review.md | running |


## Status 2026-12-18 (final)
- Locked test scored once: `03-results/locked-run-1`. Verdict: in-domain gates met, cross-domain FAIL, overall NOT PASSED. See `04-reports/FINAL-REPORT.md`.
- Selection and training: `03-results/cv`, `SELECTION.json`, `FROZEN.txt`. Baseline v2.2: `03-results/baseline-v22-run-2` (run-1 was a disclosed harness failure).
- Helpers used: Opus 1 (final audit pending), Sonnet 1, Haiku 3.
