# Examiner re-review (review 2): Final-FYP after the review-fix pass

Reviewer: the same independent, sceptical FYP examiner who wrote `review.md` (Mechatronics BEng, University of Balamand standards as generally applied).
Date: 2026-12-18. Scope: the fixes in commits `fb17042` and `45f54f4` (`14-review-fixes/`, `06-deliverables/`, `13-iot-architecture/`, edited reports and INDEX files), checked against the source files rather than against `14-review-fixes/CHANGELOG.md`.
Method: this was a read-only review. I wrote only this file and one line in `12-academic-review/INDEX.md`. All runs were done in a full scratch copy (`/tmp/claude-1000/s/339009969825/scratchpad/rev2`, without `00-inbox-raw`), using the project's own venvs. Web checks used the Crossref and DataCite APIs and the publisher, vendor and standards pages. No board was touched, nothing was pushed and nothing was sent.

---

## 1. Verdict

**Still major revisions. Provisional band: 50-58 % (up from 45-55 %). The integrity hold stays until Marven completes and signs the AI-use and contribution statement. 62-70 % is reachable with bench evidence, a written report and human labels.**

The fix pass is real work, and it is mostly honest:
- The mold detector is now described as a negative result, with correct scene-level statistics.
- The headline numbers reconcile with their sources.
- `reproduce.sh` runs in a clean copy, and every hash matches.
- The references are real.
- The new protocol for an untouched test can genuinely FAIL.

None of this changes the three things that capped the mark:
1. There is still no physical evidence that the box meets any requirement (C2).
2. There is still no report. There is a skeleton with a literature review of about 1,000 words (C4).
3. The student's own contribution is still undeclared. A good scaffold exists, but every fact in it is a `[MARVEN TO CONFIRM]` blank (C1).

The software and documents now support the project better. The project itself is no further validated.

Issue status: **9 FIXED, 12 PARTLY, 7 NOT FIXED** (5 of the 7 need the board, Ameer or human labellers; 2 were deferred on purpose to protect the frozen code). The fixes introduced **11 new issues**: none Critical, 3 Medium, the rest Low.

---

## 2. What I verified myself

| Check | Result |
|---|---|
| `reproduce.sh all` in a scratch copy | **All PASS, exit 0.** 5 frozen hashes match. M18K 150/150 files match `MANIFEST.tsv`. 06: 48, 08: 85, 09: 200, 10: 102, 11: 127 passed. Photo-check re-score: `per-photo-held.csv` and `per-photo-dev.csv` byte-identical (sha256 `84501415...`, `64f8447a...`, equal to the files committed in `403c3e8`). Scene analysis JSON byte-identical (`118ef0a7...`). |
| `reproduce.sh tests-mold` (338 tests), scratch copy | **PASS: 338 passed, 7 warnings, 414.74 s.** |
| Frozen hashes vs `untouched-test-protocol.md` table and `untouched_score.py` | All 6 match the current files. The protocol and the scorer are unchanged since `fb17042`. |
| v3 frame count 25,272 | `manifest.csv`: 69 rows, sum of `n_frames` = 25,272. On disk: 25,272 .jpg files. **Correct.** |
| 10/11 (v2 green rule, one photo per scene) | Matches `hf-check-v2.md`. The 07 INDEX and the report are fixed. |
| Held-out counts, recounted from `per-photo-held.csv` | HF no-mold 4/40, green 2/57, dark 4/17, M18K 0/75. Old rule 52/57, 24/40, 49/75 (17/17 dark). **All match** the results register (A1-A4, A9). |
| Scene-level any-hit, recounted | Green 1/6, pooled mold 3/8, no-mold 3/11, M18K 1 scene. The exact intervals 0.4-64.1 %, 8.5-75.5 %, 6.0-61.0 % and block-level 0/5 with upper bound 52.2 % are correct. |
| AUC, recomputed independently | Mold (green + dark) vs HF no-mold, photos with a score: **0.598**, which matches 0.5981. The 2 gated mold photos with no `flagged_frac` are excluded (0.593 if they are scored as 0). The M18K `flagged_frac` is exactly 0 in all 75 photos, as claimed. |
| Test counts in the register | 48 / 85 / 200 / 102 / 127 re-run. |
| 06-integration run block (L4) | Executed in scratch on a fake stream: 8 frames saved, `molddet2.run` ran, and `status.js` was exported. Correct (only CAM1 was processed; L3 is still open). |
| IoT source claims | PubSubClient README: "This library is not maintained", publishes QoS 0 only, 256 B default, 15 s keep-alive. **All verified.** ESP-IDF Mbed TLS heap figures 42196 / 38533 / 22013 B: **verified.** |
| Licences | HF API: `license: apache-2.0` (verified). M18K repository: Apache-2.0, and the README says "refer to the dataset's license file" (verified). `licences.md` correctly treats the M18K image licence as unconfirmed. Mendeley (DataCite): CC BY 4.0 (verified). |

### References checked (26 of 35; requirement was at least 8)
- **Crossref, 23 DOIs:** [1]-[7], [9]-[19], [20]-[22], [25], [26]. All resolve. Title, authors, venue, volume, issue and pages match in every case except [10]. **[10] has the wrong year:** Crossref gives issued 2015 (online) but print 2016 for vol. 168 no. 2. IEEE style should give 2016.
- **DataCite:** [23] matches (title, creators, year, CC BY 4.0, 761 images).
- **Content pages:**
  - [8] AHDB: the whitish early mycelium, sporulation within 3-5 days, compost-temperature rise and smell are all on the page.
  - [19] Jareanpon: 94.35 % precision, F1 89.47 %, n = 13,500, twice-daily inspection, 6-12 h. All on the page.
  - [24] HF card: apache-2.0.
  - [14] Baars et al.: **misread.** See new issue N3.

No invented reference was found. The "Verified" lines honestly separate "record seen" from "content read".

---

## 3. Per-issue status (the 28 issues from review.md)

| Id | Status | Evidence (checked in the files, not the changelog) |
|---|---|---|
| C1 AI use / contribution | **PARTLY** | `06-deliverables/ai-use-and-contribution-DRAFT.md` is a good scaffold. It quotes the helper registers, invents nothing, and leaves every personal fact as `[MARVEN TO CONFIRM]`. It still has no content from the student, no policy reference and no signature. **Integrity hold unchanged.** |
| C2 Physical evidence | **NOT FIXED** (board/Ameer) | No new bench log, capture, pull-down curve or camera photo anywhere. Correctly listed in `remaining-human-items.md`. |
| C3 Mold detector / framing | **FIXED (reporting)** | Status box at the top of `mold-detection-report.md`, `photo-check-report.md` and `07/INDEX.md`. Real photos come first (7.1). Within-HF comparison, scene-level intervals and cluster-bootstrap AUC 0.60 [0.48, 0.69] are in place and reproduced. The detector itself still does not work; the report now says so. |
| C4 Report / literature / references | **PARTLY** | A skeleton and 35 references (real, checked) exist. Every chapter except the literature review is still notes. The literature review is about **1,040 words**, not the "~1,900" claimed (N4), and it misreads [14] (N3). There is no report text, figure, slide or poster. |
| H1 HF leakage | **PARTLY** | Declared plainly in `photo-check-report.md` (Declarations) and in the report status box. The replacement untouched test has not been run: U1 is unusable as specified (N1) and U2 does not exist. |
| H2 Pre-registration | **PARTLY (largely)** | The new protocol has a minimum recall (0.70), a maximum false-SUSPECT, AUC and CANNOT_JUDGE limits, and explicit FAIL conditions, and the thresholds are hard-coded in the hashed scorer. It **can fail**: the protocol itself shows the frozen check would fail criteria 2-4 on HF. It was committed (`fb17042`, 13:27:09) before any untouched data was scored. I found no `result.json` or `MANIFEST.csv` anywhere, and the Mendeley zip is still the partial 207 MB file. Remaining gaps (N2): the commit is **local only** (`main` is 4 ahead of `origin/main`), so the timestamp is self-asserted and could be rewritten; the commit-id field in the protocol is still `______`; the scorer reports FAIL where the protocol says INCONCLUSIVE. |
| H3 Human labels | **NOT FIXED** (human) | Every label is still AI-made, with no kappa. Correctly declared. |
| H4 Synthetic numbers dominate | **FIXED** | Section 7 is retitled "7.2 Verification on synthetic data (not validation)" and the real photos come first. The skeleton tells the writer to keep synthetic rates out of the abstract. |
| H5 Unit of analysis | **FIXED** (one leftover) | Scene-level exact intervals, a scene-cluster bootstrap and M18K block-level 0/5 [0, 52 %] are in the reports and the register. Leftover: `report-skeleton.md` 7.5 still headlines "M18K 0/75 (CI 0-4.8 %)" (N5). |
| H6 Scope / ownership | **PARTLY** (scaffold only; needs team) | `design-decision-record-DRAFT.md` sets out the facts, options A/B/C and 14 questions for Ameer, and leaves the role table `[UNKNOWN]`. No decision, camera protocol or supervisor has been recorded. |
| M1 Inconsistent numbers | **PARTLY** | The register exists and its values match the sources (verified). 07 INDEX, report, README, findings R4 and traceability are fixed. Still stale (N7): top-level `INDEX.md` line 41 ("304 tests", no "not validated"); `findings.md` line 65 ("2.0 s after power-on" inside the corrected paragraph); `05-research-findings/03-code-analysis.md` line 52 and `04-remaining-work/software-scope-decision.md` line 15 ("about 1 s"); the skeleton (N5). |
| M2 "Upper bound for recall" | **FIXED** | Replaced with "label noise biases recall and specificity in unknown directions". |
| M3 Domain confound / aspect distortion | **PARTLY** | Declared. The resize was not changed, on purpose (frozen code). That is acceptable but must stay declared. |
| M4 Dark policy with no dark in dev | **FIXED** (declared) | `photo-check-report.md` Declarations. |
| M5 Reproducibility | **PARTLY (mostly)** | `requirements.lock` in 6 packages; `reproduce.sh` works and checks hashes (verified). Not done: a fetch script for HF/M18K/synthetic data; the key order in the existing `held-out-summary.json` (L7); the 10/11 venvs still use `--system-site-packages` plus a `.pth`. |
| M6 Hardware assumptions | **NOT FIXED** (board) | No real JPEG, grid photo or noise capture. |
| M7 Control model / patches uncompiled | **NOT FIXED** (Ameer/board) | Unchanged. |
| M8 Licences | **PARTLY** | HF quoted and verified. M18K image licence correctly marked unconfirmed, with a do-not-redistribute rule. Mendeley not re-verified (I checked it: CC BY 4.0). No teammate consent yet. |
| M9 Logging checks | **PARTLY** | Demo labelled idealised in `10-data-logging/INDEX.md`. The R2 fixture that must FAIL has not been added (it would be a pure software task, not a human one). |
| M10 Wi-Fi estimates | **NOT FIXED** (needs implementation) | Still a design with estimates. It is labelled as such, which is acceptable for a design chapter. |
| M11 Tuning deviation | **FIXED** | Deviation note in report section 6.1. |
| L1 Register / figures | **PARTLY** | The skeleton is in an academic structure. There are no figures, and the chapter text is still in the plain-notes register. |
| L2 CLI end-to-end test | **NOT FIXED** (deferred on purpose) | Listed under "Not done on purpose". A test would not change frozen code, so this deferral is weaker than claimed. |
| L3 molddet2 CAM1 only | **NOT FIXED** (deferred) | Now documented in the 06 INDEX. Confirmed in my run (only CAM1 processed). |
| L4 06 INDEX commands | **FIXED** | Executed successfully in scratch. |
| L5 Stale test name | **FIXED** (docstring) | Name kept for traceability ids. Acceptable. |
| L6 Superseded markers | **FIXED** | Marker line at the top of all 5 files. |
| L7 JSON key order | **PARTLY** | New outputs use `sort_keys`. `photocheck_eval.py` is unchanged (frozen). |

Counts: FIXED 9 (C3, H4, H5, M2, M4, M11, L4, L5, L6); PARTLY 12 (C1, C4, H1, H2, H6, M1, M3, M5, M8, M9, L1, L7); NOT FIXED 7 (C2, H3, M6, M7, M10 need the board, Ameer or humans; L2, L3 deferred).

---

## 4. New issues introduced by the fix pass

**N1 (Medium). The untouched set U1 cannot be scored the way the protocol says.** `untouched-test-protocol.md` section 2 maps Mendeley class folders to mold/no-mold and leaves out "classes that are not clearly green mold".
- The DataCite record for 10.17632/jrbx34k77g.2 gives three classes: healthy (299), single-infected (147) and mixed-infected (315). Infection is "green mold, black mold, or a combination of both".
- No class is "green mold only". Strict class mapping therefore leaves **zero** mold clusters, and the result is INCONCLUSIVE by construction.
- Pooling "single-infected" mixes in black mold, which the frozen check treats as WATCH.
- The images are cultivation bags (an iPhone, Bangladesh), probably not Agaricus. That is the same domain gap as HF.
- Fix: amend the protocol now, before any scoring, and commit and push the amendment. Use per-image human labels, or define mold = any infected class and state that in advance.

**N2 (Medium). The pre-registration is still not externally timestamped, and has small defects.**
- `fb17042` exists only in the local repository. Push it, or send its hash to the supervisor, before any scoring.
- Fill in the commit id and time in protocol section 6.
- Tick the item in `remaining-human-items.md` (it is still open there although the commit exists).
- Make the scorer output INCONCLUSIVE when there are too few clusters, as protocol criterion 1 says. At present it returns FAIL. That is conservative, but it contradicts the protocol, and changing it now changes the scorer hash, so do it in the amendment commit.
- Note that the protocol, the analysis and the commit were all made by the same AI lead session, 4 s apart. This is acceptable only because no untouched data was reachable.

**N3 (Medium). The literature review misreads its key growth-conditions source [14].**
- `report-skeleton.md` 2.1 and `references.md` [14] say that ventilation to below 1000 ppm "allowed development", and that 25 C was the "control".
- The Baars et al. text (fetched from MDPI) says otherwise. At 25 C with CO2 ventilated below 1000 ppm, development went as far as smooth undifferentiated primordia, "after which no further development was observed". It continued only when the temperature was cut to 18 C. 25 C held with ventilation was a treatment, not the control.
- The overall conclusion (both temperature and CO2 must drop) is right; the specific sentence is wrong. Fix the sentence.

**N4 (Low). Inflated descriptions.** The literature review is about 1,040 words, but the skeleton and `06-deliverables/INDEX.md` say "~1,900". The top-level INDEX says "35 checked references"; only 15 had content or pages seen, 19 are metadata only and 1 is partial. Say "35 references, bibliographic records verified".

**N5 (Low). The skeleton was not synced with 14-review-fixes.**
- 7.5 uses the photo-level M18K CI as a headline and asks Marven to "add scene-clustered intervals and ROC/AUC", which already exist (`scene-analysis.md`).
- 2.4 cites "mold-detection-report.md s7.8", which is now 7.1.
- Appendix D says the 06 INDEX commands use v1; that was fixed under L4.
- The keyword "MQTT" sits in the abstract although no MQTT exists in the project.

**N6 (Low). Wrong year for reference [10].** It should be 2016 (vol. 168, no. 2, print), not 2015.

**N7 (Low). Stale statements remain** (see M1).
- Top-level `INDEX.md` line 41: "304 tests", "all mold results are synthetic or AI-labelled", with no "not validated / fails to discriminate". Register section E lists this correction, but it was not applied.
- `findings.md` line 65 still says "2.0 s after power-on" while also saying "not time after power-on".
- `HANDOFF-AMEER.md` line 23 says the real-photo results "show the software pipeline works", without saying it failed to discriminate.

**N8 (Low). The photo-check status line copies the molddet2 wording.** `photo-check-report.md` says "designed and verified on synthetic data". The photo check was tuned and tested on real photos only, never verified on synthetic data. Say "tuned on public real photos; not validated; fails to discriminate".

**N9 (Low). Scene clusters are shared across classes.** G007 appears both as a green-mold scene and as a no-mold scene, and so does G024 (dark mold / no-mold). The cluster bootstrap resamples the mold and no-mold scene lists independently, so one physical scene can sit on both sides. The intervals are wide anyway and the conclusion does not change. Mention it in one sentence. Also, `scene_analysis.py` line 65 is dead code (`... if False else None`). The outputs are correct (I verified them independently), but tidy it.

**N10 (Low; priority). Scope creep.** `13-iot-architecture/` is careful work:
- Sources are real and the cited numbers check out.
- Estimates are labelled, and there is a "do not claim until measured" list.
- `mqtt-status.md` correctly says that **no MQTT exists**.

But it adds about 400 lines of design for a feature nobody has asked for, while C2 is untouched. In the report it should be at most a short future-work section. Do not let it pad the Wi-Fi chapter.

**N11 (Low). The process records contradict the git history.** `14-review-fixes/CHANGELOG.md` and `06-deliverables/INDEX.md` say "no git commit", yet both commits contain those files. The CHANGELOG also says the top-level `INDEX.md` was untouched, but `45f54f4` edits 6 lines of it. These were probably different helpers, with the lead committing afterwards. State that, so that a reader of the audit trail is not misled.

### No overclaiming found in these places
- **AI-use draft:** does not put words in Marven's mouth. Every personal fact is a marker, the draft declaration says "delete any sentence that is not true", and the "probe questions" section is candid ("The records show almost all software and documents came from helpers").
- **Design decision record:** assigns nothing to Ameer or anyone else beyond what the files say.
- **Skeleton honest-limits wording:** good. Abstract instructions forbid synthetic rates, section 12 points to review.md section 6, the "novel" claim is held back, and bench results are flagged "single runs, no reference instrument".
- **Things presented as done:** none that are not. `remaining-human-items.md` correctly says "none has been done by the helpers".

---

## 5. Top 5 remaining blockers

1. **C2: bench evidence.** At minimum: one multi-hour AUTO run (T/RH/CO2 in-band fractions through `10-data-logging`), one cooler pull-down curve and one real ESP32-CAM photo set. Without these the project is software around an unvalidated box, and the mark stays capped near the current band.
2. **C1: the AI-use and contribution statement, completed and signed by Marven**, with the department policy confirmed by the supervisor. Until then the integrity hold remains, and a viva on "which parts did you do" cannot be prepared.
3. **C4: the report itself.** Chapters in Marven's own words, figures (state diagram, annotated frames, thermal plot), and a literature review that is longer and corrected (N3).
4. **H3 + H1/H2: real validation data for the mold claim.** Human labels with kappa on the HF held-out split. Fix the U1 protocol (N1), push the protocol commit (N2), then collect U2 chamber photos. Until then the only real-image result is a negative one on AI labels.
5. **H6: the design decision record**, answered by Ameer and the team: which design (brief or current build), why Peltier, one camera protocol, a role table and the supervisor's name. The requirements chapter cannot be written without it.

Quick software and document tasks the helpers can still do, with no human needed:
- N2 (scorer INCONCLUSIVE and protocol amendment, then push).
- N3-N8 text fixes.
- Top-level INDEX line 41.
- An R2 fixture that must FAIL (M9).
- A CLI end-to-end test (L2), which does not touch frozen code.

---

## 6. Confidence

**High** for the status table and the numbers. I recomputed or re-ran every number I cite here and fetched every source I cite.
**Medium** for the mark band. It depends on the department's weighting of hardware evidence against software, and on its AI policy, which I have not seen.

Mold suite (scratch copy, `reproduce.sh tests-mold`): **PASS, 338 passed, 7 warnings, 414.74 s.** This matches the CHANGELOG (338, about 410 s).
