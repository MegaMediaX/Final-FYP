# Independent examiner review: Final-FYP (automated Agaricus bisporus box)

Reviewer role: independent, sceptical FYP examiner (Mechatronics BEng, University of Balamand standards as generally applied: original contribution, method, evaluation, evidence, reproducibility, referencing, integrity).
Date: 2026-12-18. Scope: everything under `/home/marven/Documents/Final-FYP` except `00-inbox-raw/` (read only for one byte comparison). Read-only review: the only files written are `12-academic-review/INDEX.md` and this file. All test runs and re-runs were done in a scratch copy (`/tmp/claude-1000/s/339009969825/scratchpad/fyp`) with the project's own venvs. No board, no serial port, nothing pushed or sent.

---

## 1. Overall verdict

**Major revisions. Provisional mark band: 45-55 % (pass, low 2:2 equivalent) on the evidence as it stands; 60-68 % is reachable if fixes 1-6 below are done. An integrity hold applies until the AI-use and contribution statement (fix 1) exists.**

Justification. The software work is large, unusually well organised and, above all, honest: it freezes configurations with SHA-256 hashes, pre-registers criteria, scores held-out sets once, reports exact confidence intervals, and states its own negative results. I re-ran every test suite (all pass), recomputed the photo-check intervals (all correct), regenerated a synthetic scenario bit-for-bit and re-scored the photo-check held-out set with an identical per-photo result. That is above the normal BEng standard. But an examiner of a *Mechatronics* project is asked to judge whether the student designed, built and validated an engineered system, and here: (a) there is no physical evidence at all (no bench log for fans, humidifier, cooler, auto mode or pull-down; no firmware compiled in this work; Wi-Fi is a spec); (b) the one subsystem with a quantitative evaluation on real images, mold detection, shows **no discrimination** on in-domain real photos (held-out SUSPECT rate on HF no-mold photos 4/40 = 10 % is *higher* than on HF green-mold photos 2/57 = 3.5 %), and all positive headline numbers are on synthetic data the project generated itself; (c) almost all artefacts were produced by AI helper agents (the project's own registers say so) and no declaration or personal-contribution statement exists; (d) there is no literature review, no reference list and no report, slide or poster deliverable (`06-deliverables/` holds only `.gitkeep`). Methodological maturity lifts the mark; absence of system validation, of a working detector, and of a clear student contribution caps it.

Issue counts: **Critical 4, High 6, Medium 11, Low 7 (28 total).**

---

## 2. Issues, severity-ranked

### Critical

**C1. Authorship and AI use are not declared; the student's own contribution cannot be identified.**
- Evidence: `INDEX.md` "Autonomous run ... let it run autonomously for 24 hours ... Budget read as 10 Opus, 30 Sonnet, 200 Haiku helpers"; `07-mold-detection/INDEX.md` "Helper register" lists Opus/Sonnet/Haiku as designer, builder, critic, labellers, evaluator, report writer and report auditor; `02-team-and-roles/team.md` "Sensor schematic footer: 'Drawn by Claude for Ameer'"; `hf-labels/labels-clean-summary.md` (labels by AI). No document states what the student personally designed, coded, decided or verified.
- Why it matters: most universities, including Balamand, require disclosure of generative-AI use and a statement of individual contribution. Without it an examiner must refer the work rather than mark it. In a viva, the student will be asked to explain design decisions (e.g. why rolling 24 h gate references, why Clopper-Pearson) and must be able to do so unaided.
- Fix: add an "AI use and contribution" section: which tools, for what, what the student checked, what the student changed or rejected, and which decisions were the student's (scope, rules, acceptance of results). Keep the helper registers as an appendix (they are good evidence of process). Confirm the university/department AI policy with the supervisor before submission.

**C2. No physical-system evidence for a Mechatronics project.**
- Evidence: `04-remaining-work/remaining.md` "Missing evidence: No tests/reports for fans, humidifier, cooler, auto mode, or the 16 Dec rerun"; plan steps 2-8 open; `INDEX.md` hard rule "Do not compile, upload or touch any Arduino board"; `09-firmware-review/README.md` "Nothing here has been compiled or run on any hardware"; `10-data-logging/INDEX.md` "No real board logs exist yet"; `11-wifi-design/INDEX.md` "No firmware code"; `mold-detection-report.md` section 8 item 9 "The camera firmware was never run on hardware in this work".
- Why it matters: the requirements (18-25 C, 85-90 % RH, CO2 < 1000 ppm, offline operation, mold warning) are system requirements. Nothing shows the box meets any of them. Software around an untested system is supporting work, not the project's core result.
- Fix: run plan steps 2-6 and 8 on the bench and capture serial logs; run them through `10-data-logging` (`python -m fyplog --replay capture.txt --out out/`), which already produces the pass/fail table and plots. Minimum for a defensible chapter: one multi-hour AUTO run with T/RH/CO2 in-band fractions, one pull-down curve, one photo set from the real ESP32-CAM.

**C3. The mold detector does not work on the only real images, and the photo-check report frames this too kindly.**
- Evidence: `04-tests-and-results/photocheck/held-out-summary.json` and `per-photo-held.csv` (recounted by me): HF no-mold SUSPECT 4/40 = 10.0 % [2.8, 23.7]; HF green mold 2/57 = 3.5 % [0.4, 12.1]; HF dark mold 4/17; pooled HF mold 6/74 = 8.1 % [3.0, 16.8]. On the in-domain set the detector flags clean photos at least as often as mold photos (no evidence of discrimination; point estimate is inverted). Only 1 of 6 held-out green-mold scenes has any hit. The time-series detector `molddet2` has never seen a real time-lapse (`mold-detection-report.md` lines 7, 383). The old single-photo rule fired on 49/75 healthy M18K photos.
- Why it matters: mold warning is a graded requirement (`requirements.md` 1.1). `photo-check-report.md` says the mode is "far more specific than the old single-photo green rule" and "0/75 false suspects": true, but a detector that almost never says SUSPECT is trivially specific. The 0/75 is evidence of silence, not of discrimination.
- Fix: present the photo check explicitly as a negative result. Add the within-HF comparison (SUSPECT rate mold vs no-mold, and a ROC / AUC over the flagged-area score across thresholds on held-out, scene-clustered) to the report. Say plainly that mold detection is "designed and verified on synthetic data; not validated; fails on public real photos". Collect real chamber photos (with card) before any further tuning.

**C4. No report, no references, no literature review.**
- Evidence: `06-deliverables/` contains only `.gitkeep`. `mold-detection-report.md` cites only project files in square brackets; it has no reference list. A literature search exists (`01-sample-data/search-papers.md`, with DOIs for Albayrak et al. 2025, Yacharam and Chandra Sekhar 2023, the Mendeley set) but none of it reaches the chapter. No citations for the statistical methods (Clopper and Pearson 1934; exact Poisson bounds), grey-world colour constancy (Buchsbaum 1980), Agaricus pathology (Trichoderma aggressivum green mold, Cladobotryum cobweb), ESP32/OV2640 datasheets, or growth-condition targets.
- Why it matters: an FYP is assessed on a written report with a literature review that positions the work. Internal file references are not academic citations and an external examiner cannot follow them.
- Fix: write the report (abstract, introduction, literature review, requirements, design, implementation, testing, results, discussion, conclusion, references, appendices). Use one citation style (IEEE is usual for engineering). Move file paths to an appendix "evidence map".

### High

**H1. The HF "held-out" scenes are not unseen: the green rule was derived from all 291 HF photos.**
- Evidence: `mold-detection-report.md` 4.1 table row C3 "Green rule taken from the Hugging Face colour profile" [design-v2.md 4.1]; `hf-colour-profile.md` profiled the full set; `hf-check-v2.md` ran the rule and a sensitivity table on all photos; the label rechecks inspected all photos. `photocheck/PROTOCOL.md` then splits the same 28 scenes into dev/held-out.
- Why it matters: hue range 80-200 and the `s_min` grid were chosen with knowledge of the held-out scenes, so the held-out result is not a clean generalisation test (here it fails anyway, but the protocol claim "held-out" is overstated).
- Fix: say so in the protocol and report. Use a truly untouched set (complete the Mendeley download; `DOWNLOADS.md` says it is INCOMPLETE and fails integrity) as the final test, or real chamber photos.

**H2. The photo-check pre-registration could not fail on recall and is not externally timestamped.**
- Evidence: `PROTOCOL.md` feasibility = false-SUSPECT limits only; objective = maximise dev scene recall; no minimum recall. The chosen config had dev scene recall 0.0168 (`FROZEN.txt`). The protocol, code and config were untracked in git when scored. They were first committed in `403c3e8` (2026-12-18 06:21), after the held-out scoring, so the "written before scoring" claim rests only on file mtimes (PROTOCOL 05:28, FROZEN 05:51, scoring 05:53). "Refuses a second run" is only a check that `held-out-summary.json` exists (`photocheck_eval.py` line 195).
- Why it matters: pre-registration is only persuasive if it is fixed in a way a third party can verify and if it states what counts as failure.
- Fix: commit (or otherwise timestamp) protocol + hashes before any scoring; add a pre-declared minimum acceptable recall and report the result as FAIL against it. (I did verify that the current hashes of `photocheck.py`, `photocheck.yaml`, `photocheck_eval.py`, `tuned-cam1.yaml` and `photocheck-v1.yaml` match `PRE-REGISTRATION-hashes.txt` / `FROZEN.txt`.)

**H3. No human ground truth exists anywhere; label quality is weak and class names overstate it.**
- Evidence: `labels-clean-summary.md`: AI first pass, AI re-check, AI spot checks of 60 images; agreement 90 % / 85 % / 45 % (unsure); 5 scenes contain both mold and no_mold labels (G005, G007, G011, G014, ...); "dark" mold = 14 `dark_ambiguous` + 3 `black`, which `photo-check-report.md` reports as "HF mold, dark/black". M18K "healthy" is "an ASSUMPTION (not checked photo by photo)" (`DOWNLOADS.md`).
- Why it matters: every real-image rate is agreement with an AI, not accuracy. An examiner will not accept AI labels as ground truth without a human check.
- Fix: have the student (and ideally a grower or plant pathologist) label at least the held-out split blind; report Cohen's kappa against the AI labels; rename the dark class "dark/ambiguous".

**H4. All positive mold-detection numbers are verification on self-generated synthetic data, not validation.**
- Evidence: `mold-detection-report.md` 7.1-7.7 (0 false alarms in 41.29 camera-weeks, green 18/18, cobweb WATCH 22/25) all on generator `03-code/synth`, written by the same project; report 5.2 "Disturbances ... modelled by the same project that wrote the detector"; 6.3 "The v2.2 re-score on v3 is not independent evidence"; CAM2 was read during diagnosis.
- Why it matters: the report is candid about this, but the numbers still dominate the chapter. A detector tuned and tested against its own world model can score perfectly and fail in reality, as C3 suggests.
- Fix: retitle section 7 "Verification on synthetic data"; put the real-image results first; reduce the synthetic tables to what demonstrates logic (state machine, gates, no crash) and drop the camera-week rates from the abstract/conclusions.

**H5. Confidence intervals use the photo as the unit although photos are clustered.**
- Evidence: `photo-check-report.md` gives "false-SUSPECT 0.0 %, exact 95 % CI 0.0 to 4.8 %" on 75 M18K photos; `per-photo-held.csv` gives all 75 one scene label; `DOWNLOADS.md`: the 150 photos are a time-lapse of a few beds; HF held-out green mold is 57 photos in 6 scenes (22 in one). The report admits photo-level CIs are "too narrow" for HF but still headlines the M18K interval.
- Why it matters: the effective sample size is the number of beds/scenes, so the stated intervals are much too narrow.
- Fix: report per-bed/per-scene results and a cluster (scene-level) bootstrap or a scene-level exact interval (e.g. green held-out: 1/6 scenes with any hit, CI 0.4 % to 64 %).

**H6. Project scope, ownership and design baseline are unresolved.**
- Evidence: `team.md` "No file assigns hardware, software, report, camera or thermal work to named people. No supervisor named"; `overview.md` caveat: the 4 Dec brief decided a different design (1 ESP32, PTC heater, no Peltier) and "No file records the switch"; `remaining.md` conflicts 1-4 (design, camera protocol, soil probe type, pump diode/pulse/buck voltage). Repo `Final-FYP` vs owner's `Fyp-balamand`.
- Why it matters: an examiner marks an individual against a defined scope. Three camera protocols and two system designs in the sources make the requirements chapter indefensible.
- Fix: a one-page design decision record (which design, when, why) signed off by the team; a role table; one camera protocol.

### Medium

**M1. Inconsistent numbers and stale documents.**
- Evidence: `07-mold-detection/INDEX.md` line 21 "fired on 11/11 green" vs `hf-check-v2.md` "10 of 11 fired" (11/11 is the no-size-filter row); top `INDEX.md` "09 ... 198 tests" and "11 ... (99 tests, 99%)" vs 200 and 127 now (I ran both); v3 frames "about 24,000" vs "25,000" (report 5.2 notes it); `08-control-sim/docs/findings.md` still says R4 "about 1 s" and "after power-on" although `opus-fidelity-check.md` corrected it to about 2 s of `millis()`; `traceability.md` still says "Independent second read ... still pending" although the check is done; `mold-detection-report.md` 5.1 says the Mendeley zip "is still to be dropped in by Marven" while `DOWNLOADS.md` says a partial download exists and fails integrity.
- Why it matters: each mismatch costs credibility in a viva.
- Fix: one results register (a single table every document copies from), then regenerate the INDEX files from it.

**M2. Wrong statistical reasoning in the photo-check limits.**
- Evidence: `photo-check-report.md` "Results are an upper bound for recall". If some "mold" labels are wrong (photo actually clean), a NORMAL answer counts as a miss, which pushes measured recall *down*; label noise can move recall either way and there is no basis for "upper bound".
- Fix: replace with "label noise biases recall and specificity in unknown directions".

**M3. Domain confound and image distortion in the specificity test.**
- Evidence: positives (HF, phone, oyster bags, dim) and the main negatives (M18K, farm camera, Agaricus, harsh light) come from different datasets; M18K images are 1580x697 (`DOWNLOADS.md`) and `photocheck.load_photo` resizes straight to 640x480 (`molddet2/photocheck.py` line 209-212), a 1.7x aspect distortion that changes blur/texture gates.
- Fix: preserve aspect (crop or pad); evaluate specificity within one domain where possible; state the confound.

**M4. Dark-mold policy decided with no dark mold in dev.**
- Evidence: by the hash split all 17 dark-mold photos (G024, G025) fell into held-out (`held-out-summary.json`; dev has only `hf_mold_green`). The tuning chose `dark.policy: watch` from healthy false-positive rates alone.
- Fix: state it; stratify future splits by class.

**M5. Reproducibility gaps (environment and data).**
- Evidence: `03-code/requirements.txt` unpinned (venv actually has numpy 2.5.5, opencv-python-headless 5.1.0.95, pillow 13.0.0, PyYAML 6.0.5, pytest 9.2.0); `10-data-logging` and `11-wifi-design` venvs use `--system-site-packages` plus a `.pth` into the 03-code venv; synthetic data and photos are git-ignored/not in the repo; `held-out-summary.json` key order is set-iteration dependent (my re-run differed byte-wise but was semantically identical).
- Positive (verified): regenerating v3 `CAM3/nomold_A_17d` gave 416 of 416 files byte-identical; re-scoring held-out gave identical `per-photo-held.csv` and `per-photo-dev.csv`.
- Fix: pin versions (lockfile), one `reproduce.sh` per result table with expected hashes, a data-fetch script using the existing `MANIFEST.tsv` checksums, sort JSON keys.

**M6. Key hardware assumptions remain guesses.**
- Evidence: report section 8: JPEG quality mapping assumed; mm² scale from a guessed 680 mm bed width; wide lens not sourced; AWB/AE still on; `sigma_floor` placeholder; about 40 % of frames paused in watered runs and alarms in paused stretches untested.
- Fix: one real CAM1 JPEG (read quantisation tables), one calibration grid photo, one static-scene noise capture. These are cheap and remove three guesses.

**M7. Control model and firmware patches are evidence of reading, not of behaviour.**
- Evidence: `08-control-sim/INDEX.md` "written from a read of the .ino text"; validation is a second AI read (`opus-fidelity-check.md`); 13 diffs apply cleanly (I confirmed with `git apply --check` on a scratch copy; baseline is byte-identical to the received `.ino`) but none is compiled.
- Why it matters: a hand re-implementation can share the reader's misunderstanding; the opus check itself lists unmodelled behaviour (M1-M10).
- Fix: with the firmware owner's permission, a compile-only check (no board), then bench checks listed in each proposal note; or host-compile the control functions with stubs and run the same scenarios against them.

**M8. Licences and attribution not fully verified.**
- Evidence: `DOWNLOADS.md`: HF set "Apache-2.0 ... (check card before publishing)"; M18K licence taken from the code repo's LICENSE, which need not cover the image data; annotated derivatives of HF photos stored in `photocheck/examples/`; teammates' files are git-ignored "until Marven decides".
- Fix: quote each dataset's licence from its card/paper in the report, add attributions under figures, confirm the M18K data licence with the paper/authors, and get written consent from teammates for any of their material used in the report.

**M9. Data-logging checks validated only on fixtures made by the same tool.**
- Evidence: `10-data-logging/INDEX.md` "Synthetic data, not a real run"; `sample/out/checks.txt` shows the demo passing `pump.boot_pulse` although R2 shows the real firmware pulses at boot.
- Fix: label the demo as idealised; add a fixture from the 08 model's R2 scenario that must FAIL; validate on the first real capture.

**M10. Wi-Fi is a design, with estimated resource numbers.**
- Evidence: `11-wifi-design/INDEX.md` "Board-side numbers in spec.md section 5 are estimates"; plan step 7 has no code.
- Fix: acceptable as a design chapter if called that; measure heap/flash after any implementation.

**M11. Departure from own design rule on tuning.**
- Evidence: report 6.1: the design said synthetic data must not be used to tune the five values; tuning on synthetic was done "at the requester's explicit instruction" (`tuning-log-abandoned.md`). The tuned `s_min` 0.08 beat its neighbours by one event.
- Fix: justify the deviation in the method chapter or revert to design defaults and say so.

### Low

- **L1. Register and presentation.** The chapter is written as "plain language" notes with bracketed file paths, no figures, no abstract; headings like "Honest limits". Fix: academic register, figures (annotated frames, state diagram, timelines), numbered tables and captions.
- **L2. Photo-check coverage.** `photocheck_eval.py` 69 % (report states it); CLI tune/score paths not unit-tested. Fix: one small end-to-end test on 4 fixture images.
- **L3. molddet2 processes only CAM1 without a config** (`viewer-check/RESULT.md` "Not investigated"). Fix: default to all cameras found or warn loudly.
- **L4. 06-integration INDEX run commands use the v1 detector and wrong relative paths** (report 10.3 notes it). Fix: update INDEX.
- **L5. `test_cooler_starts_about_one_to_two_seconds_after_boot`** name encodes the uncorrected claim. Fix: rename after updating findings.md.
- **L6. Many intermediate files** (`tuning-log-abandoned.md`, three generations of synthetic results) without a "superseded" marker in place. Fix: move to `99-archive/` with a note.
- **L7. Summary JSON key order nondeterministic** (see M5). Fix: `sort_keys=True`.

---

## 3. Top 10 fixes, in priority order

1. **Write the AI-use and personal-contribution statement** (C1) and confirm the department's AI policy with the supervisor.
2. **Produce real bench evidence**: serial logs for plan steps 2-6 and 8 run through `10-data-logging`, plus a pull-down curve and real ESP32-CAM photos (C2).
3. **Write the actual report with a literature review and reference list**, moving file-path citations to an evidence appendix (C4).
4. **Reframe mold detection honestly**: "designed and verified on synthetic data; fails on public real photos"; add the within-HF mold-vs-no-mold comparison and a scene-clustered ROC (C3, H4).
5. **Get human labels** on the held-out HF split (and a sample of M18K), report kappa against the AI labels (H3).
6. **Fix the unit of analysis**: per-scene/per-bed results and cluster intervals; drop photo-level CIs from headlines (H5).
7. **Declare the HF leakage and use an untouched test set** (complete Mendeley download or chamber photos), with a timestamped pre-registration that includes a minimum recall (H1, H2).
8. **Resolve scope and ownership**: decision record for the design switch, role table, single camera protocol (H6).
9. **Make numbers consistent** from one results register; update `findings.md`, `traceability.md`, the INDEX files and the Mendeley statement (M1, M2).
10. **Pin the environment and add one-command reproduction scripts** with expected hashes; verify dataset licences and attributions (M5, M8).

---

## 4. What is genuinely strong

- **Evaluation discipline well above BEng norm**: freeze-and-hash (`--frozen-hash`), tune on CAM1 / test on CAM2 once, pre-registered v3 criteria, a separate regression caveat (report 6.3), exact Clopper-Pearson and Poisson bounds, results reported per camera. I recomputed: 0/75 -> [0, 4.80 %]; 2/57 -> [0.43 %, 12.1 %]; 4/40 -> [2.79 %, 23.7 %]; 8/8 -> [0.63, 1]; 18/18 -> [0.81, 1]; 22/25 -> [0.69, 0.97]; 0 in 7.29 camera-weeks -> two-sided upper 0.51/week, one-sided 0.41; 0 in 41.29 -> 0.089 / 0.073. All match the documents.
- **Candour**: negative results are published (3.5 % recall; cobweb not alarm-detectable; ~40 % frames paused; "DEGRADED improvement is largely a relabelling"). The report repeatedly tells the reader what not to conclude.
- **Reproducibility where tested**: v3 synthetic scenario regenerated byte-for-byte (416/416 files); photo-check held-out re-score gave identical per-photo CSVs; re-running the dev tuning gave the same frozen config, with the same SHA-256 and an identical `tuning-dev.json`; pre-registration hashes match the current files.
- **Test suites pass as claimed** (run in scratch): 08-control-sim 85 passed, line coverage 99.8 % (473/474); 09 model-patched 200 passed; 10-data-logging 102 passed; 11-wifi-design 127 passed; 06-integration 48 passed; 07-mold-detection/03-code 338 passed, molddet2 coverage 97 % (photocheck.py 96 %), 9 min 20 s. Seven warnings (e.g. `All-NaN slice` in `regions.py:113`), no failures.
- **Firmware risk analysis is concrete and correct in substance**: line-referenced R1-R4 plus X1-X8, confirmed by an independent read; diffs are minimal, each with a bench check and safety notes; the README to the firmware owner is respectful and does not overreach.
- **Iterative design with adversarial review**: v1 -> critic (3 Critical) -> v2 -> code review -> v2.1/v2.2, each step documented with what changed and why.
- **Safety-minded Wi-Fi design**: read-only, loopback-only mock, no secrets in source, control loop isolated from the network, review findings applied with tests written first.
- **Viewer**: explicit rule that an alarm is never hidden by a degraded state, checked at desktop and phone widths.

---

## 5. Claims vs evidence (headline numbers)

| Claim (where) | Evidence | Verified by me | Supported as stated? |
|---|---|---|---|
| Photo check: 0/75 false-SUSPECT on healthy M18K, CI 0-4.8 % (`photo-check-report.md`) | `per-photo-held.csv` | Count and CI recomputed; held-out re-scored, identical | Count yes. CI too narrow (photos from few beds, one scene id). "Healthy" assumed. Reflects a near-silent detector, not discrimination. |
| Photo check: held-out green-mold recall 2/57 = 3.5 % [0.4, 12.1] | same | Yes | Yes, against AI labels. Scene-level: 1/6 scenes. |
| "Far more specific than the old rule" | old rule 49/75 vs new 0/75 on M18K | Yes | True but misleading: on HF no-mold the new check flags 10 %, more than on green mold (3.5 %). |
| "Results are an upper bound for recall" | none | n/a | Not supported (M2). |
| 338 tests pass, photocheck coverage 96 % | test files | 338 passed, molddet2 97 %, photocheck.py 96 % | Yes. The tests check code logic, not detection accuracy. |
| v2 green rule on HF: 10/11 green, 9/16 no-mold fired (report 7.8) | `hf-check-v2.md` | CIs recomputed (0.59-1.00; 0.30-0.80) | Yes. 07 INDEX's "11/11" is wrong. |
| 0 false alarms in 41.29 camera-weeks (v3) | `synthetic-v3-evaluation.md` | Bound recomputed | Synthetic only, not independent runs; must not be quoted as a real false-alarm rate. |
| Green/teal 18/18, median delay 4 h (v3) | same | CI recomputed | Synthetic; delay depends on the generator's growth model and watering timeline. |
| Cobweb WATCH 22/25 | same | CI recomputed | Synthetic; WATCH-only; metric partly post hoc. |
| v2.2 passes all pre-registered v3 criteria | `synthetic-v3-evaluation-v2.2.md` | Not re-run (hours) | Regression check on the data that exposed the bugs, not validation (the report says so). |
| Synthetic data reproducible from seeds | generator + manifest | Yes, one scenario 416/416 identical | Yes. |
| Control model reproduces R1-R4; 85 tests, 99.8 % coverage | `08-control-sim` | 85 passed; 99.8 % | Yes as a model of the text. R4 timing in `findings.md` is stale (about 2 s, not 1 s). Not hardware behaviour. |
| 12 proposals, 13 diffs apply cleanly | `09-firmware-review` | `git apply --check` 13/13 on scratch copy; baseline identical to received .ino; 200 model tests pass | Apply yes; never compiled or bench-tested. |
| Data logging: 102 tests, 98 % | `10-data-logging` | 102 passed | Only on synthetic fixtures. |
| Wi-Fi mock: 127 tests, 99 % | `11-wifi-design` | 127 passed | Mock and spec only; board numbers are estimates. |
| Integration: 48 tests, 99 % | `06-integration` | 48 passed | Fake streams only; never on hardware. |

---

## 6. Things the student must not claim in the viva

- That the mold detector "works", "detects mold" or has any real-world accuracy, sensitivity, specificity or false-alarm rate.
- That the photo check is "specific" or "has no false positives" as a property of discrimination; it barely ever says SUSPECT, and on HF no-mold photos it says SUSPECT more often than on mold photos.
- "0 false alarms in 41 camera-weeks" or "18/18 detection" without the words "synthetic, self-generated, not independent".
- That the HF held-out scenes were unseen when the green rule was designed.
- That any label is ground truth, or that any human checked the labels, or that the M18K photos are verified healthy.
- That the cobweb problem is solved; it is WATCH-only and not separable by colour at this resolution.
- That any firmware, patch, frame reader or Wi-Fi design was compiled, run or tested on the board.
- That the box meets its temperature, humidity or CO2 targets.
- That the control model is "the firmware" or proves board behaviour; it is a re-implementation of the source text.
- That the cooler starts "about 1 s" after boot (the checked figure is about 2 s of millis()).
- That the work is solely their own, if AI helpers produced it; and do not be unable to explain any design choice in the chapter.
- That the photo-check pre-registration is externally verifiable. It was first committed after scoring.
- That datasets are licensed for redistribution before the cards/papers are checked.
