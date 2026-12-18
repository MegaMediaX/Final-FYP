# DRAFT - FYP report skeleton: Automated Agaricus bisporus growing box

STATUS: DRAFT for Marven to edit. Written 2026-12-18 by a Claude helper from the project files, answering examiner issue C4 / fix 3 (12-academic-review/review.md). Numbers [n] refer to references.md. Markers: [TO BE FILLED: needs board], [TO BE FILLED: needs Ameer], [MARVEN TO CONFIRM]. No result is invented; mold results are synthetic or AI-labelled and are written that way.

Title (working): Design, control and mold-warning software for an automated Agaricus bisporus growing box. Student: Marven [MARVEN TO CONFIRM name, ID, year]. Hardware owner: Ameer [needs Ameer]. Supervisor: [not named in any file]. University of Balamand, Mechatronics BEng.

## Declaration, AI use and contribution
[MARVEN TO CONFIRM: paste final text from ai-use-and-contribution-DRAFT.md. Integrity hold until it exists.]

## Abstract
[TO BE FILLED, write last, 150-250 words: problem; what was built (two ESP32 boards, relays, Peltier cooler, camera board, laptop detector); what was verified and how (models, synthetic tests; bench results only if they exist); honest headline: mold detection verified on synthetic data, not validated on real chamber images, negative on public real photos; main limitation: no multi-hour physical run unless added. Do NOT put synthetic rates or "0 false alarms in 41 camera-weeks" in the abstract.] Keywords: Agaricus bisporus, ESP32, environmental control, Peltier cooling, mold detection.

## 1. Introduction (600-900 words)
1.1 Background: button mushrooms are grown in climate-controlled rooms; fruiting depends on lowering temperature and CO2 [14]; competitors include green mold (T. aggressivum) [6],[8] and cobweb (Cladobotryum) [11]. Project: 80 L clear PP box (680x465x360 mm), ~17-day cycle on pre-colonised compost, USD 400 cap, offline (urban Lebanon, unreliable power) [needs Ameer to confirm the motivation].
1.2 Problem: hold the target climate, warn of mold, report status, cheaply and locally.
1.3 Aim/objectives [MARVEN TO CONFIRM against the proposal]: (1) requirements from brief/plan; (2) build and bench-test sensor board and each actuator, one step at a time; (3) closed-loop control with hysteresis and fail-safes; (4) laptop-side mold detection from RGB photos; (5) logging and read-only Wi-Fi design; (6) multi-hour system run [needs board; none exists].
1.4 Scope and contribution: no CNN, no grayscale, RGB grid cells (brief). Who did what: [MARVEN TO CONFIRM; see design-decision-record-DRAFT.md]. State AI help plainly.
1.5 Structure [fill last].

## 2. Literature review (written, about 1,040 words; 35 references in total, of which 15 were verified by content or page and 20 by bibliographic record only, see references.md Count)
2.1 Growing conditions. Button mushroom crops are produced in controlled rooms where temperature, RH and CO2 are managed together. A review of primordia formation concludes that lowering both temperature and CO2 is needed to trigger fruiting; in one reported experiment, a room held at 25 C and ventilated to CO2 below 1000 ppm developed only as far as smooth undifferentiated primordia, after which no further development was observed, and fruiting continued only when the temperature was reduced to 18 C; an unventilated room cooled to 18 C (CO2 above 3000 ppm) showed no morphological change beyond some early knots until ventilation below 1000 ppm was applied; and holding about 5000 ppm CO2 slowed development (two mushrooms per flask against six under standard conditions) [14]. In that study the standard conditions were the control and the 25 C ventilated room was a treatment. It gives temperature reduction as a necessary trigger together with lower CO2, but no single setpoint table [14]. Measurements from small-scale Agaricus production rooms show how climate varies inside real rooms [15]. No source reviewed here states "18-25 C, 85-90 % RH, CO2 below 1000 ppm" as one recommended set; these values come from the project's own brief and plan, and the CO2 limit agrees in direction with [14]. [TO BE FILLED: add a grower guide or textbook for A. bisporus temperature and RH by stage; none was found and verified.] In a closed 80 L box CO2 must be removed by ventilation (the project's fans switch on above 1000 ppm) and ventilation dries the air, so fans and humidifier interact; the project's design review flagged this (continuous fans during pinning dry the air) and left it open.

2.2 Fungal competitors. Green mold in A. bisporus compost was traced to Trichoderma aggressivum, which caused a commercial epidemic and was formally separated from other Trichoderma by [6]; it has since been reported in new regions [7]. Grower guidance describes the early stage as whitish mycelium that is hard to identify, with a slight compost-temperature rise and a smell, and dark green sporulation within about three to five days [8]. A camera looking for green therefore sees the late, sporulating stage. Molecular detection exists for earlier warning but needs laboratory methods [9]; vision-only detection must be stated as a limited, late warning. Cobweb, caused mainly by Cladobotryum spp. (C. mycophilum is the most commonly reported in A. bisporus), is a fine, fast-spreading white mycelium over casing and mushrooms [10],[11]; reviews describe it as among the most serious diseases of white button mushrooms, with fungicide resistance complicating control [11],[12]. Cobweb is white on a white bed, so colour alone separates it poorly; the project's requirements therefore specify growth rate per cell. A hyperspectral study found cobweb-infected caps spectrally different early on [13], but that needs a hyperspectral camera, not a 640x480 RGB module.

2.3 Image-based detection. Published work found is mostly deep learning. Albayrak et al. benchmarked 20 pre-trained CNNs on 3,195 Agaricus images in five classes (healthy, bacterial blotch, dry bubble, cobweb, wet bubble) under uniform white light; the dataset is not public [16]; an earlier data paper describes a larger collection [17]. Yacharam and Chandra Sekhar used a Random Forest on texture/edge filter features, not colour thresholds, for pixel segmentation and argued diseased images are scarce [18]. Jareanpon et al. report an imaging robot, twice-daily inspection and a deep-learning model for fungal disease in Sajor-caju mushrooms, precision 94.35 %, F1 89.47 %, n = 13,500, detection within roughly 6-12 h [19]. HSV colour histograms have been used to classify growth stages of Pleurotus mycelium cultures, with a CNN variant reported separately [20]. Lightweight detectors exist for oyster-mushroom grading, not disease [21]. Observations: none publishes numeric colour thresholds for green mold on brown compost or cobweb on white mycelium, so thresholds here came from the project's own photos; most images are of mushrooms or bags, not a fixed top-down view over time, so transfer is unproven; headline accuracies in [16],[19] depend on non-reproducible data and are not comparable to the synthetic checks here.

2.4 Colour constancy and statistics. Auto white balance changes the apparent colour of mold. Grey-world, the assumption that average scene colour is grey, goes back to Buchsbaum [3]; "shades of gray" generalises it [4] and a survey compares estimators [5]. The detector uses a reference card and grey-world-style normalisation; a project colour check found raw thresholds fragile (a +/-10 % red/blue shift changed flagged counts 2-4 times, under 2 % after grey-world normalisation; mold-detection-report.md s7.1). For small samples the Clopper-Pearson exact interval [1] is classical, conservative (coverage above nominal); alternatives such as Wilson are discussed in [2]. The project uses Clopper-Pearson for detection counts and an exact Poisson bound for false-alarm rates, per camera, not pooled.

2.5 Sensing and control. The ESP32 is a dual-core 2.4 GHz Wi-Fi/Bluetooth SoC [27]. The DHT22/AM2302 is a capacitive RH/temperature sensor specified at +/-2 % RH (max 5 %) and +/-0.5 C [29]. The DS18B20 is a 1-Wire thermometer, +/-0.5 C from -10 to +85 C [30]. The MH-Z14A is an NDIR CO2 module with zero-point self-calibration and a range command [31]. The OV2640 is a UXGA sensor with on-chip compression and programmable white balance and exposure via SCCB [28]. Prior IoT work on mushroom houses typically monitors/controls temperature and humidity only [26]. [TO BE FILLED: add reviewed papers on CO2 or camera monitoring in mushroom houses if found; none verified.]

2.6 Peltier cooling. The cooler is four TEC1-12705 modules on a cold plate. The project thermal study (10 Dec) models heat load and capacity and concludes that at 35 C outside the kit as delivered covers 18-25 C only with 5 cm insulation and a small margin, about twice the margin with a cold-side fan [project study; no external citation verified]. [TO BE FILLED: supply the study's third-party teardown reference and the TEC1-12705 datasheet.]

2.7 IoT and MQTT. MQTT is an OASIS publish/subscribe standard, v3.1.1 [32] and v5.0 [33]. ESP-IDF's ESP-MQTT supports MQTT 5.0 and its examples verify the broker with a certificate bundle over TLS [34]; ESP-TLS offers CA or bundle verification and warns that skipping verification risks a fake server [35]. The project's Wi-Fi design is currently a read-only HTTP status endpoint, not MQTT; MQTT is covered in 13-iot-architecture/.

2.8 Gap. No reviewed work combines a low-cost offline fixed-camera RGB method with per-cell growth over time for green mold and cobweb on a bed, evaluated with exact intervals and a frozen configuration. The project addresses this in design and synthetic verification only; real-bed validation is absent. Do not strengthen to "novel" without reading more [MARVEN TO CONFIRM]; the earlier note's "novel" came from a few queries.

## 3. Requirements (600 words)
Table (ID, requirement, source, pass test): R1 18-25 C; R2 RH 85-90 % (humidifier on below 85, off at 90); R3 CO2 below 1000 ppm (fans on above 1000, off below 800); R4 pump below 60 % soil, 10 min lockout; R5 offline, controller independent of laptop; R6 mold warning, RGB grid cells, no grayscale, no CNN (requirements.md 1.1-1.5); R7 logging; R8 Wi-Fi reporting (plan step 7); R9 USD 400 cap, each component justified [needs Ameer: no budget file]; R10 safety (fuse per load, flyback diodes, common ground, relays off at boot). Pass tests for R1-R5 [TO BE FILLED: needs board]. Open: brief and current files differ (see design-decision-record-DRAFT.md); brief stage targets (24-25 case run, 16-18 pinning, 16-22 fruiting) vs a single 18-25 C range [needs Ameer].

## 4. System design (1,500 words plus figures: block diagram, schematic, relay/fuse diagram, control state diagram, thermal plot)
4.1 Architecture as of 16 Dec [needs Ameer to confirm final]: sensor board NodeMCU-32S (2xDS18B20 GPIO33, DHT22 GPIO27, 2 soil probes GPIO34/35 with supply GPIO26, MH-Z14A UART2 GPIO16/17 9600 baud, 8-ch active-high relay board, 4 used: humidifier GPIO18, fans GPIO19, pump GPIO23, cooler GPIO25); camera board NodeMCU-32S with 2xESP32-CAM over UART plus DS3231, OFF in current build; laptop for mold detection.
4.2 Sensor board. Bench (10 Dec, no reference instrument): DS18B20 2/2 found, 16-21 C; DHT22 room 20.2 C / 57.8-58.3 %RH, breath peak 28.3 C / 100 %; soil dry 4095, wet 1331 and 1734 (cup of water, not compost); CO2 room 995 to 969 ppm, breath 5000 ppm full scale. DHT22 never tested at 85-90 %RH; no outdoor CO2 zero-calibration recorded. [TO BE FILLED: needs board: reference comparison, in-substrate calibration, CO2 zero.] Soil probe type conflict (resistive+LM393 in reports, capacitive in hardware.md) [needs Ameer].
4.3 Camera board. OV2640 [28], 640x480 JPEG quality 12, DS3231 at 0x68; 7 Dec self-test 3/3 captures per camera, links PASS. Camera firmware answers CAPTURE and PING; controller sends CAPTURE; wiring-test sketches PING only. [needs Ameer: single protocol; needs board: capture with current firmware.] Auto white balance/exposure still on (brief forbids). One camera (plan.md) vs two (hardware.md) unresolved.
4.4 Cooling. 4xTEC1-12705, 4x80 mm fans, 30 A relay, 20 A fuse, 5 cm XPS, cold-side fan required. Study (calculation): heat gain at 35 C outside, 25 C inside: 64 W uninsulated, 33 W with 2 cm, 25 W with 5 cm; kit as delivered about 36 W, with cold-side fan about 64 W; model current 14-16 A at 12 V (unmeasured). Thermostat on above 24 C, off at or below 21 C, 3 min minimum. All section-10 verification tests open; no heater. [needs board.]
4.5 Humidity. USB ultrasonic float-type humidifier on CH1; on below 85, off at 90; 30 s minimum switching; forced off if DHT22 invalid. Mists from a PC USB port; not tested through relay; current unmeasured.
4.6 CO2/ventilation. Two 12 V fans (0.21 A each) on one channel; on above 1000 ppm or RH above 95; off below 800 and RH below 90; 3 min CO2 warm-up. Not bench-tested.
4.7 Control. AUTO default, relays off at boot; pump 5 s pulse below 60 % soil, 10 min lockout; 1 s tick, sensors 5 s, soil 60 s; serial commands A,F,H,C,P; cooler uses DHT22 air temperature (DS18B20 fallback). 08-control-sim models this from a read of the .ino text, not hardware. State diagram and threshold table [TO BE FILLED].
4.8 Power/protection. Fuses 3x2 A, 1x1 A, 1x20 A; flyback diodes; common ground; buck 5.00 V; 12 V supply at least 25 A, rating unknown; battery runtime open. [needs board/Ameer.]

## 5. Implementation (300 words)
Arduino core 2.0.17, OneWire 2.3.8, DallasTemperature 4.0.6, Adafruit DHT. Firmware owner: Ameer. This work compiled, uploaded and ran nothing [MARVEN TO CONFIRM].

## 6. Firmware review (700 words)
Static read of automatic_control_code.ino, Python behaviour model, 12 ranked proposals (13 diff files) for Ameer, none applied, compiled or bench-tested (09-firmware-review/README.md). Findings: 1 any stray command enters MANUAL; 2 pump pulses at first soil reading after every reset; 3 unplugged soil probe reads dry, pump waters every 10 min; 4 cooler can start about 2 s after boot (millis, not 1 s), skipping the 3 min minimum OFF; 5 resets under 3 min apart disable CO2 control; 6 ERR cutoff only when both redundant sensors fail (header line 30 wrong); 7-12 manual cooler skips minimum, noise in buffer, long-command truncation, NUL truncation, manual pump ignores lockout, 49.7-day millis wrap. Method limit: a hand re-implementation can share the reader's misunderstanding; independent check was a second AI read. [needs Ameer: which proposals accepted; needs board: bench check each.] Claim none verified.

## 7. Mold detection (2,000 words; frame as synthetic verification and AI-label agreement, never real-world accuracy)
7.1 Requirements: grid cells, RGB only, no CNN, laptop, growth rate per cell, reference re-taken at casing, advisory output.
7.2 Method: 640x480 cut into 16x16 sub-cells; 5x5 form a cell; 1,200 sub-cells, 48 cells (8x6); per-sub-cell mean RGB history; patch flagged if it spreads faster than the bed; green/teal rule, white anomaly WATCH-only; reference card and grey-world-style normalisation [3]-[5]; v1, critic (3 Critical), v2, v2.1, v2.2 in one table; state-machine figure [fill].
7.3 Datasets: HF oyster-bag Trichoderma set 291 photos, 28 scenes, Apache-2.0 per card [24],[25], AI labels (160 mold, 80 no-mold, 51 excluded; spot-check agreement 90/85/45 %; 5 scenes carry both labels); M18K growth sample 150 Agaricus bed photos [22], healthy label assumed, image-data licence unconfirmed; Mendeley [23] download incomplete, unused. None is the project's camera or an Agaricus bed with casing; no real chamber time-lapse exists.
7.4 Protocol: tune on synthetic CAM1, freeze (SHA-256), test once on CAM2; pre-registered CAM3-5; exact intervals [1],[2]; per camera. Declare departures: tuning on synthetic data against the design's own rule (at requester's instruction); HF held-out scenes not unseen (green rule derived from all 291 photos; examiner H1); photo-check pre-registration first committed after scoring (H2).
7.5 Real photos FIRST: HF held-out: green mold 2/57 flagged (3.5 %, exact 95 % CI 0.4-12.1 %), 1 of 6 scenes; no-mold 4/40 (10.0 %, CI 2.8-23.7 %); dark mold 4/17; the flag rate is not higher on mold than on no-mold. M18K healthy 0/75 at photo level, but photos come from a few beds, so the photo-level interval is not honest; at block level (5 blocks of 15 consecutive shots) it is 0/5, exact 95 % CI 0-52 %; the detector is nearly silent on M18K, which shows silence not discrimination; old single-photo rule fired on 49/75. Conclusion: negative result, no evidence of discrimination on public real photos. v2 green rule, one photo per scene: 10/11 green, 9/16 no-mold fired. Scene level, held-out (14-review-fixes/analysis/scene-analysis.md; descriptive, scenes were seen in rule design and labels are AI-made): scenes with any SUSPECT green 1/6 (exact 95 % CI 0.4-64.1 %), dark 2/2, mold pooled 3/8 (8.5-75.5 %), no-mold 3/11 (6.0-61.0 %); Fisher p = 1.0. Scene-cluster bootstrap difference mold minus no-mold [-0.187, 0.101]. AUC of the flagged-area score: mold pooled vs no-mold 0.598 (scene-cluster bootstrap 95 % 0.477-0.693), green only 0.577 (0.441-0.669); 0.5 is no discrimination. Some scenes (G007, G024) carry both mold and no-mold photos, so the two scene lists are not fully independent.
7.6 Synthetic verification (logic checks only): v2 on CAM2: 0 false alarms, green 8/8, cobweb 0/4; v2.1 on CAM3-5 (pre-registered, scored once): 0 false-alarm episodes in 41.29 camera-weeks, green/teal 18/18, median delay 4 h, cobweb WATCH-only 22/25, failed 3 criteria; v2.2 fixed them on the same data (regression, not independent); about 40 % frames paused in watered runs. Every time: synthetic, self-generated, not a real false-alarm rate.
7.7 Limits: no real time-lapse; thresholds guessed; shared assumptions; cobweb WATCH-only; JPEG mapping and mm2 scale assumed; camera firmware never run; AI labels only; dark-mold policy decided with no dark mold in dev; photo-level intervals too narrow (clustered); mold under casing invisible; black mold undetected.
7.8 Needed: real 17-day no-mold run with card; locked white balance/exposure; event logging; grid calibration photo; real JPEG header; human labels with Cohen's kappa.

## 8. Data logging (400 words)
fyplog reads a saved serial capture (never opens a port), writes CSV, 21 pass/fail checks for steps 2-6 and 8, plots; 102 tests, 98 %; fixtures synthetic; no real log; demo passes a pump boot-pulse check the real firmware would fail (examiner M9). [needs board: first real capture; in-band fractions of T, RH, CO2.]

## 9. Wi-Fi / IoT (500 words)
Design only: STA with AP fallback, read-only GET / and /status, no remote control, JSON schema fyp-sensor-status/1, loopback mock, 127 tests; board-side memory/timing are estimates (11-wifi-design/). No Wi-Fi code in firmware (grep zero hits); step 7 not started. MQTT status and the recommended architecture: 13-iot-architecture/ (nothing of it exists in firmware). If MQTT is adopted cite [32]-[35]. [needs Ameer: HTTP or MQTT, alert delivery undefined; needs board: measured heap/flash.]

## 10. Testing and results (800 words)
10.1 Bench results that exist (single runs, no reference instrument): relay click test 11 Dec; pump test 15 Dec on a separate 5 V supply, 2 A fuse not fitted, current 0.1-0.4 A a label estimate; sensors as 4.2; camera self-test 7 Dec; 16 Dec AUTO on USB with one DS18B20 ERR (loose wire).
10.2 Software tests (code logic, not accuracy): 08-control-sim 85 (99.8 %); 09 model-patched 200; 10-data-logging 102 (98 %); 11-wifi 127 (99 %); 06-integration 48 (99 %); 07 code 338, molddet2 97 % (examiner re-run).
10.3 System tests: [TO BE FILLED: needs board: fans (step 2), humidifier (3), cooler (5), AUTO (6), Wi-Fi (7), pull-down (8); setup, instrument, duration, result, graph. Minimum: one multi-hour AUTO run with in-band fractions, one pull-down curve, one real ESP32-CAM photo set.]
10.4 Traceability table [fill].

## 11. Discussion (700 words)
What the work shows (documented, consistent design; strong evaluation discipline; candid negatives) and does not show (box meets targets; mold detection works on real images). Why a near-silent detector is not specific (4/40 vs 2/57). Trade-offs: Peltier vs PTC (brief rejected Peltier for dew point/COP; no record of why adopted) [needs Ameer]; fans vs humidity; offline vs IoT; cost vs USD 400 [needs Ameer]. Safety: pump after reset, ERR handling, stray-command MANUAL.

## 12. Limitations (400 words)
No physical evidence yet; cooler untested; synthetic-only mold results; AI labels; clustered data; HF leakage; assumed JPEG/scale; firmware/patches never compiled; Wi-Fi unbuilt; control model reproduces text only; dataset licences partly unchecked; AI authorship. Use review.md section 6 ("must not claim") as checklist.

## 13. Conclusion and future work (400 words)
Conclusions must match the evidence [MARVEN TO CONFIRM after bench work]. Future work in examiner order: bench evidence; real chamber time-lapse with card; human labels; scene-level statistics; pinned environment and reproduce scripts; settle scope/roles.

## References
See references.md (35 entries; renumber if changed). Style IEEE [MARVEN TO CONFIRM department style].

## Appendix A. Evidence map
Paths under /home/marven/Documents/Final-FYP/; strength: P project doc, M model/test, S synthetic, L AI-labelled photos, B bench record, X external.
1. brief, goals, USD 400, offline, no CNN: 00-inbox-raw/extracted/Fyp-balamand/Ameer_Design_Brief_2026-12-04.md; 05-research-findings/02-documents-analysis.md s1; 01-project-overview/overview.md (P)
2. targets 18-25 C/85-90 %/1000 ppm, steps 2-8: 00-inbox-raw/status.md, plan.md; 04-remaining-work/remaining.md (P)
3. architecture, pins, relays: 00-inbox-raw/hardware.md; 05-research-findings/03-code-analysis.md s2.1 (P)
4. thresholds/timings match firmware: 03-code-analysis.md s2.2 (P, static)
5. sensor bench tests: 05-research-findings/04-reports-analysis.md s1 (B)
6. relay 11 Dec, pump 15 Dec: 04-reports-analysis.md s1 (B)
7. thermal study: 04-reports-analysis.md s2; thermal_study/ (P, calculation)
8. camera protocol/tests: 03-code-analysis.md s3; 04-reports-analysis.md s1 (P/B)
9. firmware risks, 12 proposals: 08-control-sim/docs/findings.md; 09-firmware-review/README.md, proposals/, doc-corrections.md, opus-review.md (M)
10. model tests: 08-control-sim/, 09-firmware-review/model-patched/ (M)
11. detector design v1/v2: 07-mold-detection/02-design/ (P)
12. mold requirements: 07-mold-detection/00-requirements/requirements.md (P)
13. results, protocol, limits: 07-mold-detection/05-reports/mold-detection-report.md s5-8 (S, L)
14. photo-check numbers: 07-mold-detection/05-reports/photo-check-report.md; 04-tests-and-results/photocheck/ (held-out-summary.json, per-photo-held.csv, PROTOCOL.md, FROZEN.txt) (L)
15. HF label quality: 04-tests-and-results/hf-labels/labels-clean-summary.md (L, AI)
16. datasets/licences: 07-mold-detection/01-sample-data/downloads/DOWNLOADS.md (P)
17. literature search: 07-mold-detection/01-sample-data/search-papers.md (X, two errors corrected in references.md)
18. synthetic evaluations: 04-tests-and-results/synthetic-v2-evaluation.md, synthetic-v3-evaluation.md, synthetic-v3-evaluation-v2.2.md (S)
19. frame reader/viewer: 07-mold-detection/06-integration/ (M)
20. logging: 10-data-logging/INDEX.md, docs/checks.md, docs/formats.md (M)
21. Wi-Fi design: 11-wifi-design/spec.md, status.schema.json, open-questions.md, opus-review.md (M, design)
22. IoT/MQTT architecture: 13-iot-architecture/ (design only)
23. examiner verdict: 12-academic-review/review.md (P)
24. roles: 02-team-and-roles/team.md (nothing assigned)
25. helper register for AI statement: 07-mold-detection/INDEX.md; INDEX.md "Autonomous run" (P)

## Appendix B. Missing evidence checklist
1 bench logs (fans, humidifier, cooler, AUTO, pull-down); 2 real ESP32-CAM photos, a real CAM1 JPEG, a grid calibration photo; 3 human labels of HF held-out split and M18K sample; 4 signed design decision record; 5 signed AI statement; 6 source for A. bisporus RH/temperature bands, thermal-study references, TEC1-12705 datasheet; 7 dataset licence confirmations (M18K image data, HF card); 8 teammates' consent for their material.

## Appendix C. Helper register
Copy the table from 07-mold-detection/INDEX.md [TO BE FILLED].

## Appendix D. Reproduction commands
From mold-detection-report.md s10 after examiner M5 fixes; the 06-integration INDEX commands were rewritten for molddet2 under review fix L4 (executed on a fake stream in scratch folders); re-run them before submission.
