# CORRECTIONS to THESIS.md (fact-check, 19 Dec 2026)

THESIS.md and THESIS.docx were not edited. Apply the same changes in both. Ranked, most serious first. "Current" is the exact text in THESIS.md. No code was run, no TEST image was opened and nothing was re-scored.

## MUST

**M1. Table 8, row A5: the scene-level labels are in the wrong order.** Per `14-review-fixes/results-register.md` A5, 1/6 is green mold, 3/8 is all mold and 3/11 is no-mold. As written, the thesis says only 1 of 6 no-mold scenes was flagged.
- Current: `| A5 | Scene level: no-mold / green / all mold | 1/6 (0.4–64.1 %); 3/8 (8.5–75.5 %); 3/11 (6.0–61.0 %); Fisher p = 1.0 |`
- Replace: `| A5 | Scene level: green / all mold / no-mold | 1/6 (0.4–64.1 %); 3/8 (8.5–75.5 %); 3/11 (6.0–61.0 %); Fisher p = 1.0 |`

**M2. Table 8, row A9: the datasets are mislabelled.** 49/75 is M18K (healthy beds), not HF no-mold. 24/40 is HF no-mold and 52/57 is HF green mold (register A9).
- Current: `| A9 | Old single-photo rule (before the check) | 49/75 = 65 % no-mold, 24/40 = 60 %, 52/57 = 91 % |`
- Replace: `| A9 | Old single-photo green rule (before the check) | M18K healthy 49/75 = 65 %; HF no-mold 24/40 = 60 %; HF green mold 52/57 = 91 % |`

**M3. Table 9 / Section 7.5 credits v2.2 with v2.1 results.** In the register, the v3-set rows (0 in 7.29 and 41.29 camera-weeks, 18/18, 22/25) are B4–B7, the pre-registered run of **v2.1**. v2.2 had only a regression re-score on the same set (B9). The v2b rows are from v2. This leaves "Synthetic verification of v2.2" unsupported.
- Current (Table 9 caption): `**Table 9. Synthetic verification results** (`07-mold-detection/04-tests-and-results`).`
- Replace: `**Table 9. Synthetic verification results** (`07-mold-detection/04-tests-and-results`). v2b rows: v2 tuned on CAM1 and tested once on CAM2. v3-set rows: pre-registered run of v2.1. The last two rows: v2.2 regression re-score on the same v3 set (not independent).`
- Current (first sentence after the table): `v2.1 failed three criteria on the v3 synthetic set; v2.2 fixed them.`
- Replace: `The v3-set detection and false-alarm figures above were obtained with v2.1, which failed three other pre-registered criteria (an engine crash, DEGRADED status during daily watering and a mushroom label on soft cobweb); v2.2 fixed these three and was re-scored on the same set.`

**M4. Section 2.3 contradicts Section 7.3 on whether the data of [16] is public.** Section 2.3 says the dataset of [16] (3,195 images, five classes, same group) is not public and cannot be reproduced. Section 7.3 then uses D-ZEN, a public Zenodo set from the same authors whose white-light subset is exactly 3,195 photos in the same five classes (`15-mold-v3/01-data/DATASETS.md`). An examiner will spot this immediately.
- Current: `taken under uniform white light; the dataset used in that paper is not public [16], and an earlier data paper by the same group describes a larger collection [17].`
- Replace: `taken under uniform white light; the paper states that its dataset was not released [16], and an earlier data paper by the same group describes a larger collection [17]. The same group later published a Zenodo dataset (D-ZEN, Section 7.3) whose white-light subset also has 3,195 photos in the same five classes; it may be the same image set, but this was not confirmed.`
- Current: `Third, the headline accuracies in [16] and [19] depend on data that cannot be reproduced and are not comparable with any result in this report.`
- Replace: `Third, the headline accuracies in [16] and [19] are not directly comparable with any result in this report: [19] uses unpublished data, and the v3 and proof-of-concept results on D-ZEN use different splits and cluster-level metrics.`

## SHOULD

**S1. The demo is not the box camera (Sections 7.9 and 11).** `15-mold-v3/09-demo-tuesday/DEMO-SCRIPT.md` uses a USB webcam, laptop webcam or phone with stand-in objects, and the frozen healthy-only PoC detector. The ESP32-CAM is "not connected unless rehearsed". The current wording suggests that the demo exercises the box's camera-to-laptop path.
- Current (7.9): `The planned camera demonstration of 22 December 2026 (Section 5) does not change these conclusions; at most it could show the camera-to-laptop path working.`
- Replace: `The demonstration planned for 22 December 2026 (Section 5) does not change these conclusions: it is planned to use a webcam or phone with stand-in objects and the healthy-only detector, not the box's ESP32-CAM, so at most it could show the laptop software running on live images.`
- Current (11): `The planned demonstration on 22 December 2026 could at most show the camera-to-laptop path; it would not test detection.`
- Replace: `The demonstration planned for 22 December 2026 (webcam or phone, stand-in objects) could at most show the laptop software running on live images; it would not test detection or the box camera.`
- Section 5: also check `A real-camera demonstration is **planned**` and consider `A live demonstration with a webcam or phone (not the box camera) is **planned**`.

**S2. "N = 20 or fewer" is not a tested result.** No N below 20 was run (POC-REPORT: "smaller N not tested").
- Current (Table 11): `**PASS**; N = 20 or fewer suffices`
- Replace: `**PASS**; N = 20 sufficed (smallest N tested)`
- Current (7.8 summary): `N = 20 or fewer healthy photos sufficed`
- Replace: `N = 20 healthy photos (the smallest bank tested) sufficed`

**S3. Table 11, D-HF at N = 20 is shown as not run, but it was run** (result.json: AUC 0.30–0.40 over the five seeds, recall 0/4).
- Current: `| D-HF (4 mold, 5 healthy clusters) | — | — | AUC 0.35 | INCONCLUSIVE |`
- Replace: `| D-HF (4 mold, 5 healthy clusters) | AUC 0.30–0.40; recall 0/4 | not run (37 healthy training photos) | AUC 0.35 (0.00–0.75); recall 0/4 | INCONCLUSIVE |`

**S4. Budget: "no budget file exists" is not accurate.** The 4 December brief has a cost estimate: electronics about USD 168, and a total of about USD 266–316 including consumables. That estimate is for the brief's design (option B), not the current build.
- Current (Table 1, R9): `[TO FILL: no budget file exists; Peltier kit and 25 A supply not re-costed]`
- Replace: `Not shown: the brief estimates about USD 168 for electronics (USD 266–316 with consumables) for its own design; the current build (Peltier kit, 25 A supply) has not been costed [TO FILL]`
- Current (12.1): `There is no costed parts list, so the USD 400 cap is unverified.`
- Replace: `Only the 4 December brief gives a cost estimate (about USD 266–316, for its own design); the current build has not been costed, so the USD 400 cap is unverified.`
- Current (Table 14): `| R9 budget | No costed list | [TO FILL] |`
- Replace: `| R9 budget | Brief's estimate only; current build not costed | Not shown |`

**S5. Figure 1: the caption does not match the figure, and a label overlaps the title text.** In the figure, dashed means "designed or laptop-only", and the camera board, which is built and self-tested, is dashed. The solid "Loads" box includes the cooler, which is designed only. The label "GPIO18/19/23/25" is printed over the header line. Re-run `make_figs.py` after moving that label, and fix the caption:
- Current: `Solid boxes: built and bench-tested parts; dashed: designed only.`
- Replace: `Solid boxes: built (test status as labelled in each box); dashed: switched off, designed only, or laptop software.`

**S6. Figure 8: the caption describes the overlay wrongly.** The PNG shows flagged pixels filled in yellow and flagged cells filled in magenta, not outlined. It does not mark which tiles are mold and which are no-mold.
- Current: `flagged pixels are outlined. The rule fires on green mold but also on healthy scenes.`
- Replace: `flagged pixels are shown in yellow and flagged cells in magenta. Tiles are not marked by label; yellow straps and bag texture are also flagged.`

**S7. Citation over-claims (Appendix F: [7], [15] and [26] were checked by record only; [19] by abstract only).**
- [19]. Current: `Jareanpon et al. report an imaging robot with twice-daily inspection` → Replace: `Jareanpon et al. report an intelligent farm system with twice-daily inspection`. The abstract does not say "robot".
- [26]. Current: `IoT systems for mushroom houses typically monitor and control temperature and humidity only [26].` → Replace: `One IoT system for mushroom cultivation, for example, monitors and controls temperature and humidity [26].` One paper that was not read cannot support "typically … only".
- [7]. Current (2.2): `it has since been reported in Europe [7].` → Replace: `the form *T. aggressivum* f. *aggressivum* was first reported in Europe in 2017 [7].` The title is "First report of T. a. f. aggressivum … in Europe". Green mold itself was already present in Europe before that. Also in 1.1, current: `and has been reported in new regions since [7]` → Replace: `and one form of it was first reported in Europe in 2017 [7]`.
- [15]. Its abstract was not read (references.md: "use only as a pointer"). Current (1.1): `Measurements in small-scale production rooms show that these conditions vary inside real rooms [15], so even commercial growers rely on continuous monitoring and control.` → Replace: `Environmental conditions have been measured inside small-scale production rooms [15].` In 2.1, current: `Measurements from small-scale production rooms show how climate varies inside real rooms [15].` → Replace: `Conditions inside small-scale production rooms have been measured [15].` (Alternatively, read [15] and keep the claim if it supports it.)

**S8. Table 10 in-domain "PASS" leaves out the source's caveat.** FINAL-REPORT notes that the false-alarm upper bound of 0.115 exceeds 0.10 and that macro-F1 (P4) was not computed.
- Current: `| PASS on the gates — treated as a shortcut warning |`
- Replace: `| PASS on the point-estimate gates (false-alarm upper bound 0.115 > 0.10; macro-F1 not computed) — treated as a shortcut warning |`

**S9. v1 real-photo AUC had no true labels** (`mold-detection-report.md`: "against a proxy label … That check had no true labels").
- Current: `it fired on 67 of 291 photos with a cell-level AUC of 0.64.`
- Replace: `it fired on 67 of 291 photos, with a cell-level AUC of 0.64 against a proxy label (no true labels).`

## Checked and found consistent (no change needed)

- **Abstract:** targets, parts list, "AUC 0.60, interval including 0.5", v3 NOT PASSED, and PoC PASS on Zenodo / FAIL on Mendeley / M18K false alarms.
- **PoC results (Table 11, 7.8, Figure 10):** every D-ZEN and D-MEND mean, worst-seed lower bound, N = all value and count, and the 568.6 s run time, RTX 3060, PyTorch 2.16.0, timm 1.0.32 and Python 3.14.4 match `locked-run-1/result.json`.
- **v3 (Table 10 values, 7.7):** all match FINAL-REPORT.md.
- **Software counts:** test counts and coverage (85, 200, 102, 127, 48 and 338 tests), the frozen SHA and the v1 numbers match their sources.
- **Bench tests:** Table 12 (DS18B20 pairs, DHT22, MH-Z14A, soil 4095/1331/1734, relay 290 mA, pump, AUTO at 66 % RH) matches the received reports and status.md.
- **Thermal study:** Table 4 and Figure 3 agree.
- **Appendix F:** the 15 + 19 + 1 split adds up to 35.
- **Demo:** the demo of Tue 22 Dec is described as planned and not held everywhere, and no demo result is claimed.
- **Figures 2–7 and 9–13:** captions match their content.
- **Not verified:** the count of 22 PoC unit tests (no project file records it). Run the Appendix D command or delete the number.
