---
title: "Design, Control and Mold-Warning Software for an Automated *Agaricus bisporus* Growing Box"
subtitle: "Final Year Project Report — DRAFT FOR SUBMISSION"
author: "Marven [TO FILL: full name and student ID]"
date: "19 December 2026"
---

# Title page

**Design, Control and Mold-Warning Software for an Automated *Agaricus bisporus* Growing Box**

Final Year Project report

Student: Marven [TO FILL: full legal name] — Student ID: [TO FILL]

Project partner / hardware and firmware owner: Ameer [TO FILL: full name; confirm role]

Supervisor: [TO FILL: supervisor name and title — no project file names the supervisor]

Institution: University of Balamand [TO FILL: confirm faculty, department and exact degree title, e.g. BE Mechatronics Engineering]

Submission date: 19 December 2026

Status of this document: complete draft prepared from the project files on 19 December 2026. Every number in it is copied from a project file (Appendix A gives the evidence map). Items marked **[TO FILL: ...]** are facts that no project file records and that only the student, the team or the supervisor can supply.

---

# Declaration of originality and statement of AI use

## Declaration

[TO FILL: Use the university's required declaration wording and sign it. The text below is a draft; delete any sentence that is not true before signing.]

I declare that this report describes work carried out for my Final Year Project. Where the work of others — teammates, published authors, dataset creators, or software tools including generative AI — has been used, it is acknowledged in the text, in the statement below and in the reference list. I accept responsibility for every statement and number in this report.

Signed: ______________________ Date: ______________ Supervisor acknowledgement: ______________________

University / department AI policy consulted: [TO FILL: policy name, date, and whether it was confirmed with the supervisor]

## Statement of generative-AI use (plain statement)

**AI agents did a substantial part of the work reported here.** This is stated plainly so that the reader can judge the work correctly.

1. **Tools.** Claude Code (Anthropic), run as a lead session that started and directed many helper agents built on Claude models of three sizes (recorded in the project registers as Haiku, Sonnet and Opus). Earlier Claude sessions were also used on the hardware owner's side: the sensor-board schematic carries the footer "Drawn by Claude for Ameer, 7 Dec 2026", and several wiring-test sketches and review documents in the received files carry "Claude" in their names. [TO FILL: any other AI tool used — chat assistants, translators, grammar checkers, code completion.]
2. **What the AI agents produced.** According to the project's own registers (`INDEX.md` "Autonomous run", `07-mold-detection/INDEX.md` "Helper register", `15-mold-v3/INDEX.md`), AI agents wrote essentially all of the software in this report and most of the analysis documents:
   - requirements extraction from the design brief; the file inventory and the analysis of the received documents, code and test reports;
   - the mold-detection designs v1 and v2, their adversarial reviews, the code of `molddet` and `molddet2` (v2.2), the photo check, the synthetic image generator and all synthetic data;
   - all image labels of the Hugging Face photo set (first pass, re-checks and spot checks were all done by AI agents; no human reviewed any image);
   - all evaluation runs, statistics and pre-registration documents, the supervised v3 study and the healthy-only proof of concept, including model selection and locked scoring;
   - the Python behaviour model of the control firmware, the twelve firmware-fix proposals, the data-logging tool, the Wi-Fi design and mock server, and the IoT architecture note;
   - an independent examiner-style review and re-review of the work, the reference checks, the draft documents in `06-deliverables/`, and **the first full draft of this thesis** (written by an AI agent on 19 December 2026 from the project files).
3. **How the agents were directed.** The project index records the instruction to "let it run autonomously for 24 hours; the lead decides" (17–18 December 2026), with hard limits: no compiling, uploading or touching any board; received files read only; nothing pushed or sent. The decision that mold detection is a proof of concept on public data only, with no real chamber ever tested, is recorded as the student's decision of 18 December 2026 (`15-mold-v3/04-reports/POC-REPORT.md`). [TO FILL: which other scope, rule and acceptance decisions were the student's own.]
4. **What AI was not used for.** No data, measurement, bench result or reference was intentionally fabricated. Every result in this report is labelled as one of: measured on hardware (by the hardware team), computed on synthetic data, computed on public photos with AI-made labels, or computed on public photos with the dataset's own labels. References were checked against their bibliographic records by an AI agent; which ones had their content read is recorded in Appendix F and in `06-deliverables/references.md`.
5. **The student's own contribution.** [TO FILL: State truthfully, in your own words, what you personally designed, built, wired, coded, decided, checked, changed or rejected. Do not claim design decisions or code that the agents produced. Suggested structure: (a) decisions you made; (b) what you read and checked yourself, and how; (c) what you changed or rejected; (d) any hardware work you did with Ameer.]
6. **Contribution of the team.** The hardware build, bench tests (7–16 December 2026), schematics, thermal study and firmware come from the hardware owner's files (Ameer). [TO FILL: confirm with Ameer who did what, and which parts on his side were AI-assisted; obtain his written consent for the use of his files and figures in this report.]

A task-by-task register of AI work is given in Appendix C.

---

# Abstract

Button mushrooms (*Agaricus bisporus*) need controlled temperature, humidity and CO2, and their crop can be lost to green mold and cobweb. This project aimed to automate a low-cost (USD 400 cap), offline 80 L growing box targeting 18–25 °C, 85–90 % relative humidity and CO2 below 1000 ppm, with laptop-side mold warning from camera images. The hardware team built and bench-tested an ESP32 sensor board (two DS18B20, DHT22, two soil probes, MH-Z14A), a four-channel relay stage and a pump, and sized a Peltier cooler by calculation. No fan, humidifier, cooler or multi-hour automatic run has been tested, so **no environmental target is shown to be met.** The software, produced largely by AI agents under the student's direction, comprises a firmware behaviour model with twelve uncompiled fix proposals, a log-checking tool, a read-only Wi-Fi status design and several mold-detection studies. The brief's RGB grid-cell detector passes its synthetic logic checks but **does not discriminate mold on real public photos** (AUC 0.60, interval including 0.5). A supervised CNN study, a declared departure from the brief's no-CNN rule, was near-perfect on one controlled cabin dataset but failed cross-domain (verdict NOT PASSED). A healthy-only anomaly detector met its gates on that cabin dataset with about 20 healthy photos, failed on a second dataset and raised false alarms on most healthy time-lapse photos. These are proof-of-concept results on public data only; no real chamber was tested.

**Keywords:** *Agaricus bisporus*; ESP32; environmental control; Peltier cooling; mold detection; anomaly detection; pre-registration; proof of concept.

---

# Table of contents

- Declaration of originality and statement of AI use
- Abstract
- List of figures
- List of tables
- Abbreviations
- 1 Introduction
- 2 Literature review
- 3 Requirements
- 4 System design
- 5 Implementation status
- 6 Firmware review and control-behaviour model
- 7 Mold detection
- 8 Data logging
- 9 Wi-Fi reporting and IoT design
- 10 Testing and results
- 11 Discussion
- 12 Limitations
- 13 Conclusion and future work
- References
- Appendix A Evidence map
- Appendix B Response to the examiner-style reviews
- Appendix C Register of AI helper work
- Appendix D Reproduction commands
- Appendix E Design decision record (open)
- Appendix F Reference verification status
- Appendix G Conflicts between source documents

# List of figures

- Figure 1. System architecture of the growing box as recorded on 16 December 2026.
- Figure 2. Automatic-control wiring schematic (sensor ESP32, four relays, cooler relay), Rev A, 11 December 2026.
- Figure 3. Calculated Peltier cooling capacity against chamber heat gain at 35 °C outside (thermal study, 10 December 2026; not measured).
- Figure 4. Control thresholds and hysteresis bands of the firmware as read from the source code.
- Figure 5. CO2 sensor bench test, 10 December 2026.
- Figure 6. Humidity sensor bench test, 10 December 2026.
- Figure 7. Processing pipeline of the RGB grid-cell detector v2.2.
- Figure 8. v2 green-rule overlay on public Hugging Face photos.
- Figure 9. Photo-check SUSPECT rates on held-out public photos with exact 95 % intervals.
- Figure 10. Healthy-only proof of concept: cluster AUC against bank size N on the two usable datasets.
- Figure 11. Comparison of mold-detection approaches by cluster AUC on the Zenodo and Mendeley test sets.
- Figure 12. Browser viewer of the detector output (fake stream of synthetic frames).
- Figure 13. Data-logging tool output on an idealised synthetic log (not a real run).

# List of tables

- Table 1. Requirements, sources and pass tests.
- Table 2. Sensor-board pin and relay assignment.
- Table 3. Control thresholds and timings in the firmware.
- Table 4. Thermal-study heat gain and balance temperatures (calculated).
- Table 5. Firmware-review findings and proposals.
- Table 6. Mold-detection approaches studied.
- Table 7. Datasets used for mold detection.
- Table 8. Real-photo results of the v2.2 photo check.
- Table 9. Synthetic verification results (logic checks only).
- Table 10. Supervised v3 locked-test verdict.
- Table 11. Healthy-only proof-of-concept verdict per domain.
- Table 12. Bench tests that exist.
- Table 13. Software test suites.
- Table 14. Requirement traceability.

# Abbreviations

ABC — automatic baseline calibration; AP — access point; AUC — area under the ROC curve; AWB — auto white balance; CI — confidence interval; CNN — convolutional neural network; COP — coefficient of performance; CV — cross-validation; FA — false alarm (rate); GPIO — general-purpose input/output; HF — Hugging Face; JSON — JavaScript Object Notation; MQTT — Message Queuing Telemetry Transport; NDIR — non-dispersive infrared; PP — polypropylene; RH — relative humidity; ROC — receiver operating characteristic; STA — station (Wi-Fi client) mode; TEC — thermoelectric cooler; UART — universal asynchronous receiver-transmitter; XPS — extruded polystyrene.

---

# 1 Introduction

## 1.1 Background

The button mushroom *Agaricus bisporus* is grown commercially in climate-controlled rooms in which temperature, relative humidity (RH) and carbon dioxide (CO2) are managed together. The change from vegetative growth to fruiting depends on lowering both temperature and CO2 [14]. Environmental conditions have been measured inside small-scale production rooms [15].

The crop is also exposed to fungal competitors. Green mold, caused by *Trichoderma aggressivum*, produced a commercial epidemic in *A. bisporus* compost [6] and one form of it was first reported in Europe in 2017 [7]. Cobweb, caused mainly by *Cladobotryum* species, is a fast-spreading white mycelium over the casing and mushrooms and is counted among the most serious diseases of the crop [10], [11], [12]. Early detection matters because both spread quickly, but the early stages are hard to see: young green-mold mycelium is whitish, and only the later sporulation is green [8].

The project described here is a small, automated growing box. According to the hardware owner's design brief of 4 December 2026, the aim was a fully automated *A. bisporus* box in an 80 L clear polypropylene (PP) container (680 × 465 × 360 mm), run for one cycle of about 17 days on pre-colonised compost, with manual harvest, a hard budget cap of USD 400, and offline operation because the intended setting (urban Lebanon) has unreliable power and connectivity. [TO FILL: confirm the motivation and setting with Ameer and the supervisor.]

## 1.2 Problem statement

The box must (a) hold the climate the crop needs, (b) warn of mold early enough for the grower to act, and (c) report its status to the grower, while staying cheap, safe and independent of a network or a laptop for its basic control.

## 1.3 Aim and objectives

The aim was to design, build and verify an automated growing box with laptop-side mold warning. The objectives, as reconstructed from the brief, the hardware plan and the software scope decision, were [TO FILL: confirm against the graded project proposal]:

1. Derive requirements from the design brief and the hardware plan.
2. Build and bench-test the sensor board and each actuator, one hardware step at a time.
3. Run closed-loop control with hysteresis and fail-safes.
4. Detect mold on a laptop from RGB photographs (redefined on 18 December 2026 as a proof of concept on public data only; no real chamber photos are used).
5. Log data and design read-only Wi-Fi reporting.
6. Demonstrate a multi-hour run of the whole system.

Objectives 2 and 6 are only partly met (Chapter 10); objective 4 is met only as a proof of concept with mostly negative results (Chapter 7).

## 1.4 Scope and contribution

The project had two sides. The **hardware side** (board wiring, sensors, relays, pump, cooler design, camera board and the control firmware) is owned by the project partner Ameer; this report describes it from his files and does not claim it. The **software side** reported here was produced on the student's laptop between 16 and 19 December 2026, largely by AI agents (see the AI-use statement): a review and behaviour model of the control firmware, a log-checking tool, a Wi-Fi status design, and mold-detection studies. An explicit project rule forbade the software work from compiling, uploading or touching any board, so **no software in this report has run on the hardware.**

The intended contributions are therefore:

- an honest, documented record of what the box design is and what has and has not been verified;
- a set of host-side tools (behaviour model, fix proposals, log checker, status schema and mock server) ready for bench work;
- a carefully controlled set of mold-detection studies on public data, with pre-registered criteria, locked scoring and exact or cluster-level confidence intervals, whose main findings are negative or limited.

[TO FILL: the student's own contribution, consistent with the AI-use statement.]

## 1.5 Structure of the report

Chapter 2 reviews the literature on growing conditions, fungal competitors, image-based disease detection, colour constancy and the sensing hardware. Chapter 3 states the requirements. Chapter 4 describes the system design and Chapter 5 its implementation status. Chapter 6 reports the firmware review and behaviour model. Chapter 7, the largest, covers mold detection. Chapters 8 and 9 cover data logging and the Wi-Fi and IoT design. Chapter 10 gathers all test evidence, Chapter 11 discusses it, Chapter 12 lists limitations and Chapter 13 concludes. The appendices hold the evidence map, the response to the examiner-style reviews, the AI-helper register, reproduction commands, the open design decision record, the reference verification status and the conflicts found between source documents.

---

# 2 Literature review

## 2.1 Growing conditions

Button-mushroom crops are produced in rooms where temperature, RH and CO2 are managed together. A review of primordia formation concludes that lowering both temperature and CO2 is needed to trigger fruiting [14]. In one experiment reported there, a room held at 25 °C and ventilated to CO2 below 1000 ppm developed only as far as smooth, undifferentiated primordia, after which no further development was observed, and fruiting continued only when the temperature was lowered to 18 °C. An unventilated room cooled to 18 °C (CO2 above 3000 ppm) showed no morphological change beyond some early knots until it was ventilated below 1000 ppm, and holding about 5000 ppm CO2 slowed development (two mushrooms per flask against six under standard conditions) [14]. In that study the standard conditions were the control and the 25 °C ventilated room was a treatment. The review gives temperature reduction as a necessary trigger together with lower CO2, but no single set-point table [14]. Conditions inside small-scale production rooms have been measured [15].

No source reviewed here states "18–25 °C, 85–90 % RH, CO2 below 1000 ppm" as one recommended set. These values come from the project's own brief and plan; the CO2 limit agrees in direction with [14]. The design brief itself gave stage-dependent temperatures (24–25 °C case run, 16–18 °C pinning, 16–22 °C fruiting), which the later plan replaced by a single 18–25 °C range (Appendix E). [TO FILL: add a grower guide or textbook for *A. bisporus* temperature and RH by stage; none was found and verified.]

In a closed 80 L box CO2 must be removed by ventilation, and ventilation dries the air, so the fans and the humidifier interact. The hardware owner's design review flagged this (continuous fans during pinning dry the air) and left it open.

## 2.2 Fungal competitors

Green mold in *A. bisporus* compost was traced to *Trichoderma aggressivum*, which caused a commercial epidemic and was formally separated from other *Trichoderma* species by Samuels et al. [6]; the form *T. aggressivum* f. *aggressivum* was first reported in Europe in 2017 [7]. Grower guidance describes the early stage as whitish mycelium that is hard to identify, accompanied by a slight compost-temperature rise and a smell, with dark green sporulation within about three to five days [8]. A camera looking for green therefore sees the late, sporulating stage. Molecular methods can detect *Trichoderma* earlier but need laboratory work [9]; vision-only detection must be described as a limited, late warning.

Cobweb, caused mainly by *Cladobotryum* spp. (*C. mycophilum* is the most often reported in *A. bisporus*), is a fine, fast-spreading white mycelium over the casing and the mushrooms [10], [11]. Reviews describe it as among the most serious diseases of white button mushrooms, with fungicide resistance complicating control [11], [12]. Cobweb is white on a white bed, so colour alone separates it poorly; the project's requirements therefore specify growth rate per grid cell as the main cue. A hyperspectral study found cobweb-infected caps spectrally different early on [13], but that needs a hyperspectral camera, not a 640 × 480 RGB module.

## 2.3 Image-based disease detection

Most published work found is based on deep learning. Albayrak et al. benchmarked 20 pre-trained CNNs on 3,195 *Agaricus* images in five classes (healthy, bacterial blotch, dry bubble, cobweb, wet bubble) taken under uniform white light; the paper states that its dataset was not released [16], and an earlier data paper by the same group describes a larger collection [17]. The same group later published a Zenodo dataset (D-ZEN, Section 7.3) whose white-light subset also has 3,195 photos in the same five classes; it may be the same image set, but this was not confirmed. Yacharam and Chandra Sekhar used a Random Forest on texture and edge-filter features, not colour thresholds, for pixel segmentation of mushroom diseases, and argued that images of diseased mushrooms are scarce [18]. Jareanpon et al. report an intelligent farm system with twice-daily inspection and a deep-learning model for fungal disease in Sajor-caju mushrooms, with precision 94.35 % and F1 89.47 % on n = 13,500 and detection within roughly 6–12 h [19]. HSV colour histograms have been used to classify growth stages of *Pleurotus* mycelium cultures, with a CNN variant reported separately [20]. Lightweight detectors exist for oyster-mushroom grading, not disease [21]. One IoT system for mushroom cultivation, for example, monitors and controls temperature and humidity [26].

Three observations follow. First, none of these works publishes numeric colour thresholds for green mold on brown compost or for cobweb on white mycelium, so the thresholds in this project had to come from its own data. Second, most images are of individual mushrooms or bags, not a fixed top-down view of a bed over time, so transfer to a box camera is unproven. Third, the headline accuracies in [16] and [19] are not directly comparable with any result in this report: [19] uses unpublished data, and the v3 and proof-of-concept results on D-ZEN use different splits and cluster-level metrics.

Public datasets used in this project are described in Section 7.3: the M18K multi-purpose dataset [22], the Mendeley mushroom disease dataset of cultivation bags [23], a Hugging Face *Trichoderma* oyster-mushroom set [24], [25], and a Zenodo dataset of *Agaricus* disease images under controlled illumination by the same group as [16], [17] [TO FILL: add the Zenodo record (record 20260929, Albayrak, Golcuk and Aktas, 2026, CC BY 4.0) to the reference list after checking it; it is not in the verified list].

## 2.4 Colour constancy and small-sample statistics

Automatic white balance changes the apparent colour of mold. The grey-world assumption — that the average colour of a scene is grey — goes back to Buchsbaum [3]; "shades of grey" generalises it [4], and a survey compares colour-constancy estimators [5]. The v2 detector uses a reference card and grey-world-style normalisation. A project colour check found raw thresholds fragile: a ±10 % red/blue shift changed flagged counts by two to four times, and grey-world normalisation reduced the change to under 2 % (`07-mold-detection/04-tests-and-results/hf-colour-profile.md`, section 5).

For small samples the Clopper–Pearson exact interval [1] is the classical choice and is conservative; alternatives such as the Wilson interval are discussed by Brown, Cai and DasGupta [2]. The project uses Clopper–Pearson intervals for detection counts, exact Poisson bounds for false-alarm rates, and — after the first examiner review — cluster (scene-level) bootstrap intervals wherever photos are not independent.

## 2.5 Sensing and actuation hardware

The ESP32 is a dual-core 2.4 GHz Wi-Fi and Bluetooth system-on-chip [27]. The DHT22/AM2302 is a capacitive RH and temperature sensor specified at ±2 % RH (maximum ±5 %) and ±0.5 °C [29]. The DS18B20 is a 1-Wire digital thermometer with ±0.5 °C accuracy from −10 to +85 °C [30]. The MH-Z14A is an NDIR CO2 module with a zero-point self-calibration command and a range command [31]. The OV2640 is a UXGA image sensor with on-chip compression and programmable white balance and exposure over its control bus [28]. The cooler uses TEC1-12705 thermoelectric modules; no datasheet for them was checked, and the cooler model rests on a third-party teardown cited inside the project's thermal study [TO FILL: supply the thermal study's references and the TEC1-12705 datasheet].

## 2.6 IoT protocols

MQTT is an OASIS publish/subscribe standard, version 3.1.1 [32] and version 5.0 [33]. Espressif's ESP-MQTT library supports MQTT 5.0, and its examples verify the broker with a certificate bundle over TLS [34]; ESP-TLS offers verification by CA certificate or bundle and warns that skipping verification is meant only for testing [35]. The project's Wi-Fi design is a read-only HTTP status endpoint, not MQTT; MQTT appears only as a possible extension (Chapter 9).

## 2.7 Gap

No reviewed work combines a low-cost, offline, fixed-camera RGB method using per-cell growth over time for green mold and cobweb on a bed, evaluated with exact intervals and a frozen configuration. This project addresses that combination in design, in synthetic verification and in a public-data proof of concept only. Validation in a real chamber was placed out of scope on 18 December 2026. The reference search was limited (Appendix F), so no claim of novelty is made.

---

# 3 Requirements

The requirements below were collected from the design brief of 4 December 2026, the hardware owner's status and plan files of 16 December 2026, and the mold-detection requirements extracted from those documents (`07-mold-detection/00-requirements/requirements.md`). Where the brief and the later files disagree, both are recorded (Appendix E).

**Table 1. Requirements, sources and pass tests.**

| ID | Requirement | Source | Pass test | Status |
|---|---|---|---|---|
| R1 | Chamber air 18–25 °C (cooler ON above 24 °C, OFF at or below 21 °C) | status.md, plan.md, software.md | Multi-hour AUTO run: fraction of time in band; pull-down curve | Not tested (no cooler test) |
| R2 | RH 85–90 % (humidifier ON below 85 %, OFF at 90 %) | status.md, software.md | AUTO run: fraction of time in band | Not tested (humidifier not tested as a load) |
| R3 | CO2 below 1000 ppm (fans ON above 1000 ppm, OFF below 800 ppm) | status.md, software.md | AUTO run with CO2 log | Not tested (fans not tested) |
| R4 | Watering: pump pulse when soil below 60 %, 10 min lockout | software.md, firmware | Bench pulse test; AUTO run | Pump bench-tested 15 Dec on a separate supply |
| R5 | Offline; the controller runs without the laptop or a network | brief | Run with laptop disconnected | Design property; not tested as a run |
| R6 | Mold warning from RGB photos on a laptop: grid cells and sub-cells, RGB only (no grayscale), no trained CNN, growth rate per cell as the main cue, reference re-taken at casing, advisory output | brief; requirements.md 1.1–1.6 | Detection on real chamber images | Not validated; public-data proof of concept only (Chapter 7) |
| R7 | Logging (content not specified) | requirements.md 1.7 | Log captured and checked | Tool built; no real log exists |
| R8 | Wi-Fi status reporting to the grower | plan.md step 7 | Status page reachable on the farm network | Design and mock only |
| R9 | Budget cap USD 400; every component justified | brief, status.md | Costed parts list | Not shown: the brief estimates about USD 168 for electronics (USD 266–316 with consumables) for its own design; the current build (Peltier kit, 25 A supply) has not been costed [TO FILL] |
| R10 | Electrical safety: fuse per load, flyback diodes, common ground, relays OFF at boot | handoff.md, brief | Inspection; boot test | Partly (relays OFF at boot in code; fuses and diodes in schematic; pump bench test ran without its 2 A fuse) |

The mold requirement R6 deserves comment. The brief bans grayscale processing and trained CNNs and asks for growth rate per grid cell because white cobweb and white mycelium cannot be separated by colour in one photo. Two of the mold studies in Chapter 7 (v3 and the healthy-only proof of concept) use pretrained CNN backbones and therefore **depart from R6**; this departure is declared in Section 7.4 and those studies are treated as exploratory public-data studies, not as the delivered detector.

Two requirements remain contested between the brief and the later files: the temperature target (stage targets 24–25 / 16–18 / 16–22 °C in the brief against a single 18–25 °C range later) and the heating and cooling method (PTC heater, with Peltier explicitly rejected, in the brief; Peltier cooler and no heater later). No file records who changed them or why (Appendix E). [TO FILL: confirm with Ameer and the supervisor which targets the project is graded against.]

---

# 4 System design

This chapter describes the design as recorded in the hardware owner's files of 11–16 December 2026 (`hardware.md`, `software.md`, `plan.md`, the schematics and the thermal study). The design is the hardware team's; it is summarised here so that the software chapters can be read in context. Where the files disagree, the later file is followed and the conflict is listed in Appendix G.

## 4.1 Architecture

The settled design (`plan.md`, "Settled design") uses two ESP32 boards and a laptop (Figure 1):

- a **sensor/control board** (NodeMCU-32S) that reads all climate sensors, runs the control loop and drives four relays; it must keep running if the laptop or the network fails;
- a **camera board** (NodeMCU-32S) that commands two ESP32-CAM modules over wired UART and keeps time with a DS3231 real-time clock; this board is **switched off in the current build**;
- a **laptop** that would receive photos, run mold detection and keep logs.

![Figure 1. System architecture of the growing box as recorded on 16 December 2026. Solid boxes: built (test status as labelled in each box); dashed: switched off, designed only, or laptop software. Drawn for this report from hardware.md and plan.md.](figures/fig01-architecture.png)

The 4 December brief described a different architecture (one ESP32, one Wi-Fi ESP32-CAM, a PTC heater, Peltier cooling rejected). No file records the decision to change; the options are set out in Appendix E.

## 4.2 Sensor board and actuators

**Table 2. Sensor-board pin and relay assignment** (`hardware.md`, firmware source).

| Function | Part | Connection |
|---|---|---|
| Substrate/air temperature | 2 × DS18B20 | GPIO33, 1-Wire, 4.7 kΩ pull-up |
| Air temperature and RH | DHT22 | GPIO27 |
| Soil moisture | 2 probes | analogue GPIO34 and GPIO35; probe supply switched on GPIO26 |
| CO2 | MH-Z14A (NDIR) | UART2 on GPIO16/17, 9600 baud, automatic baseline calibration off |
| Relay CH1 | humidifier (USB ultrasonic, 5 V) | GPIO18 |
| Relay CH2 | intake and exhaust fans (12 V) | GPIO19 |
| Relay CH3 | pump (SHX-150 type, 5 V) | GPIO23 |
| Relay CH4 | coil of a 30 A automotive relay switching the cooler (12 V) | GPIO25 |

The relay board is an eight-channel, active-high SRD-05VDC board with four channels used; the trigger jumpers are set so that the 3.3 V GPIO switches a channel ON when HIGH, and the code sets every relay OFF before the pins become outputs. Every load has its own fuse close to the supply: 20 A cooler, 2 A fans, 2 A humidifier, 2 A pump, 1 A relay coil (Figure 2). A 12 V supply of at least 25 A feeds the cooler and, through an XL4016 buck converter, a 5 V rail for the relay board, humidifier and pump. All grounds are joined. Flyback diodes are fitted across the pump motor and the automotive relay coil.

![Figure 2. Automatic-control wiring schematic, Rev A, 11 December 2026 ("Not yet built or tested" at the time it was drawn). Source: Ameer's project files (`sensorcode/docs`); footer states it was drawn by Claude for Ameer. Reproduced pending Ameer's consent.](figures/fig02-control-schematic.png)

Several details differ between the hardware files: the soil probes are described as resistive (LM393 module) in one place and capacitive in another; the pump flyback diode is a 1N5819 in the schematic and a 1N4007 in another file; the pump pulse is 2 s in the schematic and 5 s in the code after 15 December; the buck output is 5.1 V in the schematic and was set to 5.00 V on 16 December. These are listed in Appendix G. [TO FILL: Ameer to confirm the as-built values.]

## 4.3 Camera board

The camera board drives two ESP32-CAM modules (OV2640 sensor, 640 × 480 JPEG, quality 12) over wired UART and timestamps images with a DS3231 RTC at I2C address 0x68. The plan file says one camera on the lid in a light-tight box; the hardware file says two cameras. The command protocol exists in three versions in the files (SNAP/PING, CAPTURE/CAPTURE_OK and PING/PONG) and is still open. The camera board is off in the current build, so no camera is integrated with the box.

## 4.4 Cooling design

The cooler is a "240 W" kit of four TEC1-12705 thermoelectric modules in parallel with four 80 mm fans, switched by the 30 A automotive relay through a 20 A fuse, with 5 cm of extruded polystyrene (XPS) on the outside of the box and a 12 V fan required on the cold-side fins. There is no heater in the current design.

The cooler is sized by a calculation-only thermal study dated 10 December 2026 (`thermal_study/cooling system thermal study report.docx`), summarised in Table 4 and Figure 3. Its model assumes 35 °C outside air, 14 W of internal gain and 10 air changes per hour.

**Table 4. Thermal-study heat gain and balance temperatures (calculated, not measured).**

| Quantity | No insulation | 2 cm XPS | 5 cm XPS |
|---|---|---|---|
| Heat gain at 25 °C inside (W) | 64 (47 walls + 2.7 air + 14 internal) | 33 | 25 |
| Heat gain at 18 °C inside (W) | 99 | 46 | 32 |
| Balance temperature, kit A as delivered (°C) | 29.8 — cannot hold 25 °C | 23.9 — marginal | 19.3 — holds range, small margin |
| Balance temperature, kit B with cold-side fan (°C) | 25.1 — marginal | 16.1 — holds range | 10.3 — holds range |
| Pull-down time with kit B (min) | — | 118 | 107 |

Kit capacity is calculated as 36 W at 25 °C and 30 W at 18 °C for 179 W electrical input as delivered (A), and 64 W and 53 W for 187 W input with a cold-side fan (B). The modelled supply current is 14–16 A at 12 V (model values 14.9, 14.7, 15.6 and 15.3 A); at 15 V the model gives about 20 A and 294 W for about 60 W of cooling. The study estimates 2.3–3.8 kWh per day and notes that direct sun would add about 150–200 W, which no configuration could remove. None of these values has been measured.

![Figure 3. Calculated cooling capacity of the 240 W Peltier kit against chamber heat gain, 35 °C outside, 12 V supply. Dots are balance temperatures. "Not yet measured." Source: Ameer's thermal study (10 December 2026); reproduced pending consent.](figures/fig03-cooling-capacity.png)

Two consequences follow. First, the cooler only holds the 18–25 °C range with insulation and, for a useful margin, a cold-side fan. Second, with no heater the box cannot hold 18 °C when the room is colder; the study says so explicitly. The PTC heater of the 4 December brief would address this, and the brief also rejected Peltier cooling because of its low coefficient of performance, high current and the risk of condensation on the cold side — the same issues the thermal study quantifies.

## 4.5 Control logic

The firmware (`sensorcode/automatic_control_code/automatic_control_code.ino`, owned by Ameer, built with the Arduino ESP32 core 2.0.17, OneWire 2.3.8, DallasTemperature 4.0.6 and the Adafruit DHT library) implements bang-bang control with hysteresis and minimum switching times (Table 3, Figure 4). It runs on a 1 s tick, reads the climate sensors every 5 s and the soil probes every 60 s, starts in AUTO mode with all relays OFF, and accepts single-letter serial commands (A for AUTO; F, H, C and P with arguments for manual fan, humidifier, cooler and pump control).

**Table 3. Control thresholds and timings in the firmware** (read from the source; see `08-control-sim/docs/findings.md`).

| Actuator | ON when | OFF when | Protection |
|---|---|---|---|
| Humidifier | RH < 85 % | RH ≥ 90 % | 30 s minimum between switches; forced OFF if DHT22 reading invalid |
| Fans | CO2 > 1000 ppm or RH > 95 % | CO2 < 800 ppm and RH < 90 % | CO2 ignored for 3 min warm-up after boot |
| Cooler | air T > 24 °C | air T ≤ 21 °C | 3 min minimum ON/OFF; DHT22 air temperature, DS18B20 as fallback; forced OFF if both fail |
| Pump | soil < 60 % | after a 5 s pulse | 10 min lockout between pulses |

![Figure 4. Control thresholds and hysteresis bands of the firmware as read from the source code (drawn for this report from Table 3; no measured data).](figures/fig04-control-bands.png)

The thresholds put the humidifier band inside the RH target and the cooler band inside the temperature target. The fan rule has a known interaction with humidity: ventilating to remove CO2 also lowers RH, which can switch the humidifier on. This was noted in the hardware owner's design review and is untested.

## 4.6 Mold-warning design

The mold warning runs on the laptop and is advisory only; it never drives an actuator. Its requirements (R6), the designs v1 and v2 and the later studies are described in Chapter 7.

## 4.7 Data logging and reporting

The design has the sensor board print status lines over USB serial, a laptop tool that parses and checks captured logs (Chapter 8), and a read-only Wi-Fi status endpoint for the grower (Chapter 9). None of these is connected to the hardware yet.

## 4.8 Safety design

Safety measures in the design are: relays OFF at boot; the cooler current never passing through the small relay board (it drives only the coil of the 30 A relay); a fuse per load; flyback diodes; common ground; no loads powered from the ESP32's USB 5 V pin; sensor-failure cutoffs for the humidifier and cooler; and minimum switching times to protect the Peltier and the relays. The cold-side condensation risk of the Peltier plate and the lack of a float switch on the humidifier reservoir are open (Section 12.1).

---

# 5 Implementation status

Table 5a summarises what exists, using four categories that are kept separate throughout this report: **built and bench-tested** on hardware by the hardware team; **built but untested** as a load or system; **designed only** (documents, schematics, calculations); and **software run only on a laptop** with synthetic, simulated or public data.

**Table 5a. Implementation status (as of 19 December 2026).**

| Part | Status | Evidence |
|---|---|---|
| Sensor board with 2 × DS18B20, DHT22, 2 soil probes, MH-Z14A | Built and bench-tested (single runs, 10 December) | sensor test reports and graphs |
| Relay board, 4 channels | Built; click test passed (11 December) | relay test report |
| Pump via relay | Bench-tested on a separate 5 V supply (15 December); 2 A fuse not fitted in that test | pump test report |
| AUTO mode | Ran on USB power on 16 December; one DS18B20 read error (loose wire); humidifier relay switched ON at 66 % RH | status.md |
| Fans, humidifier as relay loads | Built; never tested as loads | status.md, plan.md |
| Peltier cooler | Kit present; designed by calculation; never powered in the box | thermal study |
| 12 V supply rating, final fuses | Open | status.md |
| Camera board with 2 × ESP32-CAM and DS3231 | Self-test on 7 December (3/3 captures per camera); **off** in current build | camerascode README |
| Wi-Fi in firmware | Does not exist | firmware source |
| Firmware fixes (12 proposals) | Text diffs only; never compiled | 09-firmware-review |
| Control behaviour model | Laptop software, 85 tests | 08-control-sim |
| Data-logging tool | Laptop software, 102 tests; only synthetic logs | 10-data-logging |
| Wi-Fi status design and mock | Laptop software, 127 tests; no firmware | 11-wifi-design |
| Mold detection v2.2 | Laptop software; synthetic and public photos only | 07-mold-detection |
| Mold v3 and proof of concept | Laptop/GPU software; public photos only | 15-mold-v3 |
| Multi-hour run, pull-down test, CO2 zero calibration | **Never done** | — |

The software side was deliberately kept off the hardware: the project rule (`HANDOFF-AMEER.md`, `INDEX.md`) forbids compiling, uploading or touching any board from the laptop work. The integration between the boards and the laptop software has therefore been exercised only with fake data streams (`07-mold-detection/06-integration`, 48 tests).

A live demonstration with a webcam or phone (not the box camera) is **planned for Tuesday 22 December 2026**. It has not taken place at the time of writing, and no result from it appears in this report. [TO FILL after 22 December: what was shown, on which hardware, and what happened — or delete this paragraph.]

---

# 6 Firmware review and control-behaviour model

## 6.1 Method

Because the firmware could not be compiled or run from the laptop side, it was reviewed by reading. To make the reading testable, an AI helper wrote a Python model of the control logic (`08-control-sim`) that reproduces the firmware's state machine, thresholds, timers and serial parser line by line. The model was then checked against the source by a separate reviewer (`08-control-sim/docs/opus-fidelity-check.md`), which added six further risks (X1–X6). The model has 85 tests with 99.8 % line coverage. It shows what the code text says, not what the board does: boot timings are in `millis()` and approximate, and sensor physics is not modelled.

## 6.2 Findings and proposals

The review produced twelve findings, each with a note, a minimal unified diff against a text copy of the original sketch, a bench check and a model test showing the behaviour before and after (`09-firmware-review`). All 13 diffs (12 individual plus one combined) apply cleanly to the copy with `git apply --check`; **none has been compiled or tested on hardware**. A patched copy of the model has one flag per proposal and 200 tests (99.7 % line coverage), including the original 85 with all patches off.

**Table 5. Firmware-review findings and proposals, in ranked order** (`09-firmware-review/README.md`).

| Rank | # | Finding | Proposed fix |
|---|---|---|---|
| 1 | 01 | Any line other than `A`, including line noise and `H0`, silently puts the board in MANUAL, where nothing reacts to sensors and nothing times out | Explicit `M` command, ignore unknown lines, 15 min manual timeout, keep the cooler cutoff |
| 2 | 02 | The pump pulses at the first soil reading after every reset, because the lockout is held only in RAM | Count boot as a pulse |
| 3 | 08 | A probe out of the soil or a broken wire reads dry, so the pump waters every 10 min without limit | Stop after 3 pulses that did not raise the reading |
| 4 | 04 | The cooler can start about 2 s after boot (by `millis()`), skipping its 3 min minimum OFF time; a reset loop can cycle the Peltier relay | One-line change to the initial timer |
| 5 | 09 | Resets less than 3 min apart keep CO2 control off for as long as they continue | Warm-up handling change (needs a bench check first) |
| 6 | 03 | The error cutoff acts only when both redundant temperature sensors fail; the header comment overstates it | Correct the comment; optional report line |
| 7 | 10 | Manual `C1` skips the cooler's 3 min minimum OFF | Respect the timer unless forced |
| 8 | 05 | Noise left in the serial buffer breaks the next `A` | Clear buffer on a 1 s gap |
| 9 | 07 | Lines over 7 characters are cut silently | Reject long lines |
| 10 | 06 | A NUL byte truncates the command | Reject NUL |
| 11 | 11 | Manual pump commands ignore the soil reading and lockout | Apply the lockout |
| 12 | 12 | The CO2 warm-up restarts every 49.7 days (`millis()` wrap) | Wrap-safe comparison |

The review also lists 11 places where documents or header comments do not match the code (`09-firmware-review/doc-corrections.md`), including an earlier statement that the cooler could start "about 1 s" after boot; the corrected figure from the model is about 2 s.

## 6.3 Trade-offs

The proposals change behaviour in ways the hardware owner must accept. With proposals 02 and 04 together, a board that keeps resetting stops running actuators: resets less than 3 min apart mean no cooling, and less than 10 min apart mean no automatic watering, silently. Proposal 01 changes the meaning of `H0`, which the bench notes used to enter manual mode. The limits chosen (15 min, 3 pulses) are suggestions. The firmware is Ameer's and these are recommendations only; whether any was adopted is [TO FILL: Ameer].

---

# 7 Mold detection

This chapter is the largest part of the software work. It reports four generations of mold detection — the rule-based designs v1 and v2 (the delivered detector, v2.2), a supervised CNN study (v3) and a healthy-only anomaly-detection proof of concept — together with every failure. **No result in this chapter comes from the project's own chamber or camera.** On 18 December 2026 the student decided that no real chamber would be tested and that mold detection would be reported as a proof of concept on public data only (`15-mold-v3/04-reports/POC-REPORT.md`).

## 7.1 Requirements and their consequences

The mold requirements (R6; `07-mold-detection/00-requirements/requirements.md`) were extracted from the design brief: divide the image into grid cells and sub-cells; use RGB only, never grayscale; no trained CNN; run on the laptop; use growth rate per cell as the main cue; re-take the reference image at casing; and give advisory output only. The brief does not define detection performance, latency, the camera's field of view or the lighting.

Two consequences shaped everything that followed. First, with no real chamber photos, every threshold had to be set and checked on something else: synthetic images produced by the project, or public photographs of other setups. Second, white cobweb on white mycelium cannot be separated by colour in one photograph, so the design leans on change over time, which public single photographs cannot test.

**Table 6. Mold-detection approaches studied.**

| Approach | Method | Meets R6? | Data used | Outcome |
|---|---|---|---|---|
| v1 | Fixed grid (48 cells of 5 × 5 sub-cells), colour change against a baseline frame | Yes | Synthetic | Many false alarms; 3 Critical review findings |
| v2 / v2.1 / v2.2 | Reference card, rolling references, absolute green rule, white-growth rule, regions in mm² | Yes | Synthetic; public photos (HF, M18K) | Passes synthetic logic checks; **no discrimination on public real photos** |
| v3 | Supervised CNN (EfficientNet-B0 selected from 8) | **No** (trained CNN) | Public photos (Zenodo, Mendeley, HF, M18K) | **NOT PASSED** (cross-domain FAIL) |
| Proof of concept | Healthy-only anomaly detection on a frozen pretrained CNN backbone | **No** (pretrained CNN features) | Same public photos | PASS on Zenodo only; FAIL on Mendeley; false alarms on M18K |

## 7.2 Designs v1 and v2

**v1.** The first design (`07-mold-detection/02-design`) split each 640 × 480 frame into 16 × 16-pixel sub-cells, grouped 5 × 5 into cells, giving 1,200 sub-cells and 48 cells (8 × 6). Each sub-cell's colour was compared with a baseline frame; cells whose changed area grew over time raised a warning. On its first synthetic test, four of five no-mold scenarios produced false alarms. After tuning it reached precision 0.98, recall 0.73 and cobweb recall 0.42 on synthetic data, and on a simulated 17-day run 3.7 false alarms per week (upper bound 6.5) with 16 of 36 mold events found. On public Hugging Face photos it fired on 67 of 291 photos, with a cell-level AUC of 0.64 against a proxy label (no true labels). An adversarial design review raised 3 Critical, 7 High, 8 Medium and 7 Low findings, chiefly that the baseline frame blinds the detector to anything present at the start (C1), that fixed cells cut through growing regions (C2), and that a relative green score fires on any lighting change (C3).

**v2.** The redesign (`design-v2.md`, Figure 7) addressed these. Colours are normalised against a reference card in the image; references are rolled forward so that slow, uniform change is absorbed; green mold is detected by an **absolute** rule (hue between 80° and 200° with saturation above a minimum, so it does not depend on a baseline); white growth is tracked as connected regions measured in mm² and mm² per day; and alarms need both a minimum area and a minimum growth rate. Five keys were tuned on synthetic data: minimum saturation `s_min` 0.10, green fraction `f_G` 0.15, white-growth factor `k_w` 4, minimum area `A_min` 600 mm² and growth onset `g_on` 400 mm²/day. The saturation threshold was later lowered to 0.08 on the requester's instruction, although the design's own selection rule pointed the other way; this is recorded as a deviation (review item M11). The configuration was then frozen (SHA-256 `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`).

![Figure 7. Processing pipeline of the RGB grid-cell detector v2.2 (drawn for this report from design-v2.md).](figures/fig07-v22-pipeline.png)

**v2.1 and v2.2.** A code review led to v2.1 (a PAUSED_WATERING status so that watering splashes do not raise alarms, white growth reported only at WATCH level, and other fixes; 285 tests) and v2.2 (fixes for a crash, for the degraded state during watering and for a soft-cobweb label on mushrooms; 304 tests). v2.2 is the delivered rule-based detector. The full code base now has 338 tests (304 for the detector packages and 34 for the photo check), with 97 % line coverage on `molddet2`, 96 % on `photocheck.py` and 69 % on `photocheck_eval.py`.

## 7.3 Data

**Table 7. Datasets used for mold detection.**

| Code | Source | Content | Labels | Licence (as recorded) | Used in |
|---|---|---|---|---|---|
| Synthetic | Generated by the project | Simulated bed images with injected green-mold, cobweb, mushroom, watering and lighting events (v3 set: 69 scenarios, 25,272 frames) | Exact, by construction | Project's own | v1, v2 |
| D-HF | Hugging Face *Trichoderma* oyster-mushroom set [24], [25] | 291 phone photos in 28 scenes (160 mold, 80 no-mold, 51 excluded) | **AI-made**; spot-check agreement 90/85/45 %; 19 of 148 changed on re-check (12.8 %) | Apache-2.0 | v1, v2, v3, PoC |
| D-M18K | M18K dataset [22] | Time-lapse of healthy *Agaricus* beds (150 photos used in v3) | **Assumed** healthy | Image licence unconfirmed; local use only | v2, v3, PoC |
| D-MEND | Mendeley mushroom disease dataset [23] | 761 photos of mushroom cultivation bags (green and black mold, and healthy; not *Agaricus*) | Dataset's own | CC BY 4.0 (to be re-checked) | v3, PoC |
| D-ZEN | Zenodo record 20260929 (Albayrak, Golcuk, Aktas) [TO FILL: reference entry] | *Agaricus* under uniform white light in one cabin; white-light subset of 3,195 photos; healthy and four diseases (bacterial blotch, cobweb, dry bubble, wet bubble) | Dataset's own | CC BY 4.0 | v3, PoC |

None of these is a top-down view of a growing bed in a small box taken by an ESP32-CAM. D-ZEN contains no green mold; D-MEND contains green and black mold on cultivation bags of another species, photographed with another camera in another country; D-HF is oyster mushroom, not *Agaricus*. Older project files describe the Mendeley download as incomplete and unused; later files (15-mold-v3) show that a complete copy was obtained and used for v3 and the proof of concept (Appendix G).

## 7.4 Declared departure from the brief

The brief forbids a trained CNN. After v2.2 failed on real public photos (Section 7.6), the student authorised a supervised study (v3) and then a healthy-only proof of concept, both of which use convolutional networks pretrained on ImageNet. **This is a departure from requirement R6.** These studies were run to learn whether any image method could separate mold from healthy scenes on public data; they are not offered as the box's detector, and neither has been integrated with the box software.

## 7.5 Synthetic verification of v2.2 (logic checks only)

Synthetic tests check that the code does what the design says; they cannot show that the design detects real mold, because the same project generated both the images and the detector. Results are given with exact 95 % intervals (Clopper–Pearson for proportions [1], exact Poisson for false-alarm rates).

**Table 9. Synthetic verification results** (`07-mold-detection/04-tests-and-results`).

| Test | Result |
|---|---|
| v2b, CAM2, no-mold scenarios | 0 false alarms in 2.43 camera-weeks (95 % CI 0–1.52 per week); 34 % of frames suppressed |
| v2b, green mold | 8 of 8 detected (CI 0.63–1.00); cobweb 0 of 4 |
| v3 synthetic set, 3 beds | 0 false alarms in 7.29 camera-weeks (CI 0–0.51 per week); across all frames 0 in 41.29 camera-weeks (CI 0–0.09) |
| v3 synthetic set, green mold | 18 of 18 (CI 0.81–1.00), median delay 4 h |
| v3 synthetic set, cobweb at WATCH level | 22 of 25 (CI 0.69–0.97); 27 of 32 overall |
| Mushrooms raising an alarm | 0 of 793 |
| Frames in PAUSED_WATERING | 39.8 % on average (maximum 53.2 %) |

The v3-set detection and false-alarm figures above were obtained with v2.1, which failed three other pre-registered criteria (an engine crash, DEGRADED status during daily watering and a mushroom label on soft cobweb); v2.2 fixed these three and was re-scored on the same set. Because the same set was used to find and to confirm the fixes, the v2.2 pass is a regression check, not an independent test. The 40 % of frames paused for watering also means that the detector would be blind for a large share of the time in the simulated schedule.

## 7.6 v2.2 on real public photos

**HF green rule.** Applied to one photo per scene, the v2 green rule fired on 10 of 11 green-mold scenes (CI 0.59–1.00) but also on 9 of 16 no-mold scenes (CI 0.30–0.80); over all photos, 127 of 143 mold and 51 of 80 no-mold photos. (Some older project files state "11/11"; the corrected count is 10 of 11.) A rule that fires on more than half of healthy scenes does not discriminate. Figure 8 shows typical overlays.

![Figure 8. v2 green-rule overlay on public Hugging Face *Trichoderma* photos: flagged pixels are shown in yellow and flagged cells in magenta. Tiles are not marked by label; yellow straps and bag texture are also flagged. Source: project analysis (`hf-fig5-rule-overlay.png`).](figures/fig08-hf-rule-overlay.png)

**Photo check.** A single-photo check (`photocheck.py`) was pre-registered, tuned on a development split and run once on a held-out split (`07-mold-detection/04-tests-and-results/photocheck`, results register `14-review-fixes/results-register.md`).

**Table 8. Real-photo results of the v2.2 photo check (held-out split).**

| ID | Measure | Result (95 % CI) |
|---|---|---|
| A1 | SUSPECT on no-mold photos | 4 / 40 = 10.0 % (2.8–23.7 %) |
| A2 | SUSPECT on green-mold photos | 2 / 57 = 3.5 % (0.4–12.1 %) |
| A3 | SUSPECT on dark-mold photos | 4 / 17 (6.8–49.9 %) |
| A4 | SUSPECT on all mold photos | 6 / 74 = 8.1 % (3.0–16.8 %) |
| A5 | Scene level: green / all mold / no-mold | 1/6 (0.4–64.1 %); 3/8 (8.5–75.5 %); 3/11 (6.0–61.0 %); Fisher p = 1.0 |
| A6 | Scene-bootstrap rate difference, mold − no-mold | pooled −18.7 to +10.1 points; green −23.0 to +3.6 points |
| A7 | Photo-score AUC (cluster bootstrap) | 0.598 (0.477–0.693); green only 0.577 (0.441–0.669) |
| A8 | M18K healthy beds | 0 / 75 SUSPECT; block level 0/5 (CI 0–52 %); flagged area exactly 0 |
| A9 | Old single-photo green rule (before the check) | M18K healthy 49/75 = 65 %; HF no-mold 24/40 = 60 %; HF green mold 52/57 = 91 % |
| A14 | Development split, frozen settings, scene recall | 1.7 % |

![Figure 9. Photo-check SUSPECT rates on held-out public photos with exact 95 % intervals (drawn for this report from Table 8). The mold rates are not higher than the no-mold rate.](figures/fig09-photocheck-rates.png)

The photo check flags mold photos **less** often than no-mold photos, its AUC interval includes 0.5, and the scene-level comparison has p = 1.0. Two scenes (G007 and G024) appear on both the mold and no-mold sides of the labels, which also shows how uncertain the AI-made labels are. The conclusion is that **v2.2 does not discriminate mold from healthy scenes on these real photographs.** M18K shows that it stays quiet on healthy *Agaricus* beds, but a detector that rarely fires on anything cannot be credited with a low false-alarm rate as a strength.

**Colour fragility.** A ±10 % shift of the red and blue channels (a typical auto-white-balance change) changed the number of flagged cells by two to four times; normalising each frame by grey-world gains reduced the change to under 2 % (`hf-colour-profile.md`). The reference card in v2 is meant to provide this normalisation in the box; it has never been photographed by the project's camera.

## 7.7 Supervised study v3 (pre-registered): NOT PASSED

**Protocol.** The v3 protocol (`15-mold-v3/00-protocol`) fixed the datasets, splits, candidates, metrics, gates and verdict lines before any test data was opened, and was reviewed by an independent AI reviewer first. Photos were grouped into clusters (specimen, scene or bag) so that near-duplicates could not sit on both sides of a split, and all metrics are computed per cluster with cluster bootstrap intervals. Commit timestamps record the order, but they are local and self-asserted (nothing was pushed).

**Selection.** Eight candidate CNNs were compared by five-fold cluster cross-validation on the training and validation pool of variant A (D-ZEN, D-HF and D-M18K; variant A never sees D-MEND). Variant B used the same selected configuration trained additionally on D-MEND training data. All eight reached pooled cluster AUC between 0.9991 and 0.9999, so the pre-registered tie rule (within 0.005, then fewer parameters) chose candidate C5, EfficientNet-B0 with 4.0 million parameters. Per-source cross-validation did separate the candidates, but the rule did not use it.

**Table 10. Supervised v3 locked-test verdict** (`15-mold-v3/04-reports/FINAL-REPORT.md`).

| Test | Gate | Result | Verdict |
|---|---|---|---|
| In-domain, D-ZEN, variant A | AUC ≥ 0.95 (lower ≥ 0.90); recall ≥ 0.90 at FA ≤ 0.10; per-class recall ≥ 0.80 | AUC 1.000 (1.000–1.000); recall 1.000 (0.994–1.000); FA 0.066 (0.033–0.115); per-class recall bacterial blotch 0.970, cobweb 0.964, dry bubble 0.907, wet bubble 0.978 | PASS on the point-estimate gates (false-alarm upper bound 0.115 > 0.10; macro-F1 not computed) — treated as a shortcut warning |
| Cross-domain, D-MEND, variant A | AUC ≥ 0.85 (lower ≥ 0.75); recall ≥ 0.75; FA ≤ 0.20 | AUC 0.625 (0.548–0.699); recall 0.852 only because nearly everything alarms; FA 0.820 (0.725–0.894) | **FAIL** |
| D-MEND seen domain, variant B (trained on Mendeley) | same | AUC 0.893 (0.843–0.937); recall 0.711 (0.624–0.788); FA 0.090 | **FAIL** (recall below 0.75) |
| S1: D-HF | — | 4 mold and 5 healthy clusters; all healthy flagged | INCONCLUSIVE |
| S2: M18K healthy time-lapse | photo FA ≤ 0.15 | 95.6 % of photos and 3 of 3 blocks flagged (variant B: 31.1 %) | **FAIL** |

The overall pre-registered verdict is **NOT PASSED**. In plain words, the model learned what "healthy in the Zenodo cabin" looks like, not what mold looks like: it flags 82 % of healthy Mendeley bags and most healthy M18K photos. A perfect in-domain AUC on photographs from one cabin under one light is more likely to reflect acquisition shortcuts than real skill.

The v2.2 rule-based detector was run as a baseline on the same test sets. It returned CANNOT_JUDGE for all 942 D-ZEN test photos (no reference card and no time series), and on D-MEND it flagged about 89 % of both classes.

**Deviations** (`15-mold-v3/00-protocol/DEVIATIONS.md`, eight items) include: the perceptual-hash duplicate check was unusable, so duplicates were controlled by specimen IDs and an embedding check, which flagged 13 of 1,302 test photos as possible leaks (removing them changes nothing); 2,351 of the 2,729 D-ZEN clusters are single photos and sequential frames can fall in both training and test; images were resized to 224 × 224 without preserving the aspect ratio; the v2.2 baseline harness failed once and was rerun from fixed code; macro-F1 was not computed; and the deviations file itself was edited after scoring (its frozen version is recorded by commit).

## 7.8 Healthy-only proof of concept

**Idea.** If labelled mold photos from the target setting will never exist, a detector can instead learn only what healthy looks like and flag anything unusual. A PatchCore-style detector was built: patch features from a frozen ImageNet-pretrained ResNet-50 (`resnet50.a1_in1k`, input 256 px) are stored in a memory bank built from N healthy photos (coreset fraction 0.1), each test photo is scored by its distance to the bank, and the alarm threshold is set on held-out healthy photos of the same dataset. Bank sizes N = 20, 50 and all available were run with five seeds each; intervals use B = 4,000 cluster-bootstrap resamples (seed 20261218). The gates were the same as v3 cross-domain: AUC ≥ 0.85 with lower bound ≥ 0.75, recall ≥ 0.75 and false-alarm rate ≤ 0.20.

**Integrity.** The protocol, code, splits and weights were hashed and committed before the single locked run, which took 568.6 s on an RTX 3060 Laptop GPU (PyTorch 2.16.0, timm 1.0.32, Python 3.14.4). A final independent audit recomputed every number from the per-photo scores and found no mismatch (`15-mold-v3/05-reviews/opus-poc-final-audit.md`). **The proof of concept is not blind**: the approach was chosen after the v3 test results had been seen, and a dry run on the validation split was seen before the protocol was frozen. Timestamps are self-asserted.

**Table 11. Healthy-only proof-of-concept verdict per domain** (`15-mold-v3/07-proof-of-concept/locked-run-1/result.json`).

| Domain | N = 20 (mean of 5 seeds) | N = 50 (mean) | N = all | Verdict |
|---|---|---|---|---|
| D-ZEN (410 healthy training photos; 652 disease and 167 healthy test clusters) | AUC 0.996; recall 0.986; FA 0.053; worst-seed AUC lower bound 0.990 | AUC 0.997; recall 0.990; FA 0.057; lower bound 0.991 | AUC 0.999 (0.998–1.000); recall 0.997 (650/652); FA 0.036 (6/167; 0.013–0.077) | **PASS**; N = 20 sufficed (smallest N tested) |
| D-MEND (164 healthy training photos; 128 mold and 89 healthy test clusters) | AUC 0.646 | AUC 0.713 | AUC 0.782 (0.717–0.843); recall 0.188 (24/128; 0.124–0.266); FA 0.045 | **FAIL** |
| D-HF (4 mold, 5 healthy clusters) | AUC 0.30–0.40; recall 0/4 | not run (37 healthy training photos) | AUC 0.35 (0.00–0.75); recall 0/4 | INCONCLUSIVE |
| D-M18K (healthy only, 45 test photos, 3 blocks) | 3/3 blocks alarmed | 2–3 of 3 blocks | 78 % of photos (35/45) and 2 of 3 blocks alarmed; 62–84 % across N and seeds | False-alarm level not met; threshold set from only 2 validation clusters |

![Figure 10. Healthy-only proof of concept: cluster AUC against bank size N for each seed on the two usable datasets, with the AUC gate of 0.85 (drawn for this report from result.json).](figures/fig10-poc-auc-vs-n.png)

**Controls.** Two cross-bank controls test whether the detector models "healthy mushroom" in general. A bank built on D-ZEN and scored on D-MEND was no better than chance (AUC 0.43, CI 0.35–0.50; recall 0 of 128). A bank built on D-MEND and scored on D-ZEN reached AUC 0.82 (CI 0.79–0.84; recall 0.66, false alarm 0.08, bacterial-blotch recall 0.22), which is explained by the cabin diseases standing out to almost any bank rather than by transfer.

![Figure 11. Comparison of approaches by cluster AUC on the Zenodo and Mendeley test sets, with 95 % intervals where reported (drawn for this report from FINAL-REPORT.md and result.json). v2.2 is absent because it could not judge any Zenodo photo.](figures/fig11-approach-comparison.png)

**Summary in the recommended wording.** As a proof of concept on public data, a healthy-only anomaly detector was built from N healthy photos of a dataset and its alarm threshold set on held-out healthy photos of the same dataset. On one controlled *Agaricus* cabin dataset (Zenodo), N = 20 healthy photos (the smallest bank tested) sufficed to separate healthy from four diseases (cluster AUC 0.996 to 0.999, recall 0.99 to 1.00, false-alarm rate 0.04 to 0.06). The same recipe failed on a second dataset of mushroom bags (AUC 0.65 to 0.78, recall 0.12 to 0.19), could not be assessed on a small green-mold set, and raised false alarms on most healthy photos of a time-lapse set. These results come from public photographs only; no real growing chamber or chamber camera was tested, near-perfect scores on the cabin dataset may reflect acquisition shortcuts, and the approach was chosen after the supervised models' test results had been seen. The work therefore shows that the recipe can work in a controlled setting, not that it works in a real chamber.

## 7.9 What the mold work shows and does not show

It shows: (a) a rule-based RGB detector meeting the brief can be built and made to pass its own synthetic logic checks; (b) that detector does not discriminate mold from healthy scenes on the real public photographs available; (c) a supervised CNN can look perfect on one controlled dataset and fail elsewhere; (d) a healthy-only detector can work with very few healthy photos in one controlled setting and fail in another.

It does **not** show that any method detects mold in the project's box, in any growing chamber, or from an ESP32-CAM; it does not establish a false-alarm rate for any real deployment; it does not test cobweb detection on real data (no public set with labelled cobweb on beds was available apart from D-ZEN, which shows cobweb on harvested caps); and it does not test growth-rate detection on real time series. The labels for D-HF are AI-made and M18K "healthy" is an assumption. The demonstration planned for 22 December 2026 (Section 5) does not change these conclusions: it is planned to use a webcam or phone with stand-in objects and the healthy-only detector, not the box's ESP32-CAM, so at most it could show the laptop software running on live images.

---

# 8 Data logging

## 8.1 Purpose and design

The hardware plan requires a log of each bench step and of the multi-hour run, but the firmware only prints text lines over USB serial. A host-side tool, `fyplog` (`10-data-logging`), turns a saved serial capture into a table and a set of pass/fail checks. It reads a file or standard input only and never opens a serial port. Its parts are:

- a line parser for every line type the firmware prints (sensor summary, control state, mode, commands, boot banner, errors, partial lines and optional timestamps), with the exact formats and the ambiguities found in the source recorded in `docs/formats.md`;
- a table builder producing one row per 5 s and CSV output;
- 21 checks for the plan steps 2–6 and 8 (for example, relay states follow thresholds with the right hysteresis, minimum switching times are respected, no pump pulse at boot, sensors report valid values), each documented in `docs/checks.md`;
- plots of temperature, RH, CO2 and soil moisture with target bands, and of relay states and mode.

## 8.2 Verification

The tool has 102 tests with 98 % line coverage, using synthetic lines and fixture logs. The formats have been verified against the firmware source only, because **no real board log exists**. The demonstration output (Figure 13) is produced from an idealised synthetic log generated by the tool itself. That log passes the `pump.boot_pulse` check, although the real firmware pulses the pump at boot after every reset (finding 02 in Table 5); a passing demonstration therefore says nothing about the board. A fixture that must fail this check has not yet been added, and the checks remain unvalidated on a real capture.

![Figure 13. Output of the data-logging tool on an idealised synthetic log — not a real run (`10-data-logging/sample/out/overview.png`).](figures/fig13-datalog-synthetic.png)

---

# 9 Wi-Fi reporting and IoT design

## 9.1 Read-only status endpoint (design and mock)

Plan step 7 asks for Wi-Fi reporting to the grower. No Wi-Fi code exists in the firmware, and the firmware is owned by the hardware team, so the work here is a recommendation (`11-wifi-design/spec.md`):

- the sensor board joins the farm network as a station and falls back to its own access point if the network is absent;
- it serves two read-only pages, `GET /` (a human-readable page) and `GET /status` (JSON), and accepts **no** remote commands;
- the JSON follows a schema, `fyp-sensor-status/1` (JSON Schema 2020-12), derived from the serial status lines so that the same data can be logged by `fyplog`;
- the specification covers memory and timing impact (estimates only), security, failure modes, a review checklist and six bench tests (T1–T6) for the hardware owner.

A standard-library Python mock (`11-wifi-design/mock`) serves the status pages on the loopback interface only, from either a replayed log or synthetic data, and converts JSON back into serial-style lines, so the round trip through `fyplog` can be tested. It has 127 tests with 99 % line coverage; a manual check served the demo log, polled it, fed the lines into `fyplog`, and confirmed that `POST /status` is refused (HTTP 405). Thirteen questions for the hardware owner remain open (`open-questions.md`), and the board-side memory and timing numbers are estimates.

## 9.2 IoT architecture (future work)

A short architecture note (`13-iot-architecture`) records that **no MQTT code exists anywhere in the project** and recommends an offline-first path for the future: keep USB serial as the ground truth, build the read-only HTTP endpoint first, and only then, as a stretch, publish the same JSON to a Mosquitto broker on the laptop on the local network, with per-device users, access-control lists, no writable command topic, and images kept off MQTT [32]–[35]. A cloud server, if ever used, would be an outbound-only mirror bridged from the laptop. This is design only and is not claimed as a result.

---

# 10 Testing and results

## 10.1 Hardware bench tests

All hardware tests were carried out by the hardware team between 7 and 16 December 2026. Each is a **single run with no reference instrument**, so none establishes accuracy; they show that each part responds.

**Table 12. Bench tests that exist.**

| Date | Part | Result |
|---|---|---|
| 7 Dec | Camera board, 2 × ESP32-CAM | Self-test 3/3 captures per camera; links PASS; CAM1 image about 11 KB, CAM2 about 8 KB; first photo had a green tint |
| 10 Dec | 2 × DS18B20 | Both found; readings 16–21 °C; pairs 16.19/15.81, 21.38/18.25, 20.06/17.88 °C |
| 10 Dec | DHT22 | Room 20.2–20.3 °C and 57.8–58.3 % RH; breath peak 28.3 °C and 100 % RH |
| 10 Dec | Soil probes | Dry 4095 (ADC counts); wet 1331 and 1734 in a cup of water (not compost) |
| 10 Dec | MH-Z14A | Warm-up 1232 → 998 ppm; room 995 → 969 ppm; breath reached the 5000 ppm full scale; peak 4295 ppm falling to 1183 ppm after about 3 min |
| 11 Dec | Relay board | All 4 channels click correctly (PASS); coil draw about 290 mA stated, not measured |
| 15 Dec | Pump through relay | Pulses correctly on a separate 5 V supply; the 2 A fuse was not fitted; current 0.1–0.4 A is a label estimate |
| 16 Dec | AUTO mode on USB | Ran; one DS18B20 read error from a loose wire; humidifier relay switched ON at 66 % RH as expected |

![Figure 5. CO2 sensor bench test, 10 December 2026: warm-up, room air and breath. Source: Ameer's sensor test files; reproduced pending consent.](figures/fig05-co2-test.png)

![Figure 6. DHT22 humidity bench test, 10 December 2026. Source: Ameer's sensor test files; reproduced pending consent.](figures/fig06-humidity-test.png)

The two DS18B20 sensors disagreed by up to about 3 °C in one pair (21.38 against 18.25 °C), which may reflect placement rather than error; no reference thermometer was used. The DHT22 was never tested in the 85–90 % RH band where control happens, and the CO2 sensor was never zero-calibrated.

**Never tested:** fans as a load; humidifier as a relay load; the cooler; a multi-hour AUTO run; the pull-down test; Wi-Fi; any test of the box holding its targets. Therefore **no requirement R1–R3 is shown to be met.**

## 10.2 Software tests

**Table 13. Software test suites (all run on the laptop only).**

| Component | Tests | Line coverage | Data |
|---|---|---|---|
| Control behaviour model (`08-control-sim`) | 85 | 99.8 % | Simulated sensor traces |
| Patched model (`09-firmware-review/model-patched`) | 200 | 99.7 % | Simulated |
| Data-logging tool (`10-data-logging`) | 102 | 98 % | Synthetic lines and fixtures |
| Wi-Fi mock (`11-wifi-design`) | 127 | 99 % | Synthetic and replayed demo log |
| Integration with fake streams (`07-mold-detection/06-integration`) | 48 | 99 % | Fake streams |
| Mold detector and photo check (`07-mold-detection/03-code`) | 338 | 97 % (`molddet2`), 96 % (`photocheck.py`), 69 % (`photocheck_eval.py`) | Synthetic; public photos |
| Proof-of-concept unit tests (`15-mold-v3/07-proof-of-concept`) | 22 | — | Unit fixtures |

High coverage on these suites means the code does what its authors intended on the data they chose; it is not evidence that the box works.

![Figure 12. Browser viewer of the detector output, driven by a fake stream of synthetic frames (`07-mold-detection/06-integration/viewer-check`). The ALARM_WHITE and low-light states shown come from the test stream, not from any real camera.](figures/fig12-viewer.png)

## 10.3 Mold-detection results

These are reported in full in Chapter 7: synthetic logic checks pass (Table 9); v2.2 does not discriminate on real public photos (Table 8); v3 is NOT PASSED (Table 10); the proof of concept passes on Zenodo only (Table 11).

## 10.4 Requirement traceability

**Table 14. Requirement traceability.**

| Req. | Evidence | Verdict |
|---|---|---|
| R1 temperature | Thermal calculation; no cooler test | Not shown |
| R2 humidity | Relay switched at 66 % RH on USB; no humidifier load test | Not shown |
| R3 CO2 | Sensor responds; fans not tested | Not shown |
| R4 watering | Pump bench test (separate supply) | Partly shown |
| R5 offline | Architecture property; not run | Not shown |
| R6 mold warning | Public-data proof of concept; v2.2 does not discriminate | Not met for the box |
| R7 logging | Tool built; synthetic only | Partly (tool ready) |
| R8 Wi-Fi | Design and mock | Not implemented |
| R9 budget | Brief's estimate only; current build not costed | Not shown |
| R10 safety | Design measures; pump test without its fuse; firmware risks found | Partly |

---

# 11 Discussion

**The hardware is a set of tested parts, not a tested system.** Each sensor responds, the relays click and the pump runs, but the loop that matters — sensors to controller to actuators to chamber climate — has never been closed under load. The most important single gap is the multi-hour AUTO run with the cooler, fans and humidifier connected, which would test R1–R3 at once and reveal the fan–humidifier interaction and any condensation on the Peltier cold side.

**The cooling choice is the biggest design risk.** The thermal study is careful and honest about being a calculation, and it shows that the kit only covers the range with insulation and, for margin, a cold-side fan; it also shows that winter conditions need a heater that the design no longer has. The original brief rejected Peltier cooling for reasons the study confirms (low efficiency, 14–16 A at 12 V). Whether option A (current build), B (brief) or a hybrid is graded is an open team decision (Appendix E).

**The firmware review found real, cheap-to-fix risks.** The highest-ranked findings — a stray character putting the board in MANUAL with no timeout, a pump pulse after every reset, unlimited watering with a dry-reading probe, and the cooler starting about 2 s after boot — would each matter in an unattended box. None needs new hardware. They are proposals only until the hardware owner compiles and bench-tests them.

**The mold work is mostly a set of negative results, and that is its value.** The rule-based detector required by the brief passed every synthetic check it was designed against and then did not discriminate on real photographs; the scene-level comparison had p = 1.0. Synthetic data made by the same project that designed the detector could not reveal this. The supervised CNN looked perfect on one cabin and failed elsewhere, which is the classic signature of a shortcut. The healthy-only detector is the most promising result — about 20 healthy photos sufficed in one controlled setting — but it failed on another dataset and false-alarmed on healthy beds, and it was chosen after the earlier test results had been seen. The pre-registration, locked single runs, cluster-level intervals and independent audits are what make these negative results believable; without them the Zenodo numbers alone would have overstated the work badly.

**What would change the conclusions.** For the box: logged bench runs of each actuator and one multi-hour AUTO run with a pull-down curve. For mold detection: real photographs from the box camera with the reference card, labelled by a person, scored once under the existing untouched-test protocol (`14-review-fixes/untouched-test-protocol.md`). The demonstration planned for 22 December 2026 (webcam or phone, stand-in objects) could at most show the laptop software running on live images; it would not test detection or the box camera.

**On the use of AI agents.** Most of the software and analysis was produced by AI agents (statement at the front). This made a large volume of careful, tested work possible in a few days, including the independent reviews that caught several of the project's own errors (the "11/11" count, the cooler start time, the misreading of [14]). It also creates the main risk for assessment: the reader must be able to tell what the student understood, decided and checked. That is why the own-contribution section is left for the student to complete, and why every claim in this report is tied to a file.

---

# 12 Limitations

This list follows the examiner-style review's list of claims not to make (`12-academic-review/review.md`, section 6).

## 12.1 Hardware and control

- No actuator except the relays and the pump has been tested; no closed-loop or multi-hour run exists; **no environmental target is shown to be met.**
- Every bench test is a single run without a reference instrument; no sensor accuracy is established. The DHT22 has not been tested at 85–90 % RH, and the CO2 sensor has not been zero-calibrated.
- The cooler design is a calculation; its current (14–16 A) is modelled, not measured; there is no heater; condensation on the cold side and the lack of a float switch are open risks.
- The 12 V supply rating and final fuses are open; the pump test ran without its fuse.
- The camera board is off; the camera protocol, the number of cameras and the lid mounting are open; no camera image of the bed exists.
- The firmware-fix proposals and the Wi-Fi design have never been compiled or run.
- Several hardware details conflict between files (Appendix G) and the design baseline (brief vs current build) has no recorded decision.
- Only the 4 December brief gives a cost estimate (about USD 266–316, for its own design); the current build has not been costed, so the USD 400 cap is unverified.

## 12.2 Mold detection

- No real chamber, chamber camera or ESP32-CAM image was used in any mold result; nothing is validated for the box or for any chamber.
- v2.2 does not discriminate on real public photos; its synthetic passes are logic checks on project-made data, and v2.2's own fixes were confirmed on the set used to find them.
- v3 is NOT PASSED; its in-domain AUC of 1.000 is treated as a shortcut warning.
- The proof of concept is not blind, passes on one dataset only, fails on another, and false-alarms on most healthy time-lapse photos; its M18K threshold rests on two validation clusters.
- v3 and the proof of concept use pretrained CNNs, departing from the brief's requirement R6.
- D-HF labels are AI-made with weak spot-check agreement for one class (45 %); M18K "healthy" is assumed; no human labelled any image.
- Growth-rate detection and cobweb on beds were never tested on real time series.
- Commit timestamps are local and self-asserted; nothing was pushed to an external record.
- One deviations file was edited after scoring (recorded); the D-ZEN clustering leaves most clusters as single photos.

## 12.3 Report and process

- The literature search was limited; 19 of the 35 references were checked by bibliographic record only (Appendix F).
- No grower guide for stage-dependent set points was found and verified.
- The roles of the team members, the supervisor's name and the university's AI policy are not recorded in the project files.

---

# 13 Conclusion and future work

## 13.1 Conclusion

The project set out to automate a small, low-cost, offline *Agaricus bisporus* growing box and to warn of mold from RGB images. On the hardware side, the hardware team built and bench-tested the sensor board, the relay stage and the pump, and designed a Peltier cooler by calculation; the system has not been run as a whole, and no environmental target is shown to be met. On the software side, a behaviour model of the firmware found twelve risks with uncompiled fixes; a log-checking tool and a read-only Wi-Fi status design are ready for real data; and a series of carefully controlled mold-detection studies produced mostly negative results: the brief's rule-based detector passes synthetic checks but does not discriminate on real public photographs; a supervised CNN failed its pre-registered cross-domain test; and a healthy-only anomaly detector worked with about 20 healthy photos in one controlled dataset but failed in another and false-alarmed on healthy beds. These are proof-of-concept results on public data only. The honest summary is that the box is partly built and untested as a system, and the mold warning is not validated for any chamber.

## 13.2 Future work

In priority order:

1. **Close the control loop.** Test the fans, humidifier and cooler as loads; run one multi-hour AUTO run with the box closed; record a pull-down curve; capture the serial log and check it with `fyplog`; report the fraction of time in each target band.
2. **Decide the design baseline** (current build, brief, or hybrid; Appendix E), including whether a heater is needed and the final cooling configuration; produce a costed parts list against the USD 400 cap.
3. **Apply the firmware proposals** one at a time on a copy, compile, and bench-check each, starting with 01, 02, 08 and 04.
4. **Calibrate the sensors** against reference instruments: DHT22 at 85–90 % RH, CO2 zero point, soil probes in compost.
5. **Collect real images** from the box camera with the reference card, label them by a person (ideally with a grower), and score the frozen detectors once under the untouched-test protocol, including the healthy-only detector built from about 20 healthy box photos.
6. **Implement the read-only Wi-Fi endpoint** after the bench tests T1–T6 in the specification; MQTT only as a later, local-network extension.
7. **Run a full growing cycle** (about 17 days) with logging and photographs.

---

# References

[1] C. J. Clopper and E. S. Pearson, "The use of confidence or fiducial limits illustrated in the case of the binomial," *Biometrika*, vol. 26, no. 4, pp. 404-413, 1934, doi: 10.1093/biomet/26.4.404.

[2] L. D. Brown, T. T. Cai, and A. DasGupta, "Interval estimation for a binomial proportion," *Statistical Science*, vol. 16, no. 2, pp. 101-133, 2001, doi: 10.1214/ss/1009213286.

[3] G. Buchsbaum, "A spatial processor model for object colour perception," *Journal of the Franklin Institute*, vol. 310, no. 1, pp. 1-26, Jul. 1980, doi: 10.1016/0016-0032(80)90058-7.

[4] G. D. Finlayson and E. Trezzi, "Shades of gray and colour constancy," in *Proc. 12th Color and Imaging Conf.*, 2004, pp. 37-41, doi: 10.2352/cic.2004.12.1.art00008.

[5] A. Gijsenij, T. Gevers, and J. van de Weijer, "Computational color constancy: Survey and experiments," *IEEE Trans. Image Process.*, vol. 20, no. 9, pp. 2475-2489, Sep. 2011, doi: 10.1109/TIP.2011.2118224.

[6] G. J. Samuels, S. L. Dodd, W. Gams, L. A. Castlebury, and O. Petrini, "Trichoderma species associated with the green mold epidemic of commercially grown Agaricus bisporus," *Mycologia*, vol. 94, no. 1, pp. 146-170, 2002, doi: 10.1080/15572536.2003.11833257.

[7] L. Hatvani, L. Kredics, H. Allaga, L. Manczinger, C. Vagvolgyi, K. Kuti, and A. Geosel, "First report of Trichoderma aggressivum f. aggressivum green mold on Agaricus bisporus in Europe," *Plant Disease*, vol. 101, no. 6, p. 1052, 2017, doi: 10.1094/PDIS-12-16-1783-PDN.

[8] Agriculture and Horticulture Development Board (AHDB), "Symptoms and biology of Trichoderma aggressivum in mushrooms," Knowledge Library web page. [Online]. Available: https://horticulture.ahdb.org.uk/knowledge-library/symptoms-and-biology-of-trichoderma-aggressivum-in-mushrooms (accessed Dec. 18, 2026).

[9] L. Sasic Zoric, L. Janjusevic, M. Djisalov, T. Knezic, J. Vunduk, I. Milenkovic, and I. Gadjanski, "Molecular approaches for detection of Trichoderma green mold disease in edible mushroom production," *Biology*, vol. 12, no. 2, Art. no. 299, 2023, doi: 10.3390/biology12020299.

[10] J. Carrasco, M. J. Navarro, M. Santos, F. Diánez, and F. J. Gea, "Incidence, identification and pathogenicity of Cladobotryum mycophilum, causal agent of cobweb disease on Agaricus bisporus mushroom crops in Spain," *Ann. Appl. Biol.*, vol. 168, no. 2, pp. 214-224, 2016, doi: 10.1111/aab.12257.

[11] J. Carrasco, M. J. Navarro, and F. J. Gea, "Cobweb, a serious pathology in mushroom crops: A review," *Span. J. Agric. Res.*, vol. 15, no. 2, Art. no. e10R01, 2017, doi: 10.5424/sjar/2017152-10143.

[12] F. J. Gea, M. J. Navarro, M. Santos, F. Diánez, and J. Carrasco, "Control of fungal diseases in mushroom crops while dealing with fungicide resistance: A review," *Microorganisms*, vol. 9, no. 3, Art. no. 585, 2021, doi: 10.3390/microorganisms9030585.

[13] V. Parrag, J. Felföldi, L. Baranyai, A. Geösel, and F. Firtha, "Early detection of cobweb disease infection on Agaricus bisporus sporocarps using hyperspectral imaging," *Acta Alimentaria*, vol. 43, Suppl. 1, pp. 107-113, 2014, doi: 10.1556/AAlim.43.2014.Suppl.16.

[14] J. J. P. Baars, K. Scholtmeijer, A. S. M. Sonnenberg, and A. van Peer, "Critical factors involved in primordia building in Agaricus bisporus: A review," *Molecules*, vol. 25, no. 13, Art. no. 2984, 2020, doi: 10.3390/molecules25132984.

[15] N. C. Sabeh, E. F. Wheeler, P. H. Heinemann, and D. M. Beyer, "Environmental conditions within small-scale Agaricus bisporus mushroom production rooms," *Appl. Eng. Agric.*, vol. 22, no. 6, pp. 907-917, 2006, doi: 10.13031/2013.22252.

[16] U. Albayrak, A. Golcuk, S. Aktas, U. Coruh, S. Tasdemir, and O. Baykan, "Classification and analysis of Agaricus bisporus diseases with pre-trained deep learning models," *Agronomy*, vol. 15, no. 1, Art. no. 226, 2025, doi: 10.3390/agronomy15010226.

[17] U. Albayrak, A. Golcuk, and S. Aktas, "Comprehensive dataset for image-based disease classification in Agaricus bisporus" (in Turkish), *Mantar Dergisi (J. Fungus)*, vol. 15, no. 1, pp. 29-42, 2024, doi: 10.30708/mantar.1452976.

[18] R. K. Yacharam and V. Chandra Sekhar, "Semantic segmentation of diseases in mushrooms using Enhanced Random Forest," *Mach. Graph. Vis.*, vol. 32, no. 2, pp. 129-146, 2023, doi: 10.22630/MGV.2023.32.2.7.

[19] C. Jareanpon, S. Khummanee, P. Sriputta, and P. Scully, "Developing an intelligent farm system to automate real-time detection of fungal diseases in mushrooms," *Curr. Appl. Sci. Technol.*, vol. 24, no. 1, Art. no. e0255708, 2024 (online 2023), doi: 10.55003/cast.2023.255708.

[20] H. Ujir, I. Hipiny, M. H. Bolhassan, K. N. F. K. Azir, and S. A. Ali, "Automating mushroom culture classification: A machine learning approach," *Int. J. Adv. Comput. Sci. Appl. (IJACSA)*, vol. 15, no. 4, 2024, doi: 10.14569/IJACSA.2024.0150454.

[21] L. Shi, Z. Wei, H. You, J. Wang, Z. Bai, H. Yu, R. Ji, and C. Bi, "OMC-YOLO: A lightweight grading detection method for oyster mushrooms," *Horticulturae*, vol. 10, no. 7, Art. no. 742, 2024, doi: 10.3390/horticulturae10070742.

[22] A. Zakeri, M. Fawakherji, J. Kang, B. Koirala, V. Balan, W. Zhu, D. Benhaddou, and F. A. Merchant, "M18K: A multi-purpose real-world dataset for mushroom detection, 3D pose estimation, and growth monitoring," *Computers*, vol. 14, no. 5, Art. no. 199, 2025, doi: 10.3390/computers14050199.

[23] A. Mazumdar, J. A. B. Shawon, S. Debnath, and M. Abdullah, "Mushroom disease dataset (healthy, single infected & mixed infected)," Version 2, Mendeley Data, Jun. 30, 2025, doi: 10.17632/jrbx34k77g.2.

[24] S. Sangeetha et al., "Trcihoderma-Disease-Oyster-Mushroom-Dataset" [spelling as on the page], Hugging Face dataset card. [Online]. Available: https://huggingface.co/datasets/sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset (accessed Dec. 18, 2026).

[25] S. Sangeetha, G. Nithish Kumar, T. Nisanth, S. Sibi, J. Sri Hari, and V. Siva Chandru, "Automated real-time infection detection in oyster mushroom using smart farming system," in *Proc. 2024 Int. Conf. Signal Process., Comput., Electron., Power Telecommun. (IConSCEPT)*, Karaikal, India, 2024, pp. 1-6, doi: 10.1109/IConSCEPT61884.2024.10627894.

[26] T. H. Nasution, M. Yasir, Fahmi, and Soeharwinto, "Designing an IoT system for monitoring and controlling temperature and humidity in mushroom cultivation fields," in *Proc. 2019 Int. Conf. Electr. Eng. Comput. Sci. (ICECOS)*, 2019, pp. 326-331, doi: 10.1109/ICECOS47637.2019.8984446.

[27] Espressif Systems, "ESP32 Series Datasheet," Version 5.3. [Online]. Available: https://documentation.espressif.com/esp32_datasheet_en.pdf (accessed Dec. 18, 2026).

[28] OmniVision Technologies, "OV2640 Color CMOS UXGA (2.0 MegaPixel) CameraChip with OmniPixel2 Technology," Advanced Information Preliminary Datasheet, Version 1.6, Feb. 28, 2006. [Online]. Available: https://www.uctronics.com/download/cam_module/OV2640DS.pdf (accessed Dec. 18, 2026).

[29] Aosong (Guangzhou) Electronics Co., Ltd., "Digital relative humidity and temperature sensor AM2302/DHT22," datasheet. [Online]. Available: https://cdn-shop.adafruit.com/datasheets/Digital+humidity+and+temperature+sensor+AM2302.pdf (accessed Dec. 18, 2026).

[30] Dallas Semiconductor, "DS18B20 Programmable resolution 1-Wire digital thermometer," datasheet (preliminary copy). [Online]. Available: https://cdn.sparkfun.com/datasheets/Sensors/Temp/DS18B20.pdf (accessed Dec. 18, 2026).

[31] Zhengzhou Winsen Electronics Technology Co., Ltd., "Intelligent infrared carbon dioxide module (Model: MH-Z14A), User's Manual V1.4," Mar. 31, 2021. [Online]. Available: https://static.chipdip.ru/lib/162/DOC045162736.pdf (accessed Dec. 18, 2026).

[32] A. Banks and R. Gupta, Eds., "MQTT Version 3.1.1," OASIS Standard, Oct. 29, 2014. [Online]. Available: http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html

[33] A. Banks, E. Briggs, K. Borgendale, and R. Gupta, Eds., "MQTT Version 5.0," OASIS Standard, Mar. 7, 2019. [Online]. Available: https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html

[34] Espressif Systems, "ESP-MQTT," ESP-IDF Programming Guide v6.1.1. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/mqtt.html (accessed Dec. 18, 2026).

[35] Espressif Systems, "ESP-TLS," ESP-IDF Programming Guide v6.1.1. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/esp_tls.html (accessed Dec. 18, 2026).

**Additional sources used but not yet in the numbered list:** the Zenodo dataset of *Agaricus* disease images (record 20260929; Albayrak, Golcuk and Aktas; CC BY 4.0), used as D-ZEN in Chapter 7. [TO FILL: add a full IEEE entry for this dataset after checking the record page, and renumber if required.] The thermal study and the hardware files of the project partner are internal project documents, cited by file path.

---

# Appendix A Evidence map

All paths are relative to the project root `Final-FYP/`. The received hardware files are under `00-inbox-raw/extracted/Fyp-balamand/` (abbreviated `RX/`).

| # | Claim in this report | Evidence file |
|---|---|---|
| 1 | Box size, cycle length, budget, offline requirement, brief's stage targets | `RX/Ameer_Design_Brief_2026-12-04.md`; `05-research-findings/02-documents-analysis.md` |
| 2 | Current targets 18–25 °C, 85–90 % RH, CO2 < 1000 ppm | `RX/status.md`, `RX/plan.md` |
| 3 | Pins, parts, relay mapping | `RX/hardware.md`; `RX/sensorcode/automatic_control_code/automatic_control_code.ino` |
| 4 | Control thresholds and timings | `RX/software.md`; `08-control-sim/docs/findings.md` |
| 5 | Wiring schematic (Figure 2) | `RX/sensorcode/docs/automatic control schematic wiring diagram.png` |
| 6 | Thermal study (Table 4, Figure 3) | `RX/thermal_study/cooling system thermal study report.docx`; `cooling system capacity graph.png` |
| 7 | Sensor bench tests 10 Dec (Table 12, Figures 5–6) | `RX/sensorcode/docs/` test reports and graphs |
| 8 | Camera self-test 7 Dec | `RX/camerascode/README.md` |
| 9 | Relay test 11 Dec, pump test 15 Dec, AUTO 16 Dec | `RX/status.md`; relay and pump test reports in `RX/sensorcode/docs/` |
| 10 | Firmware findings and proposals (Table 5) | `09-firmware-review/README.md`, `proposals/` |
| 11 | Model tests 85 / 200 | `08-control-sim/INDEX.md`; `09-firmware-review/INDEX.md` |
| 12 | Data-logging tool, 102 tests, synthetic demo | `10-data-logging/INDEX.md` |
| 13 | Wi-Fi design, 127 tests, 13 open questions | `11-wifi-design/INDEX.md`, `spec.md`, `open-questions.md` |
| 14 | No MQTT anywhere | `13-iot-architecture/mqtt-status.md` |
| 15 | Mold requirements R6 | `07-mold-detection/00-requirements/requirements.md` |
| 16 | v1 results and design review | `07-mold-detection/02-design/design-review.md`; `07-mold-detection/05-reports/mold-detection-report.md` |
| 17 | v2 design, tuned keys, frozen SHA | `07-mold-detection/02-design/design-v2.md`; `mold-detection-report.md` §6 |
| 18 | Synthetic results (Table 9) | `07-mold-detection/04-tests-and-results/`; `14-review-fixes/results-register.md` |
| 19 | Photo-check real-photo results (Table 8) | `14-review-fixes/results-register.md` (A1–A14); `07-mold-detection/05-reports/photo-check-report.md` |
| 20 | Colour fragility | `07-mold-detection/04-tests-and-results/hf-colour-profile.md` |
| 21 | v3 verdict (Table 10), deviations | `15-mold-v3/04-reports/FINAL-REPORT.md`; `15-mold-v3/00-protocol/DEVIATIONS.md` |
| 22 | PoC results (Table 11, Figure 10) | `15-mold-v3/07-proof-of-concept/locked-run-1/result.json`; `15-mold-v3/04-reports/POC-REPORT.md` |
| 23 | PoC audit | `15-mold-v3/05-reviews/opus-poc-final-audit.md` |
| 24 | Decision: no real chamber | `15-mold-v3/04-reports/POC-REPORT.md`; `HANDOFF-AMEER.md` |
| 25 | Examiner-style reviews | `12-academic-review/review.md`, `review-2.md`; `14-review-fixes/` |
| 26 | AI helper registers | `INDEX.md`; `07-mold-detection/INDEX.md`; `15-mold-v3/INDEX.md`; `06-deliverables/ai-use-and-contribution-DRAFT.md` |
| 27 | Licences | `14-review-fixes/licences.md` |

---

# Appendix B Response to the examiner-style reviews

Two examiner-style reviews were written by an AI reviewer (`12-academic-review/review.md`: "major revisions", estimated 45–55 %; `review-2.md`: 50–58 %, with an integrity hold until the AI statement is completed and signed). The table records how this report responds. Items that only the student, the team or the hardware can close are marked as such and are also in `TODO-MARVEN.md`.

| Issue | Summary | How this report addresses it | Still open |
|---|---|---|---|
| C1 | AI use and personal contribution | Plain statement at the front; register in Appendix C | Student's own contribution, signature, AI policy [TO FILL] |
| C2 | No physical evidence of the system working | Every bench result labelled single-run; R1–R3 stated "not shown" (Table 14) | Bench logs, multi-hour run, pull-down (hardware) |
| C3 | Mold detector over-framed | Real-photo results first; "does not discriminate"; v3 NOT PASSED; PoC wording from POC-REPORT §5; forbidden claims avoided | — |
| C4 | Report, literature and references incomplete | Full report; literature review corrected (N3); only checked references cited | Student must read the cited sources; 19 record-only (Appendix F) |
| H1 | HF leakage into held-out set | Declared (Section 7.6, 12.2) | Untouched test not run |
| H2 | Pre-registration | Described with its limits; timestamps self-asserted | External timestamp (push) not done |
| H3 | No human labels | Declared in Sections 7.3, 7.9, 12.2 | Human labelling with kappa |
| H4 | Synthetic numbers dominate | Synthetic results kept out of the abstract; called logic checks | — |
| H5 | Unit of analysis | Scene/cluster-level intervals used throughout; M18K reported at block level 0/5 (0–52 %) | — |
| H6 | Scope and ownership | Ownership stated in 1.4; options in Appendix E | Team decision, roles, supervisor |
| M1 | Inconsistent numbers | All numbers taken from the results register and locked outputs; "11/11" corrected to 10/11; 338 tests | Stale lines in older files (not edited here) |
| M2 | "Upper bound for recall" wording | Not used | — |
| M3 | Aspect-ratio distortion and domain confound | Declared (Section 7.7) | — |
| M4 | Dark-mold policy without dark dev data | Covered by "declared" status of photo check | — |
| M5 | Reproducibility | Appendix D | Data fetch script |
| M6 | Hardware assumptions about camera images | Section 12.1 | Real JPEG, grid and noise captures |
| M7 | Firmware model and patches uncompiled | Stated in Chapter 6 | Compile and bench-check (Ameer) |
| M8 | Licences and teammate consent | Table 7 licences; figure captions "pending consent" | Ameer's written consent; M18K licence |
| M9 | Idealised logging demo | Stated in Section 8.2 and Figure 13 caption | Failing fixture |
| M10 | Wi-Fi estimates | Stated as estimates (Section 9.1) | Measure after implementation |
| M11 | Tuning deviation (s_min) | Stated in Section 7.2 | — |
| L1–L7 | Register, figures, minor code items | Academic register and 13 figures provided | L2, L3, L7 deferred in frozen code |
| N1 | Untouched set U1 cannot be scored as specified | Not used; listed as future work | Protocol fix |
| N2 | Pre-registration not externally timestamped | Declared in Sections 7.7, 7.8, 12.2 | Push or external timestamp |
| N3 | Misreading of [14] | Section 2.1 rewritten to state the 25 °C room as a treatment, not the control | — |
| N4 | Inflated descriptions | Word counts and reference status stated plainly (Appendix F) | — |
| N5 | Skeleton not synced (M18K 0/75 headline) | Block-level figure used | — |
| N6 | Year of [10] | 2016 used | — |
| N7 | Stale statements | Corrected values used here | Older files unchanged |
| N8 | Photo-check status wording | Described as tuned and tested on real photos | — |
| N9 | Scenes shared across classes (G007, G024) | Stated in Section 7.6 | — |
| N10 | Scope creep (IoT) | IoT reduced to a short future-work section (9.2) | — |
| N11 | Process records contradict git history | Not repeated here; [TO FILL: correct the CHANGELOG if it will be submitted] | — |

---

# Appendix C Register of AI helper work

Summarised from the project's helper registers (`INDEX.md`, `07-mold-detection/INDEX.md`, `15-mold-v3/INDEX.md`, `06-deliverables/ai-use-and-contribution-DRAFT.md`). Model names are as recorded in those registers.

| Work package | Produced by | Student's role |
|---|---|---|
| Inventory and analysis of received files (`05-research-findings`) | Claude Code lead session and helpers | [TO FILL] |
| Software scope decision (`04-remaining-work`) | Lead session | [TO FILL] |
| Mold requirements, designs v1/v2, reviews, code v2–v2.2, synthetic generator and data | Helpers (Haiku, Sonnet, Opus) | [TO FILL] |
| HF image labels, re-checks, spot checks | AI helpers only (no human label) | None recorded |
| Photo check protocol, tuning, held-out run | Helpers | [TO FILL] |
| Control model (`08`), firmware review (`09`) | Helpers; fidelity check by Opus | [TO FILL] |
| Data logging (`10`), Wi-Fi design (`11`), integration (`06`), IoT note (`13`) | Helpers; reviews by Opus | [TO FILL] |
| Examiner-style reviews (`12`), review fixes (`14`) | Opus reviewer; helpers | [TO FILL] |
| v3 supervised study and PoC (`15-mold-v3`): protocol, training, locked scoring, audits | Helpers (Opus, Sonnet, Haiku) | Decision of 18 Dec 2026: no real chamber; [TO FILL: other decisions] |
| References check and report skeleton (`06-deliverables`) | Helpers | [TO FILL] |
| This thesis draft (`16-thesis`) | AI agent, 19 Dec 2026 | [TO FILL: what was reviewed and changed by the student] |
| Hardware-side documents (schematics, wiring-test sketches, reviews, thermal study, status files) | Partly drafted by Claude sessions for Ameer, per footers and file names | [TO FILL: Ameer to confirm] |

The autonomous run of 17–18 December 2026 was given a budget of 10 Opus, 30 Sonnet and 200 Haiku helpers (`INDEX.md`).

---

# Appendix D Reproduction commands

Run from the project root on the laptop; none touches a board. Python virtual environments are inside each folder.

```
# Control model and patched model
cd 08-control-sim && .venv/bin/python -I -m pytest -q
cd 09-firmware-review/model-patched && ../.venv/bin/python -I -m pytest -q

# Data logging (synthetic demo)
cd 10-data-logging && PYTHONPATH=src .venv/bin/python -m fyplog --replay sample/session_demo.log --out out/

# Wi-Fi mock (loopback only)
cd 11-wifi-design && PYTHONPATH=mock .venv/bin/python -m wifimock serve --synthetic

# Mold detection tests and reproduction script with hash checks
cd 07-mold-detection/03-code && .venv/bin/python -I -m pytest -q
bash 14-review-fixes/reproduce/reproduce.sh

# Proof of concept unit tests (the locked run refuses to run twice)
cd 15-mold-v3/07-proof-of-concept && <venv>/bin/python -I -B -m pytest -q -p no:cacheprovider
```

[TO FILL: confirm each command on the submission machine; the exact venv path for the proof of concept is given in `15-mold-v3/INDEX.md`.] Public datasets must be downloaded separately from their sources [22]–[25] and the Zenodo record; M18K images may not be redistributed until their licence is confirmed.

---

# Appendix E Design decision record (open)

From `06-deliverables/design-decision-record-DRAFT.md`. No decision is recorded in any project file.

| | Option A — current build | Option B — 4 December brief | Option C — hybrid |
|---|---|---|---|
| Boards | Two ESP32 (sensor, camera) | One ESP32 plus one Wi-Fi ESP32-CAM | [TO FILL] |
| Temperature control | Peltier cooler, no heater | PTC heater; Peltier rejected | e.g. Peltier plus small heater |
| Temperature targets | Single 18–25 °C range | 24–25 °C case run; 16–18 °C pinning; 16–22 °C fruiting | [TO FILL] |
| Cameras | Two (hardware.md) or one (plan.md) | One wide-angle | [TO FILL] |

[TO FILL: team decision, date, who decided, and the role table (who did hardware, firmware, software, report). Fourteen questions for Ameer are listed in the draft record.]

---

# Appendix F Reference verification status

From `06-deliverables/references.md`. "Content seen" means the paper's text or the page was read by an AI helper; "record only" means only the bibliographic record (DOI, publisher page) was checked.

- **Content or page seen (15):** [8], [14], [16], [19], [20], [23], [24], [27], [28], [29], [31], [32], [33], [34], [35].
- **Record only (19):** [1]–[7], [9]–[13], [15], [17], [18], [21], [22], [25], [26].
- **Partly verified (1):** [30].

The student must read each source cited before submission (examiner issue C4). [TO FILL: tick each after reading.]

---

# Appendix G Conflicts between source documents

1. **Design baseline:** the 4 December brief (one ESP32, PTC heater, Peltier rejected, stage temperatures) against the current build (two boards, Peltier, single range); no decision recorded.
2. **Mendeley dataset status:** older files (`references.md` [23] note, `14-review-fixes/results-register.md` section D, `07-mold-detection/05-reports/mold-detection-report.md` 5.1, `07-mold-detection/INDEX.md`) say the download was incomplete and not used; later files (`15-mold-v3`, `HANDOFF-AMEER.md`) show a complete copy used in v3 and the PoC. This report follows the later files.
3. **Soil probe type:** resistive with LM393 module vs capacitive.
4. **Pump flyback diode:** 1N5819 (schematic) vs 1N4007.
5. **Pump pulse length:** 2 s (schematic) vs 5 s (code after 15 December).
6. **Buck converter output:** 5.1 V (schematic) vs 5.00 V (set 16 December).
7. **Number of cameras:** one (plan.md) vs two (hardware.md).
8. **Camera protocol:** SNAP/PING vs CAPTURE/CAPTURE_OK vs PING/PONG.
9. **Insulation:** thermal study conclusion "5 cm required" for the kit as delivered vs "2 cm with a cold-side fan" gives about twice the margin; the plan adopts 5 cm plus fan.
10. **Pump power path:** the pump test report uses a separate bench supply; status.md describes the pump on the buck converter; the buck-fed configuration has no test report.
11. **Cooler start delay after boot:** "about 1 s" in older documents vs about 2 s (millis) in the corrected model.
12. **Firmware authorship:** the files call the firmware Ameer's, while header comments and file names suggest AI drafting on his side.
13. **Mold requirement R6 (no CNN)** vs v3 and the PoC, which use pretrained CNNs (declared in Section 7.4).
14. **Old counts:** `INDEX.md` cites 304 tests and "11/11"; corrected values are 338 tests and 10 of 11.
15. **Reference [10] year:** an earlier draft used 2015; `references.md` and this report use 2016.
16. **`15-mold-v3/INDEX.md`** gives the PoC Zenodo false-alarm rate as "~0.04–0.05", but the N = 50 mean is 0.057 (cosmetic; the range 0.04–0.06 is used here).
