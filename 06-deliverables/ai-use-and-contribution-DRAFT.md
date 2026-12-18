# DRAFT - Statement of AI use and personal contribution

**STATUS: DRAFT for Marven to edit. Every [MARVEN TO CONFIRM] marker is a fact only Marven knows. Do not submit until each one is answered truthfully, and do not claim anything here that did not happen.**

Written by a Claude helper on 2026-12-18 in response to the examiner's critical issue C1 in `12-academic-review/review.md` ("Authorship and AI use are not declared"). The examiner placed an integrity hold on the work until this statement exists.

**University policy.** The helper has not seen the University of Balamand's or the department's rules on generative AI. [MARVEN TO CONFIRM with the supervisor: (a) what AI use is allowed, (b) what must be declared and in what form, (c) whether a signed declaration page is required, (d) whether AI-written text may appear in the report at all. Attach the policy name and date here: ____ ]

---

## 1. Tools used

What the project's own records show (`INDEX.md` "Autonomous run", `07-mold-detection/INDEX.md` "Helper register", `12-academic-review/review.md`):

| Tool | How it was used (from the project records) | Evidence |
|---|---|---|
| Claude Code (Anthropic), lead session (Sonnet) | Orchestrated the work, wrote or edited project files, spawned helper agents. [MARVEN TO CONFIRM: exact model names and versions, dates, and which account(s)] | `INDEX.md` |
| Claude Code helper agents (Haiku, Sonnet, Opus) | Listing and file inventory; document and code analysis; synthetic-image generator; mold detector v1 and v2 code; design v1 and v2; adversarial design and code reviews; first-pass and re-check labelling of 291 photos; evaluation runs; firmware-review proposals and Python model; data-logging parser; Wi-Fi design and mock; report chapter draft and number audit; the independent examiner-style review; these draft documents | `07-mold-detection/INDEX.md` helper register |
| Earlier Claude sessions on Ameer's side | The sensor schematic footer reads "Drawn by Claude for Ameer, 7 Dec 2026"; `Claude_Wiring_Test` sketches, `Claude_Design_Review.md`, `Claude_REVIEW.md` and reports appear to be AI-assisted. [MARVEN TO CONFIRM with Ameer what was AI-generated on his side; the helper does not know] | `02-team-and-roles/team.md` |
| Other tools (search engines, Google Drive, Hugging Face, GitHub, Python libraries) | Data download, version control, test running. [MARVEN TO CONFIRM any other AI tool used: chat assistants, translators, grammar checkers, image generators, code autocompletion] | |

Purposes by category (as recorded): planning and scoping; coding; labelling; evaluation; report drafting; review. [MARVEN TO CONFIRM that this list is complete, and add anything not recorded here.]

How the helper agents were directed: [MARVEN TO CONFIRM: what instructions you gave, e.g. "let it run autonomously for 24 hours; the lead decides" (recorded in `INDEX.md`), and which scope and rule decisions were yours. Do not claim design decisions that the helpers made.]

---

## 2. What the student must still do, verify and decide

These are things AI helpers cannot do for the student, or must not be trusted to do alone.

1. Read and be able to explain every design choice in the report without help (the examiner expects a viva question such as why rolling 24 h gate references or why Clopper-Pearson).
2. Re-run or at least inspect the results quoted in the report and be able to say how each number was produced (the examiner re-ran all test suites and found them consistent, but the student must know this first-hand).
3. Decide what is claimed. The examiner's list of "things the student must not claim in the viva" (`12-academic-review/review.md` section 6) applies, in particular: that the detector works on real mushrooms, that the box meets its temperature, humidity or CO2 targets, that any firmware, patch or Wi-Fi design was compiled or run on the board, that any label is ground truth, and that the work is solely the student's own.
4. Produce the physical evidence (bench logs, photos) with Ameer; AI helpers were forbidden from touching any board.
5. Check every reference against the source before relying on it (`references.md` records what was verified and how).
6. Get permission for any teammate's material used in the report and confirm dataset licences.
7. Obtain human labels for the held-out photos if any real-image figure is kept.
8. Sign the declaration the university requires.

---

## 3. Task table (prompts for Marven; complete honestly)

How to fill it: for each row, tick what is true and write how you checked. Rows are examples drawn from the project registers; leave blank or delete what is not true. Leave "done by student" blank if you did not do it.

| Task | Done by AI (what, from the records) | Done by student | How verified (by whom, how) |
|---|---|---|---|
| Project scope, requirements and "hard rules" | Requirements extracted from the brief by a Sonnet helper (`07-mold-detection/00-requirements/`) | [MARVEN TO CONFIRM: which decisions were yours (e.g. no board touching, scope of 24 h run)] | [MARVEN TO CONFIRM] |
| Hardware design: boards, sensors, relays, cooler | Earlier Claude sessions on Ameer's side appear to have drawn the schematic and written the thermal study (footer text, `Claude_REVIEW.md`) | [MARVEN TO CONFIRM: what you personally designed or built; the helper cannot tell; see `design-decision-record-DRAFT.md` role table] | [MARVEN TO CONFIRM] |
| Bench tests of sensors, relays, pump (10-15 Dec) | Reports generated as DOCX/PDF (the reports say they are generated) | [MARVEN TO CONFIRM: who ran them, with what instruments] | [MARVEN TO CONFIRM; the reports record no reference instrument] |
| Firmware (`automatic_control_code.ino`, camera sketches) | Possibly AI-assisted (file headers mention a Claude session) | [MARVEN TO CONFIRM; Ameer owns the firmware] | [MARVEN TO CONFIRM] |
| Firmware review, Python model, 12 proposals | Written by helpers (WP1, review, Opus fidelity check); nothing compiled or applied | [MARVEN TO CONFIRM: what you read, understood, accepted or rejected] | Second AI read; examiner ran tests; never on hardware |
| Mold detector design v1, v2 | Opus designer; Opus critic; Sonnet builders (`molddet`, `molddet2`) | [MARVEN TO CONFIRM: your role, e.g. choosing the grid-cell approach from the brief] | Test suites (338); examiner re-ran them; no real-world validation |
| Synthetic image generator and data (v1-v3) | Sonnet helper | [MARVEN TO CONFIRM] | Byte-identical regeneration checked by the examiner (one scenario) |
| Labelling of 291 photos | Haiku first pass (10 helpers); Opus spot checks (60 images); Sonnet re-check (148); no human reviewed any image | [MARVEN TO CONFIRM whether you checked any label] | AI spot checks only (90 % / 85 % / 45 % agreement); no human ground truth |
| Evaluation runs, intervals, pre-registration | Sonnet helpers; hashes recorded by the helpers | [MARVEN TO CONFIRM: did you approve the protocol before scoring? the examiner notes the pre-registration was first committed after scoring] | Examiner recomputed intervals and hashes |
| Data-logging parser; Wi-Fi design and mock | Sonnet helpers (WP3, WP5) | [MARVEN TO CONFIRM] | Tests; manual replay; examiner re-ran tests; no real log |
| Literature search | Haiku/Sonnet helpers' `search-papers.md`; reference list in `references.md` | [MARVEN TO CONFIRM: did you read the sources you cite?] | `references.md` records how each entry was checked (records and pages, not full reading); two errors in the earlier note were found and corrected |
| Report text and figures | `07-mold-detection/05-reports/mold-detection-report.md` (Sonnet writer, Opus audit that fixed 8 errors); `06-deliverables/report-skeleton.md` (draft) | [MARVEN TO CONFIRM: what you rewrite in your own words, what you add] | [MARVEN TO CONFIRM] |
| Independent review of the whole work | Examiner-style review by a separate Claude helper (`12-academic-review/`) | [MARVEN TO CONFIRM: that you read it and which fixes you accept] | |
| Project meetings, decisions with Ameer (e.g. step order agreed 11 Dec) | none | [MARVEN TO CONFIRM] | |

---

## 4. Draft declaration text (edit; delete any sentence that is not true)

> I declare that this report is my own work except where stated. I used generative AI tools (Claude Code with Claude models from Anthropic, including helper agents) during this project for [planning, code and test writing, data labelling, evaluation, literature search and report drafting] [MARVEN TO CONFIRM list]. A register of the helpers and what each produced is in Appendix C. AI-generated material includes [the mold-detection and firmware-review software, the synthetic data, the first-pass image labels and the first drafts of several chapters] [MARVEN TO CONFIRM]. I reviewed [MARVEN TO CONFIRM how: read, ran, changed, rejected]. My own contributions were [MARVEN TO CONFIRM: list]. I did not use AI to fabricate data, results or references; every result in this report is labelled as measured on hardware, computed on synthetic data, or agreement with AI-made labels, and every reference was checked against its source record [MARVEN TO CONFIRM that you accept this after reading `references.md`]. I understand that I am responsible for every statement and number in this report. The University AI policy was confirmed with my supervisor on [date] [MARVEN TO CONFIRM].

Signed: ____________   Date: ____________   Supervisor acknowledgement: ____________

---

## 5. Honest points an examiner will probe (prepare answers)

- "Which parts did you write or decide?" The records show almost all software and documents came from helpers.
- "Why was mold detection built before any real chamber photo existed?" (scope decision: `04-remaining-work/software-scope-decision.md`; the helper cannot say whose decision it was beyond the 'lead decides' instruction in `INDEX.md`.)
- "Did a human check the labels?" No record says so.
- "Can you explain the confidence interval and the frozen-configuration protocol?"
- "Who ran the bench tests and where are the logs?"
