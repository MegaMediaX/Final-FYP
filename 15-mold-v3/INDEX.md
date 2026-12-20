# 15-mold-v3: learned mold/disease detector (started 2026-12-18)
Marven's brief: "perfect the system that detects mold and diseases, because it's not acceptable." Budget 5 Opus, 20 Sonnet, 100 Haiku helpers in total. Local only: no push, nothing sent to Ameer, no paid services.
Why: v2.2 colour-rule photo check fails on real photos (scene AUC about 0.60, 3.5 % of mold photos caught; `../14-review-fixes/results-register.md`). v3 replaces it with a pretrained CNN/ViT trained on public real photos.

## Current state (2026-12-19)
Both locked studies are done: v3 supervised **NOT PASSED** overall; healthy-only proof of concept **PASS on D-ZEN, FAIL on
D-MEND** (`04-reports/`). No real chamber photo was or will be used. Demo and "Check now" in `09-demo-tuesday/`;
second opinion for the web app in `10-vps-second-opinion/` (a copy runs in `../20-iot/server/opinion/`). The second
opinion has never had a real API call. The sections further down are the run log as written at the time.

## Layout
| Folder | Contents |
|---|---|
| `00-protocol/` | `PASS-CRITERIA.md` pre-registered criteria, splits, statistics (committed before any image is opened). Old protocol: `../14-review-fixes/untouched-test-protocol.md` (Amendment 2 added, dated). |
| `01-data/` | `DATASETS.md` (sources, licences), `search-reports/` (3 Haiku reports), `manifests/` (clusters, splits, hashes), `raw/` (git-ignored downloads) |
| `02-code/` | `CANDIDATES.md` (pre-registered models), `make_splits.py`, training/scoring scripts, `fetch_mendeley.sh` |
| `03-results/` | CV results, `FROZEN.txt` hashes, locked-test results (written once) |
| `04-reports/` | final report, what still needs real chamber photos |
| `05-reviews/` | Opus protocol review, final audit |
| `06-better-approach/` | research and ranking that led to the healthy-only detector |
| `07-proof-of-concept/` | protocol, code and locked one-shot results |
| `08-blind-check/` | search for a new data set for a blind check (none usable) |
| `09-demo-tuesday/` | live demo, second opinion, "Check now" page |
| `10-vps-second-opinion/` | second opinion module for the web server |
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

## HANDOVER 2026-12-19 (lead context ~full)
- 06-better-approach/ done (RANKING.md). 07-proof-of-concept/ : protocol fixed per Opus review, hashes frozen in commit 9d8b0c0, locked scoring done ONCE, committed 3b63212 (locked-run-1, not editable).
- PoC results (healthy-only PatchCore, each dataset as a 'new site', N healthy photos): D-ZEN PASS (N=20 AUC 0.996, N=all 0.999, FA 0.04-0.06); D-MEND FAIL (AUC 0.65/0.71/0.78 for N=20/50/all, recall only 0.12-0.19); D-HF INCONCLUSIVE; D-M18K not applicable (per-block only, photo FA high); controls: ZEN bank on MEND AUC 0.43.
- TODO (CLOSED 2026-12-20, see end of file): (1) update 04-reports/FINAL-REPORT.md, the report skeleton's limitations text and HANDOFF-AMEER.md (find them; none under 15-mold-v3) so no step depends on a real box; (2) final Opus audit (Opus 5/5, last one) of 07 locked-run + updated docs; (3) tell Marven. Budget left: Opus 1, Sonnet 13, Haiku 97. Local commits only.

## 2026-12-20: TODO list closed
- (1) docs: done (commits of 2026-12-19; dated 2026-12-20 amendments added for the new chamber photos).
- (2) final Opus audit: done 2026-12-19 (`05-reviews/opus-poc-final-audit.md`, PASS-WITH-ISSUES); its D1 to D12 fixes
  are in the reports, skeleton and handoff. 09-demo-tuesday tests: 34 passed. Both locked-run checksums verify (nothing rescored).
- Open, owner only: rewrite the "no real chamber photo" wording in `../16-thesis/` if it should mention the 2026-12-20
  photos; demo rehearsal with a bank built from the chosen camera's healthy photos; second-opinion API key and one real call.
