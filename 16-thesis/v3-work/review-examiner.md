# External examiner's review — THESIS.md (draft of 19 December 2026)

Reviewer stance: strict external examiner, engineering FYP. The thesis was read in full (983 lines, about 17,000 words: about 1,700 front matter, about 12,000 body (Ch 1–13), about 2,100 appendices) and the figure list was checked against `figures/`. THESIS.md was not edited. Everything below is either a judgement or a recommendation. No new facts, results or names are introduced; where a rewrite needs a fact the thesis does not contain, it keeps a **[TO FILL]**.

---

## 0. Overall verdict

**As written: a pass (I would estimate the low-to-mid band), with an integrity hold.** The evidence discipline is unusually good. Every number has a stated status (measured, calculated, synthetic, public-photo), the negative mold results are reported straight, and the pre-registration and locked runs are real strengths. Three things hold the grade down:

1. **The student is missing from the thesis.** The own-contribution sections (Declaration item 5, §1.4, Appendix C "Student's role") are all blank. The AI statement says agents wrote essentially all the software and analysis. Until the student says, in their own words, what they decided, checked, changed and understood, an examiner cannot award credit, and many departments will not mark the work at all.
2. **It reads as an audit of a project rather than a thesis about an engineering problem.** Much of the text is written to defend the document (against "examiner-style reviews", stale files, earlier counts) instead of explaining the engineering. Internal process material (helper registers, file paths, review IDs, agent model names, the TODO file) is spread through the body.
3. **Engineering analysis that an examiner expects is missing**, even though it could be done from numbers already in the thesis. Examples: dew point against the Peltier cold side, sensor accuracy against the control band, a costed BOM, and spatial resolution against detection thresholds (§5 below).

Fixing 1 is mandatory. Fixing 2 and 3 is what moves the work from "pass" to "good/excellent".

---

## 1. Ranked list: what would raise the grade most

| Rank | Action | Effort | Grade impact |
|---|---|---|---|
| 1 | Complete the student's own-contribution statement (Declaration 5, §1.4, Appendix C) truthfully, sign the declaration, name the supervisor and the AI policy. | Student only | Removes integrity hold; nothing else matters until this is done |
| 2 | Remove internal process clutter from the body and appendices (Appendix B, Appendix C model budget, file paths, review IDs, "helper", "Opus/Sonnet/Haiku", "requester", `TODO-MARVEN.md`). Keep the AI-use statement as a short, plain declaration. See §4. | 2–3 h | Large: the document starts to read as a thesis |
| 3 | Restructure so that one clear thread runs problem → requirements → design → verification → evidence → conclusion. Merge Ch 5 into Ch 10, fold Ch 12 into Ch 11, and add a short Methodology chapter. See §2. | 2–3 h | Large |
| 4 | Add the missing engineering analysis that can be computed from existing numbers: dew point vs cooler, DHT22 accuracy vs RH band, power/energy and supply budget, costed BOM, camera resolution vs `A_min`, and the statistical power of the HF test. See §5. | 3–5 h | Large: this is where "excellent" marks are earned |
| 5 | Cut repetition. "No real chamber" appears 11 times, the 22 Dec demo appears 3 times, and the mold conclusions appear in §7.8, §7.9, §10.3, §11, §12.2, §13.1 and the abstract. Target a body of about 9,000–10,000 words. See §3. | 2 h | Medium |
| 6 | Replace defensive and over-emphatic prose (bold negations, "honest", "in plain words", "that is its value"). See §4b. | 1 h | Medium |
| 7 | Replace the Abstract, Chapter 1 and §13.1 with the texts in §6. | 30 min | Medium (first and last impressions) |
| 8 | Fix numbering and order: Table 4 before Table 3; "Table 5a" before Table 5; Table 9 before Table 8; Figures 5–6 after 7–11; Figure 13 before Figure 12. Renumber in order of appearance. | 30 min | Small, but examiners notice |
| 9 | Resolve [TO FILL] items that a reader will see as unfinished: the D-ZEN reference entry (used as a main dataset but not in the reference list), the TEC1-12705 datasheet, a grower guide for set points, and R9 cost. | Student | Medium |

---

## 2. Structure and narrative

### 2a. Is there a problem → requirements → design → evidence → conclusion thread?

Partly. The pieces exist, but the thread breaks in four places:

1. **Problem → requirements.** §1.2 is a single sentence. It should state why each requirement exists: crop physiology gives R1–R3, the setting gives R5 and R9, and the late-visible symptoms of green mold and the white-on-white problem of cobweb give R6. Chapter 3 then lists the requirements, but the "Pass test" column is never used as the organising principle of Chapter 10. **Fix:** make Table 14 (traceability) carry the same R-IDs and pass tests as Table 1, and structure Chapter 10 by requirement (R1…R10), not by "hardware / software / mold".
2. **Requirements → design for mold (R6).** The thesis designs v1/v2 to R6 and then moves to v3 and the PoC, which violate R6 (§7.4). The engineering justification for that departure is buried. **Fix:** in §7.4, state it as a design decision. The R6 detector was shown not to discriminate (§7.6), so the question became whether *any* image method could separate the classes on the available data. Then state what that implies for R6 itself (whether R6 is achievable, or should be revised). At present the conclusion never says whether R6 should be kept, revised or dropped. An examiner will ask.
3. **Design → verification.** There is no Methodology chapter. Verification methods are scattered through the text: the four evidence categories (§5), Clopper–Pearson and cluster bootstrap (§2.4, §7.5, §7.7), pre-registration (§7.7, §7.8) and the "no board" rule (§1.4, §5). **Fix:** add a short "Chapter 4b / 5: Verification approach" (about 500 words) that defines: the evidence categories; the unit of analysis (scene/cluster); the interval methods; pre-registration and locked runs; and the constraint that software never ran on hardware. Every later chapter can then refer to it instead of re-explaining.
4. **Evidence → conclusion.** The conclusion summarises, but it does not answer the objectives one by one. **Fix:** in the conclusion, give a numbered answer per objective (see the rewrite in §6c).

### 2b. Chapter-level recommendations

| Current | Recommendation |
|---|---|
| Ch 1 Introduction | Replace (text in §6b). Add a one-paragraph "Context of this report" that states the hardware/software split and the AI use once, so later chapters do not need to repeat it. |
| Ch 2 Literature review | Keep. §2.3 is the strongest literature section. §2.5–2.6 are datasheet notes; shorten them to one paragraph each, or move them into Ch 4 where each part is chosen. §2.7 "Gap" is good. Delete its last two sentences ("Validation in a real chamber was placed out of scope…", "no claim of novelty is made"), because they say again what Ch 1 should state once. |
| Ch 3 Requirements | Keep Table 1. Move the paragraph "The mold requirement R6 deserves comment…" to §7.4, which already says the same thing. |
| Ch 4 System design | Keep, but frame it explicitly as "design inherited from the hardware partner, analysed here". Add the analyses in §5a. §4.6 and §4.7 are pointers of one or two sentences; delete them and put the forward references in the chapter's opening paragraph. |
| **Ch 5 Implementation status** | **Merge into Ch 10.** Table 5a and Table 12 cover the same ground (what exists and what was tested). Keep one status table at the start of Ch 10. Delete the 22 Dec demo paragraph here and mention the demo once, in future work. |
| Ch 6 Firmware review | Keep. This is good engineering content. Move "6.1 Method" into the new Methodology chapter. Delete the reviewer file name `opus-fidelity-check.md` and "X1–X6" (see §4). |
| Ch 7 Mold detection | Keep as the core chapter, but shorten §7.5 and §7.7 (see §3). Delete §7.9, or reduce it to three sentences, because it is said again in Ch 11 and §12.2. |
| Ch 8, Ch 9 | Merge them into one chapter, "Host-side tools: logging and status reporting" (about 600 words in total). §9.2 IoT is future work; move it to §13.2 as one item. |
| Ch 10 Testing and results | Restructure by requirement (R1–R10). Delete §10.3, which only points back to Ch 7. |
| Ch 11 Discussion | Keep and strengthen. Add comparison with the literature: put the v3 in-domain AUC of 1.000 and the PoC beside the accuracies reported in [16] and [19], and say why they cannot be compared directly (as §2.3 already notes). Move the "On the use of AI agents" paragraph to the AI statement. |
| Ch 12 Limitations | **Fold into Ch 11** as a "Threats to validity" subsection grouped as internal / external / construct validity. Delete the opening sentence, which cites an internal AI review as its source. About half of the bullets repeat Ch 10/11 word for word. |
| Ch 13 | Replace §13.1 (text in §6c). Keep §13.2, add the IoT item from §9.2, and add "decide whether R6 should be revised". |

---

## 3. Redundancy and overlength: exact cuts

The body (Ch 1–13) is about 12,000 words. Cut to about 9,000–10,000. The appendices (about 2,100 words) should shrink to about 800, plus a digital supplementary archive.

### Cut outright
- **Appendix B (Response to the examiner-style reviews)**, all of it. It is a project-management artefact and reveals that the thesis was written against AI-generated mock reviews (C1–N11). An examiner does not need to see this, and it invites the question of who did the work.
- **Appendix C, last line** ("budget of 10 Opus, 30 Sonnet and 200 Haiku helpers") and the "Produced by: Helpers (Haiku, Sonnet, Opus)" column. See §4 for what replaces Appendix C.
- **§10.3**: a pointer only.
- **§4.6 and §4.7**: pointers only.
- **§12 opening sentence**: "This list follows the examiner-style review's list of claims not to make…".
- **Title page "Status of this document" paragraph** and the subtitle "DRAFT FOR SUBMISSION". Replace them with the standard title page.
- **Appendix G items 2, 12, 14, 15, 16.** These are about the staleness of internal files (INDEX.md counts, an earlier draft's year for [10], a cosmetic range in an index file, whether the firmware was AI-drafted). They are not engineering conflicts. Keep items 1, 3–11 and 13 as "Unresolved hardware specification conflicts".
- **§7.6**: "(Some older project files state '11/11'; the corrected count is 10 of 11.)" Report 10 of 11 and drop the history.
- **§6.2 last sentence** about "an earlier statement that the cooler could start 'about 1 s'". Report about 2 s and drop the history.

### Merge or shorten
- **"No real chamber / public data only"** appears in the abstract, §1.3, §2.7, Ch 7 intro, §7.4, §7.8, §7.9, §11, §12.2, §13.1, and others (11 occurrences of "real chamber"). State it **once** in §1.4 and once in each of the abstract and conclusion. Elsewhere refer to "public-data results (§1.4)".
- **22 December demo**: §5, §7.9, §11. Keep one sentence in §13.2 future work. A planned event has no place in results.
- **§7.8 "Summary in the recommended wording"** (about 170 words) repeats Table 11 and the controls, and the heading reveals scripted wording. Delete it and keep a 2-sentence summary under Table 11.
- **§7.9** (about 230 words) duplicates §11 paragraph 4 and §12.2. Keep three sentences: shows / does not show / why.
- **§7.5 paragraph under Table 9** and **§7.7 "Deviations" paragraph**: keep the substance, but move the eight-item deviation list to an appendix "Protocol deviations" and keep a one-sentence summary in the body.
- **§10.1 "Never tested" + §12.1 bullets 1–2 + §11 para 1**: the same statement three times. Keep it in §10 (results) and §11 (meaning). Remove it from the limitations.
- **§2.4, §7.6 "Colour fragility"**: the ±10 % red/blue shift result is given twice. Keep it in §7.6 only.
- **§1.5 Structure of the report**: shorten to 3 lines after restructuring.
- **Ch 8 + Ch 9**: merge and shorten (see §2b). The bullet lists of the line parser and the endpoint contents can go to an appendix.

### Move to appendix or digital supplement
- **Appendix A Evidence map** (internal file paths). Move it to a supplementary digital archive ("Project file index"). The printed thesis should cite figures and tables, not file paths. If the department requires traceability, keep a short version that names the source *documents* (e.g. "partner's design brief, 4 Dec 2026"; "thermal study, 10 Dec 2026"), not folder paths.
- **Appendix D Reproduction commands**: keep, but present as "Software availability and reproduction". Remove `[TO FILL]` and venv-path talk, or move the commands to the README of the archive.
- **Appendix F**: keep as a short reference-verification note only if the department requires it. Otherwise the student should read the sources and delete the appendix (a thesis does not normally declare which references were read).
- **Table 2 and Table 3**: keep them (core design). **Tables 8 and 10**: keep. **Table 13 (software tests)**: fine, but trim it to component, tests, coverage.

---

## 4. Internal project-process clutter (keep the AI statement and all negative results)

### 4a. Remove or rewrite

| Where | Clutter | Replace with |
|---|---|---|
| Throughout (about 180 backticked items) | Folder and file names: `07-mold-detection/...`, `15-mold-v3/04-reports/POC-REPORT.md`, `14-review-fixes/results-register.md`, `INDEX.md`, `HANDOFF-AMEER.md`, `TODO-MARVEN.md`, `opus-fidelity-check.md`, `opus-poc-final-audit.md` | Citations to the supplementary archive ("[S1] project archive, mold-detection results"), or nothing. Code module names (`molddet2`, `fyplog`, `photocheck.py`) may stay where they name software described in the text. |
| Declaration item 2 | "According to the project's own registers (`INDEX.md` 'Autonomous run', …)" | "According to the project records," |
| Declaration item 3 | "let it run autonomously for 24 hours; the lead decides"; "lead session" | Keep the substance in plain words: "AI agents worked largely autonomously for about 24 hours (17–18 December 2026) under fixed limits: no compiling, uploading or touching any board; received files read only; nothing sent externally." |
| §6.1 | "checked … by a separate reviewer (`opus-fidelity-check.md`), which added six further risks (X1–X6)" | "checked against the source by an independent AI review, which identified six further risks." |
| §7.2 | "lowered to 0.08 on the requester's instruction … (review item M11)" | "lowered to 0.08 by decision of [TO FILL: the student?], although the design's own selection rule favoured 0.10; this deviation is recorded." Who the "requester" is must be stated or the sentence removed. |
| §7.6 Table 8 | IDs A1–A14 (register IDs, with gaps: A10–A13 missing) | Drop the ID column, or renumber 1–10. |
| §7.7 | "reviewed by an independent AI reviewer first"; "Commit timestamps … local and self-asserted (nothing was pushed)" | Keep the fact that it was reviewed before data access. Reduce the timestamp point to one clause in Threats to validity. |
| §7.8 | "Summary in the recommended wording" | Delete (see §3). |
| §7.8 Integrity | `opus-poc-final-audit.md` | "An independent audit recomputed every number from the per-photo scores and found no mismatch." |
| §11 last para | "That is why the own-contribution section is left for the student to complete" | Delete. A submitted thesis cannot contain a note to the student. |
| §12 first line | "follows the examiner-style review's list of claims not to make" | Delete. |
| Appendix B | Entire table of AI-review issue IDs | Delete (see §3). |
| Appendix C | "Helpers (Haiku, Sonnet, Opus)", "lead session", helper budget | Replace with a 6-row table: *Work package / AI-produced / Student's role (decided, checked, changed)*. Keep the tool name ("Claude Code, Anthropic, using Claude models") once, in the AI statement. |
| Appendix E | "From `06-deliverables/design-decision-record-DRAFT.md`"; "Fourteen questions for Ameer are listed in the draft record" | "Unresolved design baseline". Remove the reference to a draft file. |
| §4.1, §4.2 | `plan.md`, "Settled design", `hardware.md`, `software.md`, `status.md` | "the partner's design plan (16 Dec 2026)", "hardware specification", "status notes". |

### 4b. Weak or defensive prose (rewrite in a neutral engineering register)

| Location | Current | Problem | Suggested |
|---|---|---|---|
| Declaration 2 | "**AI agents did a substantial part of the work reported here.** This is stated plainly so that the reader can judge the work correctly." | The second sentence is defensive | Keep the first sentence (not bold). Delete the second. |
| §1.4 | "an honest, documented record of what the box design is and what has and has not been verified" listed as a *contribution* | Honesty is a duty, not a contribution | Remove from the list (see rewrite §6b). |
| §3 | "The mold requirement R6 deserves comment." | Filler | Delete (moved to §7.4). |
| §7.6 | "a detector that rarely fires on anything cannot be credited with a low false-alarm rate as a strength" | Argumentative | "The low false-alarm rate on M18K is uninformative, because the detector also rarely fires on mold photos." |
| §7.7 | "In plain words, the model learned what 'healthy in the Zenodo cabin' looks like" | Colloquial | "The pattern is consistent with the model learning acquisition features of the Zenodo cabin rather than features of disease." |
| §11 | "The mold work is mostly a set of negative results, and that is its value." | Overclaims the value of negatives | "The mold-detection results are mostly negative. Their value lies in showing, with controlled protocols, where the brief's approach fails and why synthetic verification could not reveal it." |
| §11 | "without them the Zenodo numbers alone would have overstated the work badly" | Defensive | "Without these controls, the Zenodo results alone would suggest a working detector." |
| §13.1 | "The honest summary is that…" | "Honest" implies the rest is not | Replaced in §6c. |
| Throughout | Bold negations: "**no environmental target is shown to be met**", "**NOT PASSED**", "**FAIL**", "**does not discriminate**", "**Never done**" (more than 25 bold phrases) | Emphasis fatigue; reads as hedging | Keep bold only in table verdict cells. Plain text elsewhere. |
| §5, §10.2 | "High coverage … means the code does what its authors intended on the data they chose; it is not evidence that the box works." | Fine once; the idea recurs in §7.5 and §8.2 | Keep once in the Methodology chapter. |

---

## 5. Missing analysis an examiner expects

These can all be done **from numbers already in the thesis or in cited datasheets**, with no new experiments. The worked figures below are the examiner's own back-of-envelope checks, and are labelled as such. The student must recompute and own them before including anything.

### 5a. Hardware and control
1. **Condensation vs humidity target (critical design interaction).** At the RH targets, the dew point of the chamber air is high. By the Magnus formula (examiner's check): 25 °C at 90 % RH gives a dew point of about 23 °C, and 18 °C at 85 % RH about 15–16 °C. The thermal study's balance air temperatures with a cold-side fan are 10–16 °C (Table 4), and the cold-side fin surface will be colder than the air. So the cooler will almost certainly condense water continuously. It then acts as a dehumidifier working against the humidifier, which adds latent load the thermal study does not include. The thesis lists condensation only as an "open risk". It should be quantified (dew-point table against the cold-side temperature, plus a statement that latent load is excluded from Table 4).
2. **Sensor accuracy vs control band.** The DHT22 is specified at ±2 % RH (maximum ±5 %) [29]. The humidifier band is 85–90 %, which is only 5 points wide. So the sensor's maximum error equals the whole band, and the sensor was never tested above about 58 % RH (except breath at 100 %). An examiner expects this comparison and a recommendation (e.g. a sensor rated for high RH, or a calibration check at 85–90 %).
3. **Hysteresis and minimum-time analysis.** Use the thermal study's pull-down times (107–118 min) and the 3 min minimum ON/OFF to argue the expected cooler cycle period and relay switching rate. The behaviour model (Ch 6) could drive this with a simple first-order thermal plant, but only if it is actually run. Otherwise present it as an estimate.
4. **Power and supply budget.** The modelled cooler current is 14–16 A at 12 V, and the specified supply is at least 25 A. Add the fans, humidifier, pump (via buck) and relay coil, and show the margin. Energy: the thermal study's 2.3–3.8 kWh/day should be converted to cost per 17-day cycle and set against the offline / unreliable-power motivation in §1.1 (is a ~180 W load compatible with unreliable power?). This is the obvious engineering criticism of option A.
5. **Costed bill of materials (R9).** R9 is a hard requirement (USD 400 cap) and is "not shown". A costed BOM for the current build is basic FYP content. It needs prices from the team [TO FILL], but the table structure should be present.
6. **CO2 / ventilation balance.** The fan rule trades CO2 removal against RH loss. One paragraph estimating the air change rate the fans provide against the 10 air changes/hour assumed by the thermal study would connect §4.4 and §4.5. Needs a fan flow figure [TO FILL].
7. **Safety: a short FMEA-style table** (failure → effect → detection → mitigation) built from the firmware findings (Table 5) plus the hardware risks: stuck relay, probe out of soil, Peltier condensation, reservoir empty, supply over-current. The material already exists across §4.8, Table 5 and §12.1; it needs one table.

### 5b. Mold detection
8. **Spatial resolution vs thresholds.** Assuming the camera images the full 680 × 465 mm footprint at 640 × 480 (state this assumption), one pixel is about 1 mm, a 16 px sub-cell is about 17 × 16 mm, and `A_min` = 600 mm² is roughly a 24 × 24 mm patch, i.e. about 600 pixels (examiner's estimate). Relate this to how early green mold or cobweb would cover that area. This links R6, the camera choice and detection latency, and it is the analysis most clearly missing from Ch 7.
9. **Detection latency vs biology.** §2.2 says green sporulation appears about 3–5 days after the whitish stage [8]. State explicitly what warning lead time a colour-based rule could give at best, compared with the 17-day cycle. This is the engineering meaning of "late warning".
10. **Statistical power of the real-photo test.** The held-out HF test has 8 mold scenes and 11 no-mold scenes. State what difference in SUSPECT rate this could have detected (the CI widths in Table 8, roughly ±30–40 points at scene level, already show it). The fair conclusion is "no discrimination detected, and the test was too small to detect a moderate effect", which is stronger than the present text.
11. **Error analysis with images.** Figure 8 shows overlays, but there is no short analysis of *why* v2.2 fails (yellow straps, bag texture, green-tinted plastic?). Two or three annotated failure cases would add real insight.
12. **Answer the R6 question.** Given that the R6-compliant detector does not discriminate and the CNN approaches violate R6, recommend whether R6 should be revised (e.g. allow a frozen pretrained backbone with a healthy-only bank). This is the design conclusion the mold chapter currently avoids.

### 5c. Professional context (commonly required in engineering FYP rubrics; check the department's rubric)
13. **Standards and safety** (e.g. low-voltage DC wiring practice, fusing): a paragraph is enough. [TO FILL: cite only standards the student has actually checked.]
14. **Sustainability and economics:** energy use of the Peltier (point 4) and the offline motivation.
15. **Project management:** timeline of the work (dates already in the thesis: 4 Dec brief → 7–16 Dec bench tests → 16–19 Dec software). One table or Gantt-style figure.

---

## 6. Replacement text

All three texts use only facts stated in THESIS.md. Bracketed **[TO FILL]** items are facts the thesis does not supply.

### 6a. Abstract (replacement; about 290 words)

> Button mushrooms (*Agaricus bisporus*) need controlled temperature, humidity and CO2, and crops are lost to green mold and cobweb, which are hard to see early. This project addressed the design of a low-cost (USD 400 cap), offline, 80 L growing box targeting 18–25 °C, 85–90 % relative humidity and CO2 below 1000 ppm, with mold warning computed on a laptop from camera images. The project partner built and bench-tested an ESP32 sensor board (two DS18B20, DHT22, two soil probes, MH-Z14A), a four-channel relay stage and a pump, and sized a 12 V Peltier cooler by calculation. The fans, humidifier and cooler have not been tested as loads, and no multi-hour closed-loop run has been made, so no environmental target has yet been shown to be met. The software work, carried out largely by AI agents under the student's direction and never run on the hardware, comprises a behaviour model of the control firmware that exposed twelve risks (with uncompiled fixes), a serial-log checking tool, a read-only Wi-Fi status design, and four generations of mold detection evaluated on public photographs under pre-registered, cluster-level protocols. The rule-based RGB grid-cell detector required by the brief passed its synthetic logic checks but did not discriminate mold from healthy scenes on real public photos (cluster AUC 0.60, 95 % interval 0.48–0.69). A supervised CNN, a declared departure from the brief, scored near-perfectly on one controlled dataset but failed cross-domain. A healthy-only anomaly detector met its gates on that dataset with 20 healthy photos, but failed on a second dataset and raised false alarms on most healthy time-lapse photos. The results show where image-based mold warning fails and what evidence a real chamber would need. They are not a validated detector.
>
> **Keywords:** *Agaricus bisporus*; ESP32; environmental control; Peltier cooling; mold detection; anomaly detection; pre-registration; negative results.

(Note: "0.48–0.69" is the cluster-bootstrap interval 0.477–0.693 from Table 8, row A7, rounded.)

### 6b. Chapter 1 Introduction (replacement)

> # 1 Introduction
>
> ## 1.1 Background and motivation
>
> The button mushroom *Agaricus bisporus* is grown commercially in climate-controlled rooms in which temperature, relative humidity (RH) and carbon dioxide (CO2) are managed together. The transition from vegetative growth to fruiting requires lowering both temperature and CO2 [14]. The crop is also threatened by fungal competitors. Green mold, caused by *Trichoderma aggressivum*, has caused commercial epidemics [6], [7], and cobweb, caused mainly by *Cladobotryum* species, is among the most serious diseases of the crop [10]–[12]. Both spread quickly, yet their early stages are hard to see. Young green-mold mycelium is whitish, and the green colour appears only at sporulation [8]. Cobweb is white mycelium on a white bed.
>
> Commercial climate control is out of reach for small growers. This project, set by the partner's design brief of 4 December 2026, aimed at a small automated box: an 80 L clear polypropylene container (680 × 465 × 360 mm), one cycle of about 17 days on pre-colonised compost, manual harvest, a hard budget of USD 400, and fully offline operation, because the intended setting (urban Lebanon) has unreliable power and connectivity. [TO FILL: confirm motivation and setting with the partner and supervisor.]
>
> ## 1.2 Problem statement
>
> A low-cost, offline box must do three things. It must hold the climate the crop needs, in a sealed volume where ventilating to remove CO2 also dries the air and where cooling must be achieved within a tight power and cost budget. It must warn the grower of mold early enough to act, using only an inexpensive RGB camera, when the most dangerous competitor (cobweb) cannot be separated from healthy mycelium by colour in a single photograph. And it must report its status without depending on a network or a laptop for its basic control. The engineering question is whether these requirements can be met together with low-cost parts, and how each can be verified.
>
> ## 1.3 Aim and objectives
>
> The aim was to design, build and verify an automated growing box with laptop-side mold warning. The objectives were [TO FILL: confirm against the approved project proposal]:
>
> 1. Derive measurable requirements from the design brief and the hardware plan.
> 2. Build and bench-test the sensor board and each actuator.
> 3. Implement closed-loop control with hysteresis and fail-safes.
> 4. Detect mold on a laptop from RGB photographs.
> 5. Log data and provide read-only Wi-Fi status reporting.
> 6. Demonstrate a multi-hour run of the complete system.
>
> ## 1.4 Scope, division of work and use of AI
>
> The project had two sides. The hardware (wiring, sensors, relays, pump, cooler design, camera board) and the control firmware are the work of the project partner, Ameer [TO FILL: full name]. They are described in Chapters 4 and 10 from his documents and are not claimed here. The software work reported in Chapters 6–9 was carried out on the student's laptop between 16 and 19 December 2026, largely by AI agents (Claude Code, Anthropic) under the student's direction, as set out in the statement of AI use. [TO FILL: one or two sentences, in the student's own words, on what the student personally decided, checked and changed.] A project rule kept the software work off the hardware: no software in this report was compiled for or run on the boards. On 18 December 2026 the student decided that mold detection would be evaluated as a proof of concept on public photographs only. No image from the project's own chamber or camera was used.
>
> ## 1.5 Contributions
>
> 1. A requirements-to-evidence analysis of the box, showing which requirements are verified, which are not, and what test would verify each.
> 2. A behaviour model of the control firmware that identified twelve risks with no hardware cost to fix, including a stray serial character that disables automatic control and unlimited watering from a dry-reading probe, each with a proposed fix and a model test.
> 3. Host-side tools ready for bench work: a serial-log parser with 21 automated checks, and a read-only status-endpoint specification with a mock server.
> 4. A controlled evaluation of four mold-detection approaches on public data, using pre-registered criteria, locked single runs and cluster-level confidence intervals. It shows that the brief's rule-based RGB detector does not discriminate on real photographs, that a supervised CNN fails across domains, and that a healthy-only detector works with 20 healthy photos in one controlled dataset but not in another.
>
> ## 1.6 Structure of the report
>
> Chapter 2 reviews the literature. Chapter 3 states the requirements, and Chapter 4 the system design and its analysis. Chapter 5 sets out how each kind of evidence was produced and judged. Chapters 6–9 report the firmware review, mold detection and the host-side tools. Chapter 10 presents the evidence against each requirement. Chapter 11 discusses it, including threats to validity, and Chapter 12 concludes.

(Chapter numbers in 1.6 assume the restructuring in §2b: a Methodology chapter inserted as Ch 5, Implementation status merged into Ch 10, Limitations folded into Discussion. Adjust them if the structure is kept.)

### 6c. Conclusion (replacement for §13.1)

> ## 13.1 Conclusion
>
> This project set out to design and verify a low-cost, offline growing box for *Agaricus bisporus* with laptop-side mold warning. Against its objectives:
>
> 1. **Requirements** were derived and traced (Table 1, Table 14). Two remain contested between the original brief and the current build: the temperature targets and the heating/cooling method.
> 2. **Hardware.** The sensor board, relay stage and pump were built and bench-tested in single runs without reference instruments. The fans, humidifier and cooler have not been tested as loads.
> 3. **Closed-loop control** exists in firmware and ran in automatic mode on USB power, but has not been run with its actuators. The requirements on temperature, humidity and CO2 (R1–R3) are therefore not yet shown to be met. The thermal analysis indicates that the Peltier cooler can hold the range only with insulation and a cold-side fan, cannot hold 18 °C in a cold room without a heater, and draws 14–16 A at 12 V by calculation. A firmware behaviour model identified twelve risks relevant to unattended operation, with fixes proposed but not yet compiled.
> 4. **Mold warning** was not achieved for the box. The rule-based RGB detector required by the brief passed its synthetic logic checks but did not discriminate mold from healthy scenes on real public photographs. A supervised CNN failed its pre-registered cross-domain test. A healthy-only anomaly detector separated healthy from diseased *Agaricus* with 20 healthy photos in one controlled dataset, but failed on a second dataset and raised false alarms on healthy time-lapse photos. All mold results come from public photographs, and none from a growing chamber.
> 5. **Logging and status reporting** are available as tested host-side tools and a specification. Neither has been used with a real board.
> 6. **A multi-hour system run** has not been carried out.
>
> The main engineering findings are three. First, the cooling choice is the dominant design risk, in power, condensation and the absence of heating. Second, low-cost firmware faults, not hardware, are the most likely cause of failure in unattended operation. Third, synthetic verification by the same team that designs a detector cannot reveal whether it works on real images. Pre-registered tests on independent real data are needed, and on such data the brief's colour-rule approach failed. The next decisive steps are a multi-hour closed-loop run with all actuators connected, and a once-only evaluation of the frozen detectors on human-labelled images from the box camera.

(If §5 analyses such as dew point or the BOM are added, add one sentence each to point 3 and point 1 respectively.)

---

## 7. Smaller points

- **Table and figure order:** Table 4 (§4.4) appears before Table 3 (§4.5). "Table 5a" (§5) appears before Table 5 (§6.2). Table 9 (§7.5) appears before Table 8 (§7.6). Figures 5–6 appear in §10.1, after Figures 7–11. Figure 13 (§8.2) appears before Figure 12 (§10.2). Renumber everything in order of first appearance and regenerate the lists.
- **The Table of contents** lists chapters only. Add section numbers and page numbers in the final document.
- **The D-ZEN dataset** is a primary dataset (v3 and PoC) but is missing from the reference list ("Additional sources… [TO FILL]"). It must have a full reference entry before submission.
- **[TO FILL] count:** about 25 placeholders remain. Each visible placeholder in a submitted thesis costs marks. Separate them into those the student must fill (contribution, names, policy, BOM) and those to delete (e.g. the 22 Dec demo paragraph, the CHANGELOG note in Appendix B).
- **Figures 2, 3, 5, 6** are "reproduced pending consent". Obtain written consent from the partner before submission, or remove them.
- **§2.3** says the D-ZEN white-light subset "may be the same image set" as [16]. This matters for the literature comparison. Say what would confirm it, or leave the point out of the comparison.
- **Units and style:** this is mostly consistent. "CO2" should be CO₂ in the final typeset version.
- **Keywords:** "pre-registration" is method jargon. "Negative results" or "domain shift" are more findable.

---

## 8. What must not be changed

- The AI-use statement: shorten it and remove the register-style detail, but keep the plain declaration that AI agents produced most of the software and analysis, the tools used, the constraints, and what AI was not used for.
- Every negative result: v2.2 not discriminating (Table 8), v3 NOT PASSED (Table 10), PoC failure on D-MEND and M18K (Table 11), the cross-bank controls, the "not blind" statement for the PoC, the AI-made labels for D-HF, and the uncompiled firmware proposals.
- The four-way evidence labelling (measured / calculated / synthetic / public data). This is the thesis's best feature.
