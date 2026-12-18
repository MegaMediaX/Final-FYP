# Independent pre-registration review: 07-proof-of-concept (healthy-only detector)

Reviewer: Opus, 2026-12-19. Scope: PROTOCOL.md, INDEX.md, code/poc_score.py, poc_lib.py, poc_bank.py, code/tests/test_poc.py, dryrun/; background INDEX, FINAL-REPORT, PASS-CRITERIA, DEVIATIONS, RANKING, prototype/REPORT.
Reviewer did NOT: run `--locked`, read any TEST row of split.csv or leakflags.csv (header only), or read any value of the v3 result.json files (key names only).

**Verdict: NO-GO as written. GO once H1-H3 are fixed.** All three are small text or code edits; none needs a new look at any data.

## What I checked and found
- Tests: `cd code; .venv/bin/python -I -m pytest` gives **16 passed** (1.4 s). I did not re-run the dry run (466 s on GPU). I checked its output instead.
- Dry run cannot reach TEST:
  - `load_rows` drops non-TRAIN/VAL rows as it reads the file.
  - `assert_split_allowed` runs on load, and `feats()` checks the split again before every image open.
  - `leakflags.csv` is read only when mode is locked (it asserts).
  - The comparison result.json files are opened only inside the `if mode == "locked"` branch.
  - Evidence: `dryrun/per-photo.csv` has 7596 rows, all VAL, and no TEST row. In `dryrun/result.json` the "deleaked" blocks are copies of "all" because the leak set is empty.
- Locked mode:
  - It refuses if OUTDIR exists.
  - It checks all required hashes, including the weights file and v3lib.
  - `run.log` and stdout carry configuration names and timings only, never a metric.
  - Metrics are computed in memory and written at the end.
  - The comparison keys it uses do exist: `A`/`B` -> `D-ZEN`/`D-MEND` in locked-run-1, and four `D-xxx|class` keys in baseline-v22-run-2. So that lookup will not crash.
- Statistics:
  - AUC uses Mann-Whitney with tie-averaged ranks.
  - The bootstrap resamples positive and negative clusters separately, 4000 times with a fixed seed. It returns NaN when a side has fewer than 2 clusters; NaN fails the gate, which is safe.
  - Clopper-Pearson is exact. The alarm rule `>` is strict, and the threshold index matches the formula.
  - Mean over seeds plus "worst-seed lower bound" is conservative for N = 20/50, and it is coded and tested.
- What remains open after TEST: nothing about method, threshold, seeds, de-leak handling, n < 20 healthy clusters or domains with no positives. Each of these has a fixed, coded branch: SKIPPED, INCONCLUSIVE, NOT_APPLICABLE, or max-cluster threshold. The free choices that remain are listed below as M1, L1 and L2.

## Defects, ranked

### HIGH (must fix before hashing)

**H1. The protocol text gives the wrong threshold rank for D-ZEN.** With n = 84, floor(0.05 x 84) = 4, so t is the **5th** largest healthy VAL cluster score. The code (`h[4]`) does this, and the dry-run false-alarm rate of 0.05 (4/84) confirms it. The text says "4th largest". By the protocol's own section 3 rule, a text/code mismatch on the threshold is a deviation before the run has even started. D-MEND (3rd largest) is correct.
Replace in section 4:
> - D-ZEN n = 84 (floor(4.2) = 4, so the 5th largest), D-MEND n = 44 (floor(2.2) = 2, so the 3rd largest).

**H2. A crash path that only the locked run can reach (code).** In `summarize`, `if all(r["deleaked"] for r in runs)` is true for any non-empty de-leaked set. Suppose de-leaking removes every positive (or every healthy) TEST cluster of a domain. Then `recall` (or `false_alarm`) is `None`, and `summarize_seeds` raises a TypeError. That happens after all TEST photos are scored and before anything is written. D-HF (4 mold and 5 healthy TEST clusters) is the plausible case. The dry run cannot show this, because its leak set is empty. The result would be a forced, disclosed rerun of the "one run".
Code fix in `poc_score.py::summarize`:
```python
if all(r["deleaked"] and r["deleaked"]["n_pos_clusters"] and r["deleaked"]["n_neg_clusters"] for r in runs):
    ent["summary_deleaked"] = P.summarize_seeds([r["deleaked"] for r in runs])
```
Also add a unit test: a de-leaked set with one side only must not raise. Add to section 5 item 5:
> If de-leaking leaves no positive or no healthy cluster in a domain, the de-leaked row is reported as "NOT_APPLICABLE (one side empty after de-leak)" and no de-leaked seed summary is computed.

**H3. Section 3 now says something false, and the dry-run knowledge is not disclosed.** "Prototype seeds 0-2 ... looked at on VAL; seeds 3-4 were not." The dry run (`dryrun/run.log`, `result.json`) has since shown VAL metrics for **all** seeds, all N and all domains. Its outcomes are known before hashing:
- D-ZEN: VAL AUC about 0.996-0.998, curve = 20.
- D-MEND: AUC 0.62/0.69/0.78, recall at the in-sample threshold 0.12-0.14, verdict FAIL, curve "not reached".
- D-HF: AUC 0.33.
- D-M18K: photo false alarm 8-9/30. Block false alarm is 0/2, but that is by construction.
- Controls: C1 0.377, C2 0.859.

Section 3, replace the sentence:
> Prototype seeds 0-2 for ZEN and MEND were looked at on VAL during the prototype, and the dry run (dryrun/, 2026-12-19 00:00) then showed VAL metrics for all seeds 0-4, all N, all domains and both controls. These are VAL numbers with an in-sample threshold; no TEST score has been computed.

Section 9, add a bullet:
> - **Predictions written now from the VAL dry run (so the outcome is not a surprise and cannot be re-framed later):** D-ZEN very likely PASS with N-curve "20"; D-MEND very likely FAIL (VAL AUC 0.78 at N = all, recall 0.12 at a 5 % VAL false-alarm threshold, both below the gates), N-curve "not reached"; D-HF INCONCLUSIVE; D-M18K photo false alarm on TEST likely well above 0 (30 % on VAL even with an in-sample threshold); C1 at or below 0.5. A D-MEND FAIL is the expected, pre-registered result and will be reported as such, not as a harness problem.

### MEDIUM

**M1. "Cannot be run twice" is enforced per folder only.** `--outdir locked-run-1b` would run the scoring again. The crash rule also allows `locked-run-2`. Code: refuse when any `POC/locked-run-*` folder exists, unless `--crash-rerun-of locked-run-1` is given and that folder has no `result.json`.
Section 9 "One run", add:
> The code refuses a locked run if any `locked-run-*` folder already exists, except a crash rerun naming the crashed folder, which must have no `result.json`.

**M2. Write order leaks on a partial crash.** `per-photo.csv` (TEST scores plus classes) is written before `result.json`. A crash between the two leaves a "crashed" folder from which every metric can be recomputed. Yet section 9 treats such a folder as a crash and allows a rerun. Fix: write `result.json` first (tmp + rename), then `per-photo.csv`. Section 9 "Harness crash", add:
> `result.json` is written before `per-photo.csv`; a folder without `result.json` contains no score file.

**M3. The "new camera" framing and "upper bound" overclaim.** Each dataset differs from the others in camera, scene, species, light and labelling all at once. In-domain, the bank and TEST share the same acquisition, and D-ZEN classes were probably shot in class-wise sessions: FINAL-REPORT line 20 says so, and C2 = 0.86 on VAL shows ZEN disease photos stand out to any bank. "Upper bound" is not a statistical bound.
Section 0, replace "Each public dataset plays 'a new camera':" with:
> Each public dataset stands in for "a new site" (camera, scene, crop and labelling together; the proof of concept cannot separate the camera effect from the others):

Section 8, replace the last sentence with:
> The result is likely optimistic for the method in an easy same-acquisition setting (for D-ZEN probably helped by class-wise capture sessions, see control C2), not a prediction for Marven's beds.

**M4. The D-M18K gate was quietly dropped.** v3 had S2 (photo false alarm <= 15 %). Here D-M18K has no gate, and a VAL false alarm of 30 % is already known. Keep it ungated, but report it against S2 so the reader can compare. Section 2, D-M18K role:
> false-alarm report only, no AUC, no gate; the v3 S2 line (photo false alarm <= 15 %) is printed as "met / not met (not a gate here)". Block false alarm on VAL is 0 by construction (t = max healthy VAL block).

**M5. The timestamp is anchorable but is not anchored.** The repository has a GitHub remote (origin MegaMediaX/Final-FYP). Section 9 "Timestamp", replace with:
> The protocol date is self-asserted. Before the locked run, PROTOCOL.md, the code and PRETRAIN-HASHES.txt are committed and pushed to origin; the commit id and push time are recorded in `locked-run-1/result.json` meta (or the report) and give an external lower bound on when the protocol was frozen. Edits after that commit are detectable.

**M6. The comparison sources are not hashed.** The rows are copied "verbatim" from two v3 result.json files that no hash protects. Add them to section 10 (see the hash list below).

### LOW
- **L1.** C2 has no numeric failure rule. Add: "C2 behaves as predicted if TEST AUC lower bound > 0.5."
- **L2.** N-curve wording. The answer "20" means "20 or fewer; smaller N not tested". Add to section 6: "An answer of 20 means at most 20 (smaller N were not tested). The worst-seed rule takes 5 lower bounds at N = 20/50 but one at N = all, so it is stricter for small N; this is deliberate."
- **L3.** The section 10 template lines carry trailing comments. If they are copied as-is, the name includes the comment and the hash check fails with FileNotFoundError. Add: "Use the exact lines printed by `--print-hashes`; no comments on hash lines."
- **L4.** The code caveat string says "never saw a mold photo". For D-ZEN it is disease. Use the section 7 wording.
- **L5.** The v3 P1 requirement (at least 5 TEST clusters in each of bb/cw/db/wb) is not carried over, and per-class recall is not gated. This is already disclosed as "pooled"; add "per-class recall with fewer than 5 clusters is labelled not testable".
- **L6.** Locked mode does not write VAL scores to `per-photo.csv`, so t can only be audited from the stored value. Optional: also record VAL rows (split column distinguishes them).
- **L7.** The GPU cdist/argmax path is not bit-deterministic. Record torch/timm/CUDA versions in meta.

## Specific answers

1. **Can a free choice still be made after TEST?** Not on method, threshold, seeds, de-leak rule, n < 20, or no-positive domains. All are coded. Residual: H2 (crash leading to a rerun), M1 (a second folder), L1 (C2 reading). The report must quote `result.json` only (section 11 already says so).
2. **Is locked mode safe?** Yes, after H2, M1 and M2. The dry run touches no TEST row, no leakflags and no comparison value (verified in code and in the dry-run output).
3. **Statistics.** Sound for the purpose. The cluster bootstrap and Clopper-Pearson are correct, and the threshold rule matches v3. The 5 % VAL threshold against a 0.20 false-alarm gate mechanically lowers recall. That is inherited from v3; do not change it now (it would be a VAL-informed change after the dry run). D-MEND will very likely FAIL on both AUC and recall. That is a correct pre-registered outcome only once H3 writes it down.
4. **Honesty.** Section 9 covers v3 TEST having been seen, the non-blind choice of approach, the prototype peeks, the self-asserted date, D-HF/M18K limits and the lack of per-day M18K data. Missing: the dry-run knowledge (H3), the dropped S2 gate (M4) and the framing (M3). The comparison is labelled and fair enough with the caveat. Keep the "no winner" sentence.

**Open questions from the author**
- **N-curve rule.** Keep it as coded and tested. Add the L2 wording only. Do not change the rule after the dry run.
- **Variant A on D-MEND.** Keep it. It is already public in v3, so dropping it now would be selective. Print it in a separate "cross-domain context" block next to control C1 (both are banks or models from another domain scored on D-MEND), never in the in-domain comparison table.
- **Hash list (section 10).** Required, as printed by `--print-hashes`:
  - `PROTOCOL.md`
  - `code/poc_score.py`, `code/poc_lib.py`, `code/poc_bank.py`
  - `02-code/v3lib.py`
  - `01-data/manifests/split.csv`, `01-data/manifests/leakflags.csv`
  - `WEIGHTS:resnet50.a1_in1k`

  Add:
  - `code/tests/test_poc.py`
  - `03-results/locked-run-1/result.json`
  - `03-results/baseline-v22-run-2/result.json`
  - a `requirements.lock` from `pip freeze` of `.venv`

  Then commit and push PRETRAIN-HASHES.txt itself before running (M5).

**Go/no-go: NO-GO now. GO after H1 (text), H2 (code plus test) and H3 (text) are fixed, then re-hash and push.** M1-M6 are strongly recommended before hashing, because none can be added afterwards.
