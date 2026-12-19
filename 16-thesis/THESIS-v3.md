---
title: "Design, Control and Mold-Warning Software for an Automated *Agaricus bisporus* Growing Box"
subtitle: "Final Year Project Report"
author: "Marven [TO FILL: full name and student ID]"
date: "19 December 2026"
---

# Title page

**Design, Control and Mold-Warning Software for an Automated *Agaricus bisporus* Growing Box**

Final Year Project report

Student: Marven [TO FILL: full legal name] — Student ID: [TO FILL]

Project partner (hardware and firmware): Ameer [TO FILL: full name]

Supervisor: [TO FILL: name and title]

University of Balamand — [TO FILL: faculty, department and degree title]

19 December 2026

---

# Declaration of originality and statement of AI use

## Declaration

[TO FILL: insert the university's required declaration wording; delete any sentence below that is not true before signing.]

I declare that this report describes work carried out for my Final Year Project. Where the work of others — my project partner, published authors, dataset creators, or software tools including generative AI — has been used, it is acknowledged in the text, in the statement below and in the reference list. I accept responsibility for every statement and number in this report.

Signed: ______________________ Date: ______________ Supervisor: ______________________

University or department AI policy consulted: [TO FILL: policy name and date, and whether it was confirmed with the supervisor]

## Statement of generative-AI use

AI agents did most of the software, analysis and drafting reported here.

1. **Tool.** Claude Code (Anthropic), using Claude models, run on the student's laptop as a coordinating session that started and directed many sub-agents. [TO FILL: any other AI tool used — chat assistants, translators, grammar checkers, code completion — or state that none was used.] On the partner's side, the footer of the sensor-board schematic and several file names show that an AI assistant was also used to draft some wiring sketches and review documents.
2. **What the AI agents produced.** According to the project records, AI agents wrote essentially all of the software described in Chapters 6–8 and most of the analysis: the requirements extraction and the analysis of the received documents; the mold-detection designs v1 and v2, their reviews, the detector code and the synthetic image generator; all labels of the Hugging Face photo set (no person reviewed any image); all evaluation runs, statistics and pre-registration documents, the supervised v3 study and the healthy-only proof of concept; the firmware behaviour model and the twelve fix proposals; the data-logging tool, the Wi-Fi design and its mock server; independent reviews of this work; the reference checks; the engineering calculations of Chapter 4; and the drafts of this report.
3. **How the agents were directed.** The agents worked largely autonomously for about 24 hours (17–18 December 2026) under fixed limits: no compiling, uploading or touching any board; received files read only; nothing sent outside the laptop. The decision that mold detection would be evaluated as a proof of concept on public photographs only, with no real chamber, was taken by the student on 18 December 2026.
4. **What AI was not used for.** No data, measurement, bench result or reference was intentionally fabricated. Every result is labelled as measured on hardware (by the partner), calculated, computed on synthetic data, or computed on public photographs (with AI-made or dataset labels). References were checked against their bibliographic records and, where available, their text (Appendix F).
5. **The student's own contribution.** [TO FILL: state truthfully, in your own words, what you personally decided, checked, changed or rejected, and any hardware work you did with the partner. Do not claim decisions or code that the agents produced.]
6. **Contribution of the partner.** The hardware build, bench tests (7–16 December 2026), schematics, thermal study and firmware come from the partner's files. [TO FILL: confirm with the partner who did what, and which parts on that side were AI-assisted; record the partner's consent to the use of these files and figures.]

A summary by work package is given in Appendix D.

---

# Abstract

Button mushrooms (*Agaricus bisporus*) need controlled temperature, humidity and CO2, and crops are lost to green mold and cobweb, which are hard to see early. This project addressed the design of a low-cost (USD 400 cap), offline, 80 L growing box targeting 18–25 °C, 85–90 % relative humidity and CO2 below 1000 ppm, with mold warning computed on a laptop from camera images. The project partner built and bench-tested an ESP32 sensor board (two DS18B20, DHT22, two soil probes, MH-Z14A), a four-channel relay stage and a pump, and sized a 12 V Peltier cooler by calculation. The fans, humidifier and cooler have not been tested as loads, and no multi-hour closed-loop run has been made, so no environmental target has yet been shown to be met. Engineering analysis of the recorded design shows that the cooler's cold side runs below the dew point at every humidity target, that the cooler draws about 15.6 A and dominates the energy budget, and that the backup battery could carry the controller but not the cooler. The software work, carried out largely by AI agents under the student's direction and never run on the hardware, comprises a behaviour model of the control firmware that exposed twelve risks (with uncompiled fixes), a serial-log checking tool, a read-only Wi-Fi status design, and four generations of mold detection evaluated on public photographs under pre-registered, cluster-level protocols. The rule-based RGB grid-cell detector required by the brief passed its synthetic logic checks but did not discriminate mold from healthy scenes on real public photos (cluster AUC 0.60, 95 % interval 0.48–0.69). A supervised CNN, a declared departure from the brief, scored near-perfectly on one controlled dataset but failed cross-domain. A healthy-only anomaly detector met its gates on that dataset with 20 healthy photos, but failed on a second dataset and raised false alarms on most healthy time-lapse photos. The results show where image-based mold warning fails and what evidence a real chamber would need. They are not a validated detector.

**Keywords:** *Agaricus bisporus*; ESP32; environmental control; Peltier cooling; mold detection; anomaly detection; domain shift; negative results.

---

# Table of contents

# List of figures

# List of tables

# Abbreviations

ABC — automatic baseline calibration; ACH — air changes per hour; AUC — area under the ROC curve; AWB — auto white balance; CI — confidence interval; CNN — convolutional neural network; COP — coefficient of performance; FA — false-alarm rate; FMEA — failure-mode and effects analysis; GPIO — general-purpose input/output; HF — Hugging Face; JSON — JavaScript Object Notation; MQTT — Message Queuing Telemetry Transport; NDIR — non-dispersive infrared; PP — polypropylene; RH — relative humidity; ROC — receiver operating characteristic; RPN — risk priority number; TEC — thermoelectric cooler; UART — universal asynchronous receiver-transmitter; XPS — extruded polystyrene.

---

# 1 Introduction

## 1.1 Background and motivation

The button mushroom *Agaricus bisporus* is grown commercially in climate-controlled rooms in which temperature, relative humidity (RH) and carbon dioxide (CO2) are managed together. The transition from vegetative growth to fruiting requires lowering both temperature and CO2 [14]. The crop is also threatened by fungal competitors. Green mold, caused by *Trichoderma aggressivum*, has caused commercial epidemics [6], [7]. Cobweb, caused by *Cladobotryum* species, appears as whitish mycelium over the casing that can become a dense white mass [12] and causes production losses [10], [11]. Both are hard to see early: young green-mold mycelium is whitish and the green colour appears only at sporulation [8], and cobweb is white mycelium on a white bed.

Commercial climate control is out of reach for small growers. This project, set by the partner's design brief of 4 December 2026, aimed at a small automated box: an 80 L clear polypropylene container (680 × 465 × 360 mm), one cycle of about 17 days on pre-colonised compost, manual harvest, a hard budget of USD 400, and fully offline operation, because the intended setting (urban Lebanon) has unreliable power and connectivity.

## 1.2 Problem statement

A low-cost, offline box must do three things. It must hold the climate the crop needs, in a sealed volume where ventilating to remove CO2 also dries the air and where cooling must be achieved within a tight power and cost budget. It must warn the grower of mold early enough to act, using only an inexpensive RGB camera, when the most dangerous competitor (cobweb) cannot be separated from healthy mycelium by colour in a single photograph. And it must report its status without depending on a network or a laptop for its basic control. The engineering question is whether these requirements can be met together with low-cost parts, and how each can be verified.

## 1.3 Aim and objectives

The aim was to design, build and verify an automated growing box with laptop-side mold warning. The objectives, as set out in the brief and the hardware plan, were:

1. Derive measurable requirements from the design brief and the hardware plan.
2. Build and bench-test the sensor board and each actuator.
3. Implement closed-loop control with hysteresis and fail-safes.
4. Detect mold on a laptop from RGB photographs.
5. Log data and provide read-only Wi-Fi status reporting.
6. Demonstrate a multi-hour run of the complete system.

## 1.4 Scope, division of work and use of AI

The project had two sides. The hardware (wiring, sensors, relays, pump, cooler design, camera board) and the control firmware are the work of the project partner (Ameer). They are described in Chapters 4 and 9 from the partner's documents and are not claimed here. The software and analysis reported in Chapters 4–8 were produced on the student's laptop between 16 and 19 December 2026, largely by AI agents (Claude Code, Anthropic) under the student's direction, as set out in the statement of AI use. [TO FILL: one or two sentences, in the student's own words, on what the student personally decided, checked and changed.] A project rule kept the software work off the hardware: no software in this report was compiled for or run on the boards. On 18 December 2026 the student decided that mold detection would be evaluated as a proof of concept on public photographs only. No image from the project's own chamber or camera was used; this applies to every mold result in the report.

## 1.5 Contributions

1. A requirements-to-evidence analysis of the box, showing which requirements are verified, which are not, and what test would verify each.
2. An engineering analysis of the recorded design from existing data: thermal load, dew point against the cooler's cold side, control law, failure modes, power budget and cost.
3. A behaviour model of the control firmware that identified twelve risks with no hardware cost to fix, including a stray serial character that disables automatic control and unlimited watering from a dry-reading probe, each with a proposed fix and a model test.
4. Host-side tools ready for bench work: a serial-log parser with 21 automated checks, and a read-only status-endpoint specification with a mock server.
5. A controlled evaluation of four mold-detection approaches on public data, using pre-registered criteria, locked single runs and cluster-level confidence intervals. It shows that the brief's rule-based RGB detector does not discriminate on real photographs, that a supervised CNN fails across domains, and that a healthy-only detector works with 20 healthy photos in one controlled dataset but not in another.

## 1.6 Structure of the report

Chapter 2 reviews the literature. Chapter 3 states the requirements, and Chapter 4 the system design and its analysis. Chapter 5 sets out how each kind of evidence was produced and judged. Chapters 6–8 report the firmware review, mold detection and the host-side tools. Chapter 9 presents the evidence against each requirement, Chapter 10 discusses it, including threats to validity, and Chapter 11 concludes.

---

# 2 Literature review

## 2.1 Growing conditions

Button-mushroom crops are produced in rooms where temperature, RH and CO2 are managed together. A review of primordia formation concludes that lowering both temperature and CO2 is needed to trigger fruiting [14]. In one experiment reported there, a room held at 25 °C and ventilated to CO2 below 1000 ppm developed only smooth, undifferentiated primordia, and fruiting continued only when the temperature was lowered to 18 °C. An unventilated room cooled to 18 °C (CO2 above 3000 ppm) showed no morphological change beyond early knots until it was ventilated below 1000 ppm, and holding about 5000 ppm CO2 slowed development [14]. In that study the 25 °C ventilated room was a treatment, not the control. The review gives temperature reduction as a necessary trigger together with lower CO2, but no single set-point table [14]. Conditions inside small-scale production rooms have been measured [15].

No source reviewed here states "18–25 °C, 85–90 % RH, CO2 below 1000 ppm" as one recommended set. These values come from the project's own brief and plan; the CO2 limit agrees in direction with [14]. The brief itself gave stage-dependent temperatures (Table 10), which the later plan replaced by a single 18–25 °C range. No grower guide giving stage-dependent set points was found and verified, which limits how far the targets themselves can be justified.

In a closed 80 L box CO2 must be removed by ventilation, and ventilation dries the air, so the fans and the humidifier interact. The partner's design review flagged this and left it open.

## 2.2 Fungal competitors

Green mold in *A. bisporus* compost was traced to *Trichoderma aggressivum*, which caused a commercial epidemic and was separated from other *Trichoderma* species by Samuels et al. [6]; the form *T. aggressivum* f. *aggressivum* was first reported in Europe in 2017 [7]. Grower guidance describes the early stage as whitish mycelium that is hard to identify, with a slight compost-temperature rise and a smell, followed by dark green sporulation within about three to five days [8]. A camera looking for green therefore sees the late, sporulating stage. Molecular methods are regarded as the most promising tools for early detection of *Trichoderma*, although they still need optimisation for real-time, in-field use [9]. Vision-only detection must therefore be described as a limited, late warning.

Cobweb is caused by *Cladobotryum* species; in commercial *A. bisporus* crops in Spain the agent was identified as *C. mycophilum* [10]. It begins as aerial, whitish mycelium over the casing and can quickly become a dense white mass [12]. It causes production losses [10], [11], and resistance to fungicides complicates its control [12]. Cobweb is white on a white bed, so colour alone separates it poorly; the project's requirements therefore specify growth rate per grid cell as the main cue. A study using near-infrared hyperspectral imaging (900–1700 nm) discriminated cap lesions caused by *Cladobotryum dendroides* from healthy tissue [13], but this needs a hyperspectral camera, not an RGB module.

## 2.3 Image-based disease detection

Most published work found is based on deep learning. Albayrak et al. benchmarked 20 pre-trained CNNs on 3,195 *Agaricus* images in five classes (healthy, bacterial blotch, dry bubble, cobweb, wet bubble) taken under uniform white light; the paper states that its dataset was not released [16], and an earlier data paper by the same group describes a larger collection [17]. The same group later released a Zenodo dataset (D-ZEN, Section 7.3) [36]; its record states that images from this collection were used in [16] and [17]. Its white-light subset has 3,195 photos, the same number as in [16]. Yacharam and Chandra Sekhar used a Random Forest on texture and edge-filter features for pixel segmentation of mushroom diseases, and argued that images of diseased mushrooms are scarce [18]. Jareanpon et al. report an intelligent farm system with twice-daily inspection and a deep-learning model for fungal disease in Sajor-caju mushrooms, with precision 94.35 % and F1 89.47 % on n = 13,500 and detection within roughly 6–12 h [19]. HSV colour histograms have been used to classify growth stages of *Pleurotus* mycelium cultures, with a CNN variant reported separately [20]. Lightweight detectors exist for oyster-mushroom grading, not disease [21], and IoT systems for mushroom cultivation monitor and control temperature and humidity [26].

Three observations follow. First, in the parts of these works that were checked, no numeric colour thresholds were found for green mold on brown compost or for cobweb on white mycelium, so the thresholds in this project had to come from its own data. Second, most images are of individual mushrooms or bags, not a fixed top-down view of a bed over time, so transfer to a box camera is unproven. Third, the headline accuracies in [16] and [19] are not directly comparable with any result in this report: [19] reports results on its own data, and D-ZEN is not independent of [16], while the v3 and proof-of-concept results on D-ZEN use different splits and cluster-level metrics.

The public datasets used in this project are the M18K dataset [22], the Mendeley mushroom disease dataset of cultivation bags [23], a Hugging Face *Trichoderma* oyster-mushroom set [24], [25] and the Zenodo *Agaricus* dataset [36] (Section 7.3).

## 2.4 Colour constancy and small-sample statistics

Automatic white balance changes the apparent colour of mold. The grey-world assumption — that the average colour of a scene is grey — goes back to Buchsbaum [3]; "shades of grey" generalises it [4], and a survey compares colour-constancy estimators [5]. The v2 detector uses a reference card and grey-world-style normalisation (Section 7.6).

For small samples the Clopper–Pearson exact interval [1] is the classical choice and is conservative; alternatives such as the Wilson interval are discussed by Brown, Cai and DasGupta [2]. The methods used in this report are defined in Chapter 5.

## 2.5 Sensing and actuation hardware

The ESP32 is a dual-core 2.4 GHz Wi-Fi and Bluetooth system-on-chip [27]. The DHT22/AM2302 is an RH and temperature sensor specified at ±2 % RH (maximum ±5 %) and ±0.5 °C [29]. The DS18B20 is a 1-Wire digital thermometer with ±0.5 °C accuracy from −10 to +85 °C [30]. The MH-Z14A is an NDIR CO2 module with a zero-point calibration command and a range command [31]. The OV2640 is a UXGA image sensor with an on-chip compression engine, configured over its SCCB control bus [28]. The cooler uses TEC1-12705 thermoelectric modules; no datasheet for them was checked, and the cooler model rests on module parameters derived in the partner's thermal study and on a third-party teardown cited there.

MQTT is an OASIS publish/subscribe standard, versions 3.1.1 [32] and 5.0 [33]. Espressif's ESP-MQTT library supports MQTT 5.0 and its examples verify the broker with a certificate bundle over TLS [34]; ESP-TLS warns that skipping verification is meant only for testing [35]. The project's Wi-Fi design is a read-only HTTP status endpoint; MQTT appears only as future work.

## 2.6 Gap

No reviewed work combines a low-cost, offline, fixed-camera RGB method using per-cell growth over time for green mold and cobweb on a bed, evaluated with exact intervals and a frozen configuration. This project addresses that combination in design, in synthetic verification and in a public-data proof of concept.

---

# 3 Requirements

The requirements were collected from the design brief of 4 December 2026, the partner's hardware specification, status notes and plan of 16 December 2026, and the mold-detection requirements extracted from those documents. Where the brief and the later files disagree, both are recorded (Appendix C).

**Table 1. Requirements, sources and pass tests.**

| ID | Requirement | Source | Pass test |
|---|---|---|---|
| R1 | Chamber air 18–25 °C (cooler ON above 24 °C, OFF at or below 21 °C) | status notes, plan, firmware | Multi-hour AUTO run: fraction of time in band; pull-down curve |
| R2 | RH 85–90 % (humidifier ON below 85 %, OFF at 90 %) | status notes, firmware | AUTO run: fraction of time in band |
| R3 | CO2 below 1000 ppm (fans ON above 1000 ppm, OFF below 800 ppm) | status notes, firmware | AUTO run with CO2 log |
| R4 | Watering: pump pulse when soil below 60 %, 10 min lockout | firmware | Bench pulse test; AUTO run |
| R5 | Offline: the controller runs without the laptop or a network | brief | Run with laptop disconnected |
| R6 | Mold warning from RGB photos on a laptop: grid cells and sub-cells, RGB only (no grayscale), no trained CNN, growth rate per cell as the main cue, reference re-taken at casing, advisory output | brief | Detection on real chamber images |
| R7 | Logging (content not specified) | brief | Log captured and checked |
| R8 | Wi-Fi status reporting to the grower | plan, step 7 | Status page reachable on the farm network |
| R9 | Budget cap USD 400; every component justified | brief, status notes | Costed parts list |
| R10 | Electrical safety: fuse per load, flyback diodes, common ground, relays OFF at boot | partner's handoff notes, brief | Inspection; boot test |

The status of each requirement is assessed in Chapter 9 (Table 26). Two requirements remain contested between the brief and the later files: the temperature targets (stage targets in the brief, Table 10, against a single 18–25 °C range later) and the heating and cooling method (a PTC heater, with Peltier cooling explicitly rejected, in the brief; a Peltier cooler and no heater later). No file records who changed them or why (Appendix C).

---

# 4 System design and analysis

This chapter describes the design inherited from the partner, as recorded in the partner's hardware specification, plan, schematics and thermal study of 11–16 December 2026, and analyses it. The design is the partner's; the analysis in Sections 4.4–4.8 was produced for this report from the numbers in those documents. Every value is labelled as **measured** (single bench runs by the partner, no reference instrument), **stated** (in a project document), or **calculated** (by the thermal study or recomputed for this report). Nothing in this chapter was tested on the assembled box. The mold-warning design is described in Chapter 7 and the logging and reporting design in Chapter 8.

## 4.1 Architecture

The design uses two ESP32 boards and a laptop (Figure 1):

- a **sensor/control board** (NodeMCU-32S) that reads all climate sensors, runs the control loop and drives four relays; it must keep running if the laptop or the network fails;
- a **camera board** (NodeMCU-32S) that commands two ESP32-CAM modules over wired UART and keeps time with a DS3231 real-time clock; this board is switched off in the current build;
- a **laptop** that would receive photos, run mold detection and keep logs.

![Figure 1. System architecture of the growing box as recorded on 16 December 2026. Solid boxes are built (test status in each box); dashed boxes and lines are switched off, designed only or laptop-only. The system has not been run as a whole.](v3-work/figures/v3_01_architecture.png)

The brief of 4 December described a different architecture (one ESP32, one Wi-Fi ESP32-CAM, a PTC heater, Peltier cooling rejected). No file records the decision to change; the options are set out in Appendix C.

## 4.2 Sensor board and actuators

**Table 2. Sensor-board pin and relay assignment** (hardware specification and firmware source).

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

The relay board is an eight-channel, active-high SRD-05VDC board with four channels used; the code sets every relay OFF before the pins become outputs. Every load has its own fuse close to the supply: 20 A cooler, 2 A fans, 2 A humidifier, 2 A pump, 1 A relay coil (Figure 2). A 12 V supply of at least 25 A feeds the cooler and, through a buck converter, a 5 V rail for the relay board, humidifier and pump. All grounds are joined, and flyback diodes are fitted across the pump motor and the automotive relay coil. Several details differ between the hardware files (soil-probe type, pump diode, pulse length, buck output voltage); they are listed in Appendix B.

![Figure 2. Automatic-control wiring schematic, Rev A, 11 December 2026 ("Not yet built or tested" at the time it was drawn). Source: the project partner's files.](figures/fig02-control-schematic.png)

## 4.3 Camera board

The camera board drives two ESP32-CAM modules (OV2640 sensor, 640 × 480 JPEG, quality 12) over wired UART and timestamps images with a DS3231 RTC. The plan specifies one camera on the lid in a light-tight box; the hardware specification gives two cameras. The command protocol exists in three versions in the files and is still open. The camera board is off in the current build, so no camera is integrated with the box.

## 4.4 Cooling design

The cooler is a "240 W" kit of four TEC1-12705 thermoelectric modules in parallel with four 80 mm fans, switched by the 30 A automotive relay through a 20 A fuse, with 5 cm of extruded polystyrene (XPS) outside the box and a 12 V fan required on the cold-side fins. There is no heater in the current design. The cooler was sized by a calculation-only thermal study of 10 December 2026, summarised in Table 3 and Figure 3. Its model assumes 35 °C outside air, 14 W of internal gain and 10 air changes per hour (ACH).

**Table 3. Thermal-study heat gain and balance temperatures (calculated, not measured).**

| Quantity | No insulation | 2 cm XPS | 5 cm XPS |
|---|---|---|---|
| Heat gain at 25 °C inside (W) | 64 (47 walls + 2.7 air + 14 internal) | 33 | 25 |
| Heat gain at 18 °C inside (W) | 99 | 46 | 32 |
| Balance temperature, kit A as delivered (°C) | 29.8 — cannot hold 25 °C | 23.9 — marginal | 19.3 — holds range, small margin |
| Balance temperature, kit B with cold-side fan (°C) | 25.1 — marginal | 16.1 — holds range | 10.3 — holds range |
| Pull-down time with kit B (min) | — | 118 | 107 |

Kit capacity is calculated as 36 W at 25 °C and 30 W at 18 °C for 179 W electrical input as delivered (A), and 64 W and 53 W for 187 W input with a cold-side fan (B). The modelled supply current is 14–16 A at 12 V; at 15 V the model gives about 20 A and 294 W for about 60 W of cooling. The study estimates 2.3–3.8 kWh per day and notes that direct sun would add about 150–200 W, which no configuration could remove.

![Figure 3. Calculated cooling capacity of the 240 W Peltier kit against chamber heat gain, 35 °C outside, 12 V supply. Dots are balance temperatures; not measured. Source: the partner's thermal study (10 December 2026).](figures/fig03-cooling-capacity.png)

Two consequences follow. First, the cooler holds the 18–25 °C range only with insulation and, for a useful margin, a cold-side fan. Second, with no heater the box cannot hold 18 °C when the room is colder. The brief's PTC heater would address this; the brief also rejected Peltier cooling because of its low coefficient of performance (COP), high current and the risk of condensation — the issues quantified below.

### 4.4.1 Thermal-load analysis

The equations behind Table 3 were recomputed from the study's inputs; all results below are calculated. The outside surface of the box is

A = 2(0.680·0.465 + 0.680·0.360 + 0.465·0.360) = 1.457 m²  (Eq. 4.1)

Using outside dimensions slightly overstates the transfer area of a tapered box; the inside dimensions are not recorded. The wall transmittance is the series sum

U = 1 / (1/h_i + t_PP/k_PP + t_XPS/k_XPS + 1/h_o),  Q_wall = U·A·(T_out − T_in)  (Eq. 4.2)

with the study's assumed values h_i = 5 W/m²K, h_o = 10 W/m²K, 2 mm PP (k = 0.22 W/mK) and XPS k = 0.034 W/mK.

**Table 4. Wall transmittance and wall heat gain at 35 °C outside (recomputed from the thermal study's inputs).**

| XPS | U (W/m²K) | Q_wall at 25 °C inside (W) | Q_wall at 18 °C inside (W) | Study (W) |
|---|---|---|---|---|
| none | 3.235 | 47.1 | 80.1 | 47 / 80 |
| 2 cm | 1.114 | 16.2 | 27.6 | 16 / 28 |
| 5 cm | 0.562 | 8.2 | 13.9 | 8 / 14 |

Sensible ventilation load is ṁc_p·(T_out − T_in) with ṁc_p = ρ·c_p·n·V/3600 = 1.2·1005·0.80/3600 = 0.268 W/K (Eq. 4.3) for n = 10 ACH of V = 0.080 m³, giving 2.7 W at 25 °C. The internal gain of 14 W is the study's allowance for compost metabolism (5 W for an assumed 10 kg), CO2 fans (5 W), humidifier (2 W) and cold-side fan (2 W). Adding the three terms reproduces every total in Table 3 to rounding.

**The air-change assumption is inconsistent with the brief.** The 10 ACH figure is an assumption of the study; the firmware ventilates only on CO2 or RH (Section 4.5), so the real rate is unknown until a run is logged. The brief gives the 80 mm fan as about 63 m³/h. Running continuously, one fan would give 63/0.080 ≈ 788 ACH, so 10 ACH corresponds to only about 7.6 s of fan time per 10 min. The brief's own example duty (30 s every 10 min) gives about 39 ACH, four times the study's assumption, which would raise the ventilation term at 25 °C from 2.7 W to about 10.5 W (calculated). The fan's delivered flow through the box has not been measured.

**Warm-up with the cooler off.** With the study's lumped heat capacity C = 32.5 kJ/K for the loaded chamber, the chamber follows

T(t) = T_∞ − (T_∞ − T₀)·e^(−t/τ),  τ = C/(UA + ṁc_p),  T_∞ = T_out + Q_int/(UA + ṁc_p)  (Eq. 4.4)

**Table 5. Warm-up of the loaded chamber with the cooler off, 35 °C outside (calculated).**

| Insulation | Rise rate at 25 °C inside, Q_gain/C (°C/h) | τ (min) | 18 → 25 °C (min) |
|---|---|---|---|
| none | 7.1 | 108.7 | 47.4 |
| 2 cm XPS | 3.7 | 286.4 | 96.8 |
| 5 cm XPS | 2.8 | 498.5 | 133.0 |

These time constants are long compared with the firmware's 3 min minimum ON/OFF time and 1 s decision tick. Together with the study's pull-down times of 107–118 min, they suggest that the cooler would cycle on a time scale of tens of minutes to hours across its 3 K hysteresis band, so relay wear from short cycling is unlikely in normal operation. This is an inference from the model, not a measured result.

**Peltier capacity.** The study uses the standard thermoelectric equations per module, with S = 51.3 mV/K, R = 2.38 Ω and K = 0.438 W/K derived from TEC1-12705 ratings:

I = [V − S(T_h − T_c)]/R,  Q_c = S·I·T_c − ½·I²·R − K·(T_h − T_c),  COP = Q_c/(V·I)  (Eq. 4.5)

For kit B at 25 °C inside (12 V, T_h = 65 °C, T_c = 12 °C from the study's heat-sink model) this gives 3.90 A per module, 15.6 A in total, 63 W of cooling for 187 W input, and COP = 0.34, matching the study. The other three operating points reproduce to within 1 W. In the study the model was compared with one third-party teardown test at 14.5 V and read about 9 % high; it has not been checked on the project's kit.

**Dew point against the cold side.** By the Magnus approximation (standard constants a = 17.62, b = 243.12 °C),

γ = ln(RH) + a·T/(b + T),  T_dew = b·γ/(a − γ)  (Eq. 4.6)

**Table 6. Dew point of the chamber air against the calculated cold-fin temperature.**

| Chamber air | Dew point (°C, calculated) | Cold fins with fan (about 12 °C) | Cold fins without fan (about 0 °C) |
|---|---|---|---|
| 18 °C, 85 % RH | 15.4 | below dew point | below dew point |
| 18 °C, 90 % RH | 16.3 | below dew point | below dew point |
| 22 °C, 90 % RH | 20.3 | below dew point | below dew point |
| 25 °C, 85 % RH | 22.3 | below dew point | below dew point |
| 25 °C, 90 % RH | 23.2 | below dew point | below dew point |

At every humidity target the cold fins are several kelvin below the dew point, so the cooler will condense water whenever it runs. It then acts as a dehumidifier working against the humidifier, and the latent load this adds is not included in Table 3. Condensation is therefore not an open risk but an expected operating condition, and the drip tray and drain recommended in the study are needed. The condensate rate has not been estimated or measured.

**Daily energy.** With duty d ≈ Q_gain/Q_c, E_day = d·P_in·24 h (Eq. 4.7). The study gives 3.8, 3.1 and 2.3 kWh/day for its three cases; recomputing with the cooler input alone gives 3.6, 3.0 and 2.2 kWh/day, so the study's figures appear to include the fans. The cooler alone is expected to use 6–11 times the daily energy of the roughly 15 W no-heating load assumed in the brief (0.36 kWh/day). This is the main criticism of the current cooling choice for a setting with unreliable power.

**Conflict with the brief's heat-loss figure.** The brief states that a bare 3 mm plastic box loses about 75 W at a 10 K difference. With the study's film coefficients, 3 mm PP gives U = 3.19 W/m²K and about 46 W; the brief's 75 W would need U ≈ 5.1 W/m²K. The brief's 10 mm foam figure (about 22 W) agrees with the calculation (24 W). The two documents use different, unstated assumptions and neither has been measured, so the wall-loss estimate carries an uncertainty of this order.

## 4.5 Control logic

The firmware (the partner's, built with the Arduino ESP32 core 2.0.17) implements a single-loop, sampled on/off controller with hysteresis and minimum dwell times, one independent rule per actuator. It starts in AUTO mode with all relays OFF and accepts single-letter serial commands (A for AUTO; F, H, C and P with arguments for manual fan, humidifier, cooler and pump control). Its timing is given in Table 7; because decisions run every 1 s but sensors update every 5 s (60 s for soil), the controller acts on the last valid reading.

**Table 7. Sampling and decision timing (read from the firmware source).**

| Quantity | Value |
|---|---|
| Control decision period | 1 s |
| DHT22 read period | 5 s (first read after 2 s) |
| DS18B20 read period / conversion | 5 s / ≥ 800 ms, 12-bit (0.0625 °C) |
| CO2 read period / reply timeout | 5 s / 200 ms |
| CO2 warm-up after boot | 180 s |
| Soil read period / settle time / samples | 60 s / 150 ms / mean of 10 |
| Status print period | 5 s |

The soil index is a two-point calibration per probe, clipped to 0–100 %:

m_p = 100·(r_dry − r_p)/(r_dry − r_wet,p),  m = mean of valid m_p  (Eq. 4.8)

with r_dry = 4095 and r_wet = 1331 and 1734 ADC counts, set from the 10 December bench test in a cup of water. It is a relative index, not volumetric water content, and its relation to casing moisture has not been established. The control temperature is the DHT22 air temperature when valid, otherwise the mean of the valid DS18B20 probes, otherwise undefined.

Each actuator follows a hysteresis relay: a unit that is OFF switches ON when its input crosses the ON threshold, a unit that is ON switches OFF when its input crosses the OFF threshold, and a requested change is applied only after the minimum dwell time (Table 8, Figures 4 and 5).

**Table 8. AUTO-mode control law (read from the firmware source).**

| Actuator | Turn ON when | Turn OFF when | Hysteresis | Minimum dwell | Forced OFF |
|---|---|---|---|---|---|
| Fans (CH2) | (CO2 valid, warm-up over and CO2 > 1000 ppm) or (DHT22 valid and RH > 95 %) | CO2 < 800 ppm and RH < 90 % | 200 ppm; 5 % RH | 30 s between changes | if CO2 and DHT22 both invalid |
| Humidifier (CH1) | RH < 85 % | RH ≥ 90 % | 5 % RH | 30 s between changes | if DHT22 invalid |
| Cooler (CH4 → 30 A relay) | control temperature > 24.0 °C | control temperature ≤ 21.0 °C | 3.0 K | 180 s ON and 180 s OFF | if both temperature sensors invalid |
| Pump (CH3) | soil valid, m < 60 % and 600 s since the last pulse (or no pulse since boot) | after a 5 s pulse | — | 600 s lockout (held in RAM) | — |

![Figure 4. Firmware switching thresholds and hysteresis bands against the project targets (green), as read from the source code. No measured data.](v3-work/figures/v3_02_control_bands.png)

![Figure 5. Control state machine read from the firmware source: the AUTO/MANUAL mode and the four actuator rules with their minimum times and sensor-loss cut-offs. The fan rule is also forced off at once if both the CO2 and humidity readings are lost. Not verified on hardware.](v3-work/figures/v3_03_control_state_machine.png)

The maximum AUTO watering rate is one 5 s pulse per 600 s, a pump duty of at most 0.83 % or 144 pulses per day — which is exactly what a probe out of the casing produces (finding 08, Table 16). The delivered water per pulse depends on the pump's flow at the installed head, which has not been measured. Any serial line other than "A", including line noise, puts the board in MANUAL, where the control law stops, there is no timeout and sensor faults do not switch loads off (finding 01). The validity rules that drive the forced-OFF column are given in Table 9.

**Table 9. Sensor validity rules used by the control law (firmware source).**

| Sensor | Valid reading | Becomes invalid when | Effect on control |
|---|---|---|---|
| DHT22 | not NaN, 0–100 % RH, −40 to 80 °C | 3 consecutive failed reads (about 15 s); last good value used in between | humidifier forced OFF; fan RH term dropped; cooler falls back to DS18B20 |
| DS18B20 (each) | not disconnected, not 85.0 °C (power-on value), −55 to 125 °C | no probe valid in a read cycle | used only as cooler fallback |
| MH-Z14A | correct header and checksum, 0–10 000 ppm | 3 consecutive bad replies; ignored during the 180 s warm-up | fan CO2 term dropped |
| Soil probe (each) | raw ≥ 50 counts | raw < 50 (power or wiring fault). A probe in air reads about 4095 = 0 %, which is treated as valid and dry | pump disabled only if both probes read < 50 |

**Sensor accuracy against the control band.** The DHT22 is specified at ±2 % RH, with a maximum error of ±5 % [29]. The humidifier band (85–90 %) is only 5 points wide, so the sensor's maximum error equals the whole band, and the sensor was never tested above about 58 % RH except in a breath test that saturated at 100 % (Table 24). Control in this band therefore needs either a sensor rated for high humidity or a calibration check at 85–90 % RH before R2 can be judged. The 3 K cooler band is wide relative to the DHT22's ±0.5 °C, but the two DS18B20 fallbacks disagreed by up to about 3 °C in the bench test.

**The fan–humidifier interaction.** Ventilating to remove CO2 also lowers RH, which can switch the humidifier on. At the fan's nominal flow, even short fan runs exchange the chamber air many times (Section 4.4.1), so the interaction is likely to be strong; it is untested.

**Stage-dependent targets of the brief (not implemented).** The firmware uses one fixed set of thresholds for the whole run. The brief requires stage-dependent targets switched by a day counter and an override button (Table 10). No code implements them, and they conflict with the later single range.

**Table 10. Stage targets in the design brief of 4 December 2026 (not implemented).**

| Stage (days) | Temperature | RH | CO2 | Fans |
|---|---|---|---|---|
| Case run (d0–7) | 24–25 °C | 90–95 % | high wanted (5 000–15 000 ppm) | OFF |
| Pinning (d7–10) | drop to 16–18 °C | within 85–95 % | < 1 000 ppm | continuous |
| Fruiting (d10–17) | 16–22 °C | 85–92 % | 800–1 500 ppm | intermittent |

With the firmware's fan rule (ON above 1000 ppm), the case-run stage would vent continuously and work against colonisation, and continuous fans in pinning would remove far more moisture than the atomiser can replace; the partner's design review therefore recommends CO2-driven fan bursts in every stage. A stage-aware control law has not been designed.

## 4.6 Safety design and failure modes

Safety measures in the design are: relays OFF at boot; the cooler current never passing through the small relay board (it drives only the coil of the 30 A relay); a fuse per load; flyback diodes; common ground; no loads powered from the ESP32's USB 5 V pin; sensor-failure cut-offs for the humidifier and cooler; and minimum switching times to protect the Peltier and the relays. Table 11 collects the failure modes found in the design, the firmware review (Chapter 6) and the analysis above. Severity (S), occurrence (O) and detection (D) are rated 1–10; RPN = S × O × D. The scores are qualitative judgements made while drafting this report from the project files, not measured rates, and are to be confirmed by the student [TO FILL: confirm or revise the S, O and D scores]. The ranking serves only to prioritise bench checks.

**Table 11. Failure-mode and effects analysis of the sensor/control board and loads (current build).**

| # | Item | Failure mode | Effect | S | O | D | RPN | Mitigation in design | Status |
|---|---|---|---|---|---|---|---|---|---|
| F1 | Soil probe | Out of casing or wire broken; reads dry | Pump pulses every 10 min without limit; casing waterlogged; reservoir emptied | 8 | 4 | 7 | 224 | Proposal 08: stop after 3 pulses without a rise | Proposal only |
| F2 | Controller | Repeated resets | Pump pulse at every boot; cooler relay cycled; CO2 control off if resets < 3 min apart | 7 | 4 | 6 | 168 | Proposals 02, 04, 09 | Proposals only |
| F3 | Serial link | Noise or any non-"A" line enters MANUAL | Automatic control stops indefinitely; no sensor cut-offs | 8 | 3 | 7 | 168 | Proposal 01: explicit command, 15 min timeout | Proposal only |
| F4 | Cooler relay | Contacts weld ON | Chamber driven towards about 10 °C (Table 3); 15–16 A continuous | 7 | 2 | 5 | 70 | 30 A relay; 20 A fuse; 3 min minimum times | In schematic; not tested |
| F5 | Peltier cold side | Condensation or frost on fins | Water drips on bed; RH lowered; ice blocks fins without fan | 5 | 8 | 4 | 160 | Cold-side fan; drip tray and drain | Not built |
| F6 | Peltier hot side | Hot-side fan stops | Module overheats; cooling collapses | 6 | 3 | 8 | 144 | None recorded | Open |
| F7 | 12 V wiring | Short in the cooler path | Fire risk in a plastic box | 10 | 2 | 3 | 60 | 20 A fuse at supply; 2.5 mm² wire; supply ≥ 25 A | Supply rating and final fuses open |
| F8 | DHT22 | Saturates or fails at 85–95 % RH | Humidifier OFF (fail-safe), RH falls; cooler on DS18B20 | 6 | 5 | 4 | 120 | Validity check; forced OFF; fallback | In code |
| F9 | DS18B20 pair | Disagree by about 3 °C | Fallback control temperature biased | 4 | 5 | 6 | 120 | Mean of valid probes | In code; no reference used |
| F10 | MH-Z14A | Reads low (no zero calibration) | Fans not run when CO2 is high | 6 | 4 | 7 | 168 | ABC disabled at boot | Zero calibration never done |
| F11 | Humidifier | Reservoir empty | Atomiser damaged; RH falls | 5 | 5 | 6 | 150 | Float switch (brief only) | Not in current build |
| F12 | Pump | Runs dry | Pump damage | 5 | 4 | 6 | 120 | None in build | Open |
| F13 | Relay board | Relays energise at boot | Short burst on all loads | 4 | 3 | 5 | 60 | Relays written OFF before pins are outputs | In code; boot test not recorded |
| F14 | Mains | Power cut | All loads off; timers reset (no RTC on sensor board) | 7 | 8 | 3 | 168 | Lead-acid backup | Runtime not measured |
| F15 | Manual commands | Bypass minimum times and lockout | Peltier cycling; unlimited watering | 5 | 2 | 6 | 60 | Proposals 10, 11 | Proposals only |
| F16 | Uptime | Timer wrap after 49.7 days | CO2 control off for 3 min | 2 | 1 | 9 | 18 | Proposal 12 | Beyond a 17-day cycle |

The highest-ranked items (F1, F2, F3, F10, F14) are software- or calibration-related, and each has a written fix or check; none has been closed on hardware. The lack of a float switch on the humidifier reservoir and of any hot-side fan monitoring are design gaps.

## 4.7 Power budget

No current has been measured on the assembled system; the relay-coil and pump currents are label or listing values, and the cooler current is calculated (Table 12).

**Table 12. Load table of the current build.**

| Load | Rail | Current | Power | Basis |
|---|---|---|---|---|
| Peltier kit, config B, 25 °C | 12 V | 15.6 A | 187 W | calculated |
| Peltier kit as delivered (config A) | 12 V | 14.9 A | 179 W | calculated |
| Hot-side fans, 4 × 80 mm | 12 V | 0.8 A | 9.6 W | listing |
| Cold-side fan (to be added) | 12 V | about 0.2 A | about 2.4 W | estimate |
| CO2 exchange fans, 2 × 12 V | 12 V | 0.42 A | about 5 W | listing |
| Relay board coils | 5 V | about 0.29 A | about 1.5 W | stated, not measured |
| Pump | 5 V | 0.1–0.4 A | 0.5–2 W | label estimate |
| Humidifier | 5 V | not recorded | about 2 W | estimate |
| ESP32 boards, sensors, cameras | 5 V / 3.3 V | not recorded | not recorded | — |

With the cooler and all fans on together the 12 V rail carries about 15.6 + 0.8 + 0.2 + 0.42 = 17.0 A, about 204 W (Eq. 4.9, calculated), which agrees with the study's own estimate. A 25 A supply would leave a margin of 1.47; the supply's real rating is not yet confirmed. At 15 V (about 20.6 A) the margin would fall to 1.2. The cooler's 15.6 A on its 20 A fuse is 78 % of the fuse rating; the fuse type and inrush currents are not recorded. The 5 V rail carries at least 0.29 A for the coils and up to 0.4 A for the pump, plus the humidifier; its total and the buck converter's rating are not recorded, so the 5 V headroom is unverified.

The current build mentions a lead-acid backup whose capacity is not recorded. For the 12 V 7 Ah battery of the brief, E = 84 Wh, or 42 Wh at 50 % depth of discharge (Eq. 4.10), giving the runtimes in Table 13.

**Table 13. Battery runtime estimates for a 12 V 7 Ah battery (calculated).**

| Load case | Load | Runtime, full capacity | Runtime, 50 % depth of discharge |
|---|---|---|---|
| Brief's design, no heating | about 15 W | 5.6 h | 2.8 h |
| Brief's design, PTC heater at 30 % duty | 36 W | 2.3 h | 1.2 h |
| Current build, cooler running | 187–204 W | 25–27 min | 12–13 min |

Lead-acid capacity falls at high discharge rates, so the cooler row is optimistic. In the current build a battery could carry the controller and sensors through a power cut but not the cooler; the design review's recommendation to shed the cooler and pump on battery is not implemented.

## 4.8 Cost estimate

The current build (two NodeMCU-32S boards, two ESP32-CAMs, the Peltier kit, a 25 A supply, a 30 A relay and 5 cm XPS) has not been costed, so requirement R9 cannot be judged. The only costed design is the brief's. Its priced lines (Table 14) sum to USD 146.58–153.59; the prices are as stated in the brief (USD, Lebanese suppliers, excluding VAT where noted there) and were not re-checked.

**Table 14. Priced items of the design brief of 4 December 2026 (subtotal calculated).**

| Item | Qty | Line (USD) |
|---|---|---|
| ESP32 DevKit | 1 | 18 |
| ESP32-CAM with USB programmer base | 1 | 12–13 |
| DS3231 RTC | 1 | 7 |
| 8-channel relay module | 1 | 4 |
| MH-Z14A NDIR CO2 sensor | 1 | 28–30 |
| Resistive soil-moisture modules | 2 | 1.60 |
| Float switch, 25 cm | 1 | 9 |
| Override button | 1 | 1 |
| PTC heater 70 W 12 V | 1 | 15 |
| 80 mm 12 V fans | 2 | 6 |
| 5 V ultrasonic atomisers (with spare) | 2 | 5 |
| DC water pump | 1 | 4.99 |
| LED strip 12 V, 60 cm | 3 | 3 |
| Switched-mode supply 12 V 20 A | 1 | 12 |
| Lead-acid battery 12 V 7 Ah | 1 | 10–13 |
| Buck converter 12 → 5 V | 1 | 5 |
| 12 V charger | 1 | 4.99–6 |
| **Subtotal of priced lines** | | **146.58–153.59** |

The brief's own electronics total is about USD 168 (the difference covers unpriced sensors, fuses, diodes, capacitors and wire), plus about USD 8 VAT and about USD 90 of substrate and consumables, giving its stated total of about USD 266–316 and a margin of USD 84–134 under the cap. Whether consumables count inside the cap was left to the supervisor. The Peltier kit alone was quoted in the brief at USD 69 and would also need a larger supply, fuse and relay, all of which are now in the build.

---

# 5 Verification approach

This chapter defines how evidence was produced and judged, so that later chapters can refer to it instead of repeating it.

## 5.1 Evidence categories

Four categories are kept separate throughout: **built and bench-tested** on hardware by the partner (single runs, no reference instrument); **built but untested** as a load or system; **designed or calculated only** (documents, schematics, calculations); and **software run only on a laptop** with synthetic, simulated or public data. A project rule kept all software work off the hardware: nothing in this report was compiled for, uploaded to or run on a board. Software tests with high coverage show that code does what its authors intended on the data they chose; they are not evidence that the box works.

## 5.2 Control-performance metrics (defined, not yet measured)

The pass tests of R1–R4 (Table 1) need a logged AUTO run, which does not exist. The metrics in Table 15 are implemented as automatic checks in the log tool (Chapter 8), so that a real capture can be judged against fixed rules.

**Table 15. Control-performance metrics and pass rules.**

| Metric | Definition | Pass rule |
|---|---|---|
| Time in band | f = (1/K) Σ 1[y_lo ≤ y[k] ≤ y_hi] over valid AUTO samples | ≥ 0.95 for 18–25 °C, 85–90 % RH, CO2 < 1000 ppm |
| Run length | time spent in AUTO | ≥ 1 h for a full run |
| Pull-down time | time from the last sample ≥ 25 °C to the first ≤ 18 °C | reported (plan step 5) |
| Hold after pull-down | time in 18–25 °C after recovery | ≥ 0.95 |
| Hysteresis and dwell conformance | every relay transition obeys Table 8; cooler periods ≥ 180 s | no violation |
| Pump spacing | interval between AUTO pulses ≥ 600 s, also across resets | no violation; boot pulse flagged |
| Fail-safe conformance | no load ON for two samples while its sensor reports an error | no violation |
| Duty cycle, switching rate, energy per day | d = (1/T)∫u dt; ON transitions per hour; ∫V·I dt | reported; needed to check Eq. 4.7 and Table 13 |

## 5.3 Detection metrics and intervals

For the mold studies the unit of analysis is the **cluster** — a specimen, scene, bag or time-lapse block — because photos of one object are not independent. Recall is TP/(TP + FN); the false-alarm rate (FA) is FP/(FP + TN) on healthy units only. The area under the ROC curve is computed in Mann–Whitney form for positive cluster scores S⁺ and healthy scores S⁻:

AUC = (1/(n₊n₋)) Σᵢ Σⱼ [1(S⁺ᵢ > S⁻ⱼ) + ½·1(S⁺ᵢ = S⁻ⱼ)]  (Eq. 5.1)

that is, the probability that a randomly chosen diseased cluster scores higher than a randomly chosen healthy one; 0.5 is chance. Proportions carry exact Clopper–Pearson 95 % intervals [1]:

p_lo = B⁻¹(0.025; x, n − x + 1),  p_hi = B⁻¹(0.975; x + 1, n − x)  (Eq. 5.2)

where B⁻¹ is the inverse regularised beta function. False-alarm rates per camera-week on synthetic runs carry exact Poisson intervals, λ_hi = χ²₀.₉₇₅,₂F₊₂/(2T), which for F = 0 reduces to 3.689/T (Eq. 5.3). AUC intervals use a cluster bootstrap: B = 4 000 resamples (seed 20261218) in which positive and healthy clusters are each drawn with replacement and Eq. 5.1 is recomputed; the interval is the 2.5th to 97.5th percentile. Rate differences between classes use the same scene-level resampling, and an interval containing 0 means no detectable difference.

## 5.4 Pre-registration and locked runs

The two CNN-based studies (Sections 7.7 and 7.8) were pre-registered: datasets, splits, candidates, metrics, gates and verdict rules were written down before any test data was opened, reviewed by an independent AI review, hashed and committed, and the test set was scored once in a locked run that refuses to run twice. The cross-domain gates were AUC ≥ 0.85 with lower 95 % bound ≥ 0.75, recall ≥ 0.75 and FA ≤ 0.20. A test passes if all gates hold, fails if any gate fails with enough data, and is inconclusive if there are too few clusters. The commit timestamps are local and self-asserted (nothing was pushed to an external record), so the order of events rests on the project's own records.

---

# 6 Firmware review and control-behaviour model

## 6.1 Method

Because the firmware could not be compiled or run from the laptop side, it was reviewed by reading. To make the reading testable, a Python model of the control logic was written that reproduces the firmware's state machine, thresholds, timers and serial parser line by line. The model was checked against the source by an independent AI review, which identified six further risks. It has 85 tests with 99.8 % line coverage. It shows what the code text says, not what the board does: boot timings are approximate and sensor physics is not modelled.

## 6.2 Findings and proposals

The review produced twelve findings, each with a note, a minimal patch against a text copy of the original sketch, a bench check and a model test showing the behaviour before and after (Table 16). All 13 patches (12 individual and one combined) apply cleanly to the copy; none has been compiled or tested on hardware. A patched copy of the model has one switch per proposal and 200 tests (99.7 % line coverage), including the original 85 with all patches off. The review also lists 11 places where documents or header comments do not match the code; among them, the cooler can start about 2 s after boot.

**Table 16. Firmware-review findings and proposals, in ranked order.**

| Rank | # | Finding | Proposed fix |
|---|---|---|---|
| 1 | 01 | Any line other than "A", including line noise and "H0", silently puts the board in MANUAL, where nothing reacts to sensors and nothing times out | Explicit MANUAL command, ignore unknown lines, 15 min manual timeout, keep the cooler cut-off |
| 2 | 02 | The pump pulses at the first soil reading after every reset, because the lockout is held only in RAM | Count boot as a pulse |
| 3 | 08 | A probe out of the soil or a broken wire reads dry, so the pump waters every 10 min without limit | Stop after 3 pulses that did not raise the reading |
| 4 | 04 | The cooler can start about 2 s after boot, skipping its 3 min minimum OFF time; a reset loop can cycle the Peltier relay | One-line change to the initial timer |
| 5 | 09 | Resets less than 3 min apart keep CO2 control off for as long as they continue | Warm-up handling change (needs a bench check first) |
| 6 | 03 | The error cut-off acts only when both redundant temperature sensors fail; the header comment overstates it | Correct the comment; optional report line |
| 7 | 10 | Manual cooler ON skips the 3 min minimum OFF | Respect the timer unless forced |
| 8 | 05 | Noise left in the serial buffer breaks the next "A" | Clear the buffer on a 1 s gap |
| 9 | 07 | Lines over 7 characters are cut silently | Reject long lines |
| 10 | 06 | A NUL byte truncates the command | Reject NUL |
| 11 | 11 | Manual pump commands ignore the soil reading and lockout | Apply the lockout |
| 12 | 12 | The CO2 warm-up restarts every 49.7 days (timer wrap) | Wrap-safe comparison |

## 6.3 Trade-offs

The proposals change behaviour in ways the partner must accept. With proposals 02 and 04 together, a board that keeps resetting stops running actuators: resets less than 3 min apart mean no cooling, and less than 10 min apart mean no automatic watering, silently. Proposal 01 changes the meaning of "H0", which the bench notes used to enter manual mode. The limits chosen (15 min, 3 pulses) are suggestions. The firmware is the partner's and these are recommendations only; no record shows that any has been adopted.

---

# 7 Mold detection

This chapter reports four generations of mold detection — the rule-based designs v1 and v2 (the delivered detector, v2.2), a supervised CNN study (v3) and a healthy-only anomaly-detection proof of concept — together with every failure. All results come from synthetic images or public photographs (Section 1.4).

## 7.1 Requirements and their consequences

The mold requirements (R6) were extracted from the design brief: divide the image into grid cells and sub-cells; use RGB only, never grayscale; no trained CNN; run on the laptop; use growth rate per cell as the main cue; re-take the reference image at casing; and give advisory output only. The brief does not define detection performance, latency, the camera's field of view or the lighting. The brief bans trained CNNs and asks for growth rate per cell because white cobweb and white mycelium cannot be separated by colour in one photograph.

Two consequences shaped everything that followed. First, with no chamber photos, every threshold had to be set and checked on something else: synthetic images produced by the project, or public photographs of other setups. Second, a design that leans on change over time cannot be tested on public single photographs.

**Table 17. Mold-detection approaches studied.**

| Approach | Method | Meets R6? | Data used | Outcome |
|---|---|---|---|---|
| v1 | Fixed grid (48 cells of 5 × 5 sub-cells), colour change against a baseline frame | Yes | Synthetic | Many false alarms; 3 critical review findings |
| v2 / v2.1 / v2.2 | Reference card, rolling references, absolute green rule, white-growth rule, regions in mm² | Yes | Synthetic; public photos (HF, M18K) | Passes synthetic logic checks; no discrimination on real public photos |
| v3 | Supervised CNN (EfficientNet-B0 [38] selected from 8) | No (trained CNN) | Public photos (D-ZEN, D-MEND, D-HF, D-M18K) | **NOT PASSED** (cross-domain FAIL) |
| Proof of concept | Healthy-only anomaly detection on a frozen pretrained CNN backbone | No (pretrained CNN features) | Same public photos | PASS on D-ZEN only; FAIL on D-MEND; false alarms on D-M18K |

## 7.2 Designs v1 and v2

**v1.** The first design split each 640 × 480 frame into 16 × 16-pixel sub-cells, grouped 5 × 5 into cells, giving 1,200 sub-cells and 48 cells. Each sub-cell's colour was compared with a baseline frame, and cells whose changed area grew over time raised a warning. On its first synthetic test, four of five no-mold scenarios produced false alarms. After tuning it reached precision 0.98, recall 0.73 and cobweb recall 0.42 on synthetic data, and on a simulated 17-day run 3.7 false alarms per week (upper bound 6.5) with 16 of 36 mold events found. On public Hugging Face photos it fired on 67 of 291 photos, with a cell-level AUC of 0.64 against a proxy label. An adversarial design review raised 3 critical, 7 high, 8 medium and 7 low findings, chiefly that the baseline frame blinds the detector to anything present at the start, that fixed cells cut through growing regions, and that a relative green score fires on any lighting change.

**v2.** The redesign (Figure 6) addressed these. Colours are normalised against a reference card in the image; references are rolled forward so that slow, uniform change is absorbed; green mold is detected by an absolute rule (hue between 80° and 200° with saturation above a minimum), so it does not depend on a baseline; white growth is tracked as connected regions measured in mm² and mm² per day; and alarms need both a minimum area and a minimum growth rate. Five keys were tuned on synthetic data: minimum saturation s_min = 0.10, green fraction f_G = 0.15, white-growth factor k_w = 4, minimum area A_min = 600 mm² and growth onset g_on = 400 mm²/day. The saturation threshold was later lowered to 0.08 by a project decision, although the design's own selection rule favoured 0.10; this is recorded as a deviation. The configuration was then frozen and hashed (SHA-256).

![Figure 6. Processing stages of the RGB grid-cell detector v2.2. Frames that fail a gate never enter references, growth rates or persistence counters. The output is advisory only.](v3-work/figures/v3_04_detector_pipeline.png)

**v2.1 and v2.2.** A code review led to v2.1 (a PAUSED_WATERING status so that watering splashes do not raise alarms, white growth reported only at WATCH level, and other fixes) and v2.2 (fixes for a crash, for the degraded state during watering and for a soft-cobweb label on mushrooms). v2.2 is the delivered rule-based detector. The code base has 338 tests (304 for the detector packages and 34 for the photo check), with 97 % line coverage on the detector package.

**Spatial resolution against the thresholds.** No camera image of the bed exists, so the following assumes that the 640 × 480 frame images the full 680 × 465 mm footprint. One pixel then covers about 1.06 × 0.97 mm, a 16-pixel sub-cell about 17 × 15.5 mm, and A_min = 600 mm² is about 580 pixels, roughly a 24 × 24 mm patch (calculated). At the onset growth rate g_on, a new region would take about 1.5 days to reach A_min. Since green appears only at sporulation, three to five days after the whitish early stage [8], a colour rule can at best warn several days into an infection within a 17-day cycle. This is the engineering meaning of "late warning" for R6.

## 7.3 Data

**Table 18. Datasets used for mold detection.**

| Code | Source | Content | Labels | Licence (as recorded) | Used in |
|---|---|---|---|---|---|
| Synthetic | Generated by the project | Simulated bed images with injected green-mold, cobweb, mushroom, watering and lighting events (v3 set: 69 scenarios, 25,272 frames) | Exact, by construction | Project's own | v1, v2 |
| D-HF | Hugging Face *Trichoderma* oyster-mushroom set [24], [25] | 291 phone photos in 28 scenes (160 mold, 80 no-mold, 51 excluded) | AI-made; spot-check agreement 90/85/45 % by class; 19 of 148 changed on re-check (12.8 %) | Apache-2.0 | v1, v2, v3, PoC |
| D-M18K | M18K dataset [22] | Time-lapse of healthy *Agaricus* beds | Assumed healthy | Image licence unconfirmed; local use only | v2, v3, PoC |
| D-MEND | Mendeley mushroom disease dataset [23] | 761 photos of mushroom cultivation bags (green mold, black mold, healthy; species not stated in the dataset record) | Dataset's own | CC BY 4.0 | v3, PoC |
| D-ZEN | Zenodo dataset [36] | *Agaricus* under uniform white light; white-light subset of 3,195 photos; healthy and four diseases (bacterial blotch, cobweb, dry bubble, wet bubble) | Dataset's own | CC BY 4.0 | v3, PoC |

None of these is a top-down view of a growing bed in a small box taken by an ESP32-CAM. D-ZEN contains no green mold; D-MEND shows green and black mold on cultivation bags (species not stated), photographed with another camera in another country; D-HF is oyster mushroom, not *Agaricus*.

## 7.4 Declared departure from requirement R6

The brief forbids a trained CNN. After v2.2 failed on real public photos (Section 7.6), the student authorised a supervised study (v3) and then a healthy-only proof of concept, both of which use convolutional networks pretrained on ImageNet. **This is a departure from requirement R6.** It was a design decision: once the R6-compliant detector had been shown not to discriminate, the question became whether any image method could separate the classes on the available data. These studies are not offered as the box's detector, and neither has been integrated with the box software. Their implication for R6 itself is discussed in Section 10.2.

## 7.5 Synthetic verification of v2.2 (logic checks only)

Synthetic tests check that the code does what the design says; they cannot show that the design detects real mold, because the same project generated both the images and the detector (Table 19).

**Table 19. Synthetic verification results (logic checks only).**

| Test | Result |
|---|---|
| v2b, CAM2, no-mold scenarios | 0 false alarms in 2.43 camera-weeks (95 % CI 0–1.52 per week); 34 % of frames suppressed |
| v2b, green mold | 8 of 8 detected (CI 0.63–1.00); cobweb 0 of 4 |
| v3 synthetic set, 3 beds | 0 false alarms in 7.29 camera-weeks (CI 0–0.51 per week); across all frames 0 in 41.29 camera-weeks (CI 0–0.09) |
| v3 synthetic set, green mold | 18 of 18 (CI 0.81–1.00), median delay 4 h |
| v3 synthetic set, cobweb at WATCH level | 22 of 25 (CI 0.69–0.97); 27 of 32 overall |
| Mushrooms raising an alarm | 0 of 793 |
| Frames in PAUSED_WATERING | 39.8 % on average (maximum 53.2 %) |

The v3-set figures were obtained with v2.1, which failed three other pre-registered criteria (an engine crash, a degraded status during daily watering and a mushroom label on soft cobweb); v2.2 fixed these and was re-scored on the same set. Because the same set was used to find and to confirm the fixes, the v2.2 pass is a regression check, not an independent test. The 40 % of frames paused for watering means the detector would be blind for a large share of the time in the simulated schedule. The Poisson upper bounds in Table 19 were re-derived from Eq. 5.3 (3.689/2.43 = 1.52, 3.689/7.29 = 0.51, 3.689/41.29 = 0.09 per week).

## 7.6 v2.2 on real public photos

**Green rule on D-HF.** Applied to one photo per scene, the v2 green rule fired on 10 of 11 green-mold scenes (CI 0.59–1.00) but also on 9 of 16 no-mold scenes (CI 0.30–0.80); over all photos, on 127 of 143 mold and 51 of 80 no-mold photos. A rule that fires on more than half of healthy scenes does not discriminate. Figure 7 shows typical overlays: yellow straps and bag texture are flagged as well as mold.

![Figure 7. v2 green-rule overlay on public Hugging Face *Trichoderma* photos: flagged pixels are shown in yellow and flagged cells in magenta. Tiles are not marked by label; yellow straps and bag texture are also flagged.](figures/fig08-hf-rule-overlay.png)

**Photo check.** A single-photo check was pre-registered, tuned on a development split and run once on a held-out split (Table 20, Figure 8).

**Table 20. Real-photo results of the v2.2 photo check (held-out split).**

| Measure | Result (95 % CI) |
|---|---|
| SUSPECT on no-mold photos | 4 / 40 = 10.0 % (2.8–23.7 %) |
| SUSPECT on green-mold photos | 2 / 57 = 3.5 % (0.4–12.1 %) |
| SUSPECT on dark-mold photos | 4 / 17 (6.8–49.9 %) |
| SUSPECT on all mold photos | 6 / 74 = 8.1 % (3.0–16.8 %) |
| Scene level: green / all mold / no-mold | 1/6 (0.4–64.1 %); 3/8 (8.5–75.5 %); 3/11 (6.0–61.0 %); Fisher p = 1.0 |
| Scene-bootstrap rate difference, mold − no-mold | pooled −18.7 to +10.1 points; green −23.0 to +3.6 points |
| Photo-score AUC (cluster bootstrap) | 0.598 (0.477–0.693); green only 0.577 (0.441–0.669) |
| M18K healthy beds | 0 / 75 SUSPECT; block level 0/5 (CI 0–52 %) |
| Single-photo green rule before the check | M18K healthy 49/75 = 65 %; HF no-mold 24/40 = 60 %; HF green mold 52/57 = 91 % |
| Development split, frozen settings, scene recall | 1.7 % |

![Figure 8. Share of held-out public photos flagged SUSPECT by the v2.2 photo check, with exact 95 % intervals. Mold photos are not flagged more often than no-mold photos (AUC 0.598, 95 % CI 0.477–0.693; scene-level Fisher p = 1.0). Labels are AI-made.](v3-work/figures/v3_06_photocheck_rates.png)

The photo check flags mold photos less often than no-mold photos, its AUC interval includes 0.5, and the scene-level comparison has p = 1.0. Two scenes appear on both the mold and no-mold sides of the labels, which also shows how uncertain the AI-made labels are. **v2.2 does not discriminate mold from healthy scenes on these real photographs.** The low false-alarm rate on M18K is uninformative, because the detector also rarely fires on mold photos.

**Statistical power.** The held-out test had only 8 mold and 11 no-mold scenes, and the scene-level intervals span roughly 7–76 % (Table 20). Only a very large difference in SUSPECT rate could have been detected. The fair conclusion is therefore that no discrimination was detected and that the test was too small to detect a moderate effect.

**Colour fragility.** A ±10 % shift of the red and blue channels (a typical auto-white-balance change) changed the number of flagged cells by two to four times; normalising each frame by grey-world gains reduced the change to under 2 %. The reference card in v2 is meant to provide this normalisation in the box; it has never been photographed by the project's camera.

## 7.7 Supervised study v3 (pre-registered): NOT PASSED

**Protocol.** The v3 protocol fixed the datasets, splits, candidates, metrics, gates and verdict rules before any test data was opened (Section 5.4). Photos were grouped into clusters so that near-duplicates could not sit on both sides of a split.

**Selection.** Eight candidate CNNs were compared by five-fold cluster cross-validation on the training and validation pool of variant A (D-ZEN, D-HF and D-M18K; variant A never sees D-MEND). Variant B used the same configuration trained additionally on D-MEND training data. All eight reached pooled cluster AUC between 0.9991 and 0.9999, so the pre-registered tie rule (within 0.005, then fewer parameters) chose EfficientNet-B0 [38] with 4.0 million parameters. Per-source cross-validation did separate the candidates, but the rule did not use it.

**Table 21. Supervised v3 locked-test verdict.**

| Test | Gate | Result | Verdict |
|---|---|---|---|
| In-domain, D-ZEN, variant A | AUC ≥ 0.95 (lower ≥ 0.90); recall ≥ 0.90 at FA ≤ 0.10; per-class recall ≥ 0.80 | AUC 1.000 (1.000–1.000); recall 1.000 (0.994–1.000); FA 0.066 (0.033–0.115); per-class recall 0.907–0.978 | PASS on the point-estimate gates (FA upper bound 0.115 > 0.10; macro-F1 not computed); treated as a shortcut warning |
| Cross-domain, D-MEND, variant A | AUC ≥ 0.85 (lower ≥ 0.75); recall ≥ 0.75; FA ≤ 0.20 | AUC 0.625 (0.548–0.699); recall 0.852 only because nearly everything alarms; FA 0.820 (0.725–0.894) | **FAIL** |
| D-MEND seen domain, variant B | same | AUC 0.893 (0.843–0.937); recall 0.711 (0.624–0.788); FA 0.090 (0.040–0.169); same-bag leakage between training and test is probable, so these figures are likely inflated | **FAIL** (recall below 0.75) |
| D-HF | — | 4 mold and 5 healthy clusters; all healthy flagged | INCONCLUSIVE |
| M18K healthy time-lapse | photo FA ≤ 0.15 | 95.6 % of photos and 3 of 3 blocks flagged (variant B: 31.1 %) | **FAIL** |

The overall pre-registered verdict is **NOT PASSED**. The pattern is consistent with the model learning acquisition features of the Zenodo cabin rather than features of disease: it flags 82 % of healthy D-MEND bags and most healthy M18K photos. A perfect in-domain AUC on photographs from one cabin under one light is more likely to reflect acquisition shortcuts than real skill. The v2.2 detector, run as a baseline, returned CANNOT_JUDGE for all 942 D-ZEN test photos (no reference card and no time series) and flagged about 89 % of both classes on D-MEND. Eight protocol deviations were recorded (Appendix A); none changes the verdict.

## 7.8 Healthy-only proof of concept

**Idea.** If labelled mold photos from the target setting will never exist, a detector can instead learn only what healthy looks like and flag anything unusual. A PatchCore-style detector [37] was built on a frozen ImageNet-pretrained ResNet-50 [39] (the timm "a1" recipe [40], [41]; timm 1.0.32). It also departs from R6 (Section 7.4).

**Method.** Each photo x is resized to 256 × 256 (aspect ratio not kept). The layer-2 and layer-3 feature maps are smoothed with a 3 × 3 average pool, the layer-3 map is upsampled to the 32 × 32 grid of layer 2, and the two are concatenated and reduced to 512 channels, giving 1 024 patch vectors f_ij(x) per photo. A memory bank M keeps 10 % of the patches of N healthy training photos, chosen by greedy k-centre selection on a 128-dimensional random projection. A photo is scored by its most unusual patch, and a cluster G by the mean of its photo scores:

s(x) = max_ij min_(m ∈ M) ‖f_ij(x) − m‖₂,  S(G) = (1/|G|) Σ_(x ∈ G) s(x)  (Eq. 7.1)

The alarm threshold t is the (⌊0.05n⌋ + 1)-th largest score among the n healthy validation clusters of the same dataset, and a cluster alarms if S(G) > t (Eq. 7.2), which targets a validation false-alarm rate of at most 5 %. For n < 20 (D-HF n = 3, D-M18K n = 2) the threshold is the largest healthy validation score; it is fragile, so those domains were reported but not gated. Bank sizes N = 20, 50 and all available were run with five seeds each. Eq. 7.1 scores single photos against a healthy reference and does not use time; a variant using the brief's growth-rate cue (a bank from the same bed at earlier times) has not been built.

**Integrity.** The protocol, code, splits and weights were hashed and committed before the single locked run, which took 568.6 s on an RTX 3060 Laptop GPU (Figure 9). A final independent audit recomputed every number from the per-photo scores and found no mismatch. **The proof of concept is not blind:** the approach was chosen after the v3 test results had been seen, and a dry run on the validation split was seen before the protocol was frozen. The timestamps are self-asserted.

![Figure 9. Protocol of the healthy-only proof of concept: choose on validation data, freeze, hash, score the test set once, then audit. The approach was not blind and the timestamps are self-asserted.](v3-work/figures/v3_05_poc_protocol_flow.png)

**Table 22. Healthy-only proof-of-concept verdict per domain.**

| Domain | N = 20 (mean of 5 seeds) | N = 50 (mean) | N = all | Verdict |
|---|---|---|---|---|
| D-ZEN (410 healthy training photos; 652 disease and 167 healthy test clusters) | AUC 0.996; recall 0.986; FA 0.053; worst-seed AUC lower bound 0.990 | AUC 0.997; recall 0.990; FA 0.057; lower bound 0.991 | AUC 0.999 (0.998–1.000); recall 0.997 (650/652); FA 0.036 (6/167; 0.013–0.077) | **PASS**; N = 20 sufficed (smallest N tested) |
| D-MEND (164 healthy training photos; 128 mold and 89 healthy test clusters) | AUC 0.646 | AUC 0.713 | AUC 0.782 (0.717–0.843); recall 0.188 (24/128; 0.124–0.266); FA 0.045 | **FAIL** |
| D-HF (4 mold, 5 healthy clusters) | AUC 0.30–0.40; recall 0/4 | not run (37 healthy training photos) | AUC 0.35 (0.00–0.75); recall 0/4 | INCONCLUSIVE |
| D-M18K (healthy only, 45 test photos, 3 blocks) | 3/3 blocks alarmed | 2–3 of 3 blocks | 78 % of photos (35/45) and 2 of 3 blocks alarmed; 62–84 % across N and seeds | False-alarm level not met; threshold from only 2 validation clusters |

![Figure 10. Healthy-only detector: test cluster AUC for each seed against bank size N, with 95 % bootstrap intervals. Note the different vertical scales: the D-ZEN axis is strongly zoomed. The gates were decided at N = all.](v3-work/figures/v3_07_poc_auc_vs_n.png)

On D-ZEN, 20 healthy photos (the smallest bank tested) sufficed to separate healthy from four diseases; on D-MEND the same recipe failed, with most diseased clusters below the threshold (Figures 11 and 12), and on M18K it raised false alarms on most healthy photos. Figure 13 shows the operating points against the gates.

![Figure 11. Distribution of test cluster scores at N = all, as a share of each class, with the threshold set on validation data. D-ZEN classes separate well; on D-MEND they overlap and most diseased clusters fall below the threshold.](v3-work/figures/v3_08_poc_score_histograms.png)

![Figure 12. Cluster-level ROC curves of the healthy-only detector at N = all. Points mark the frozen operating threshold with exact 95 % intervals; the dotted line is chance.](v3-work/figures/v3_09_poc_roc.png)

![Figure 13. Recall and false-alarm rate at the frozen thresholds, with exact 95 % intervals and the pre-registered cross-domain gates (dashed). The cross-domain CNN reaches its recall only by alarming on 82 % of healthy clusters. The D-ZEN in-domain CNN had stricter gates of its own (recall ≥ 0.90, false alarm ≤ 0.10) than the lines drawn.](v3-work/figures/v3_11_recall_false_alarm.png)

**Controls.** Two cross-bank controls test whether the detector models "healthy mushroom" in general. A bank built on D-ZEN and scored on D-MEND was no better than chance (AUC 0.43, CI 0.35–0.50; recall 0 of 128). A bank built on D-MEND and scored on D-ZEN reached AUC 0.82 (CI 0.79–0.84; recall 0.66, FA 0.08, bacterial-blotch recall 0.22), which is explained by the cabin diseases standing out to almost any bank rather than by transfer.

## 7.9 What the mold work shows

The mold work shows that a rule-based RGB detector meeting the brief can be built and made to pass its own synthetic logic checks, yet does not discriminate on real public photographs; that a supervised CNN can look perfect on one controlled dataset and fail elsewhere; and that a healthy-only detector can work with very few healthy photos in one controlled setting and fail in another (Figure 14). It does not show that any method detects mold in the project's box or from an ESP32-CAM, it establishes no false-alarm rate for any deployment, and it does not test cobweb on beds or growth-rate detection on real time series. The v2.2 value in Figure 14 is a photo-score AUC on the D-HF held-out split, a different dataset from the other rows, so it is not a head-to-head comparison.

![Figure 14. All detector approaches on public photos: cluster AUC with 95 % intervals where reported, and the verdict for each test. No result comes from the project's chamber or camera. A PASS holds only for that dataset and must be read with the FAIL rows and controls.](v3-work/figures/v3_10_results_summary.png)

---

# 8 Host-side tools: logging and status reporting

## 8.1 Data logging

The hardware plan requires a log of each bench step and of the multi-hour run, but the firmware only prints text lines over USB serial. A host-side tool, `fyplog`, turns a saved serial capture into a table and a set of pass/fail checks. It reads a file or standard input only and never opens a serial port. It parses every line type the firmware prints (sensor summary, control state, mode, commands, boot banner, errors and partial lines), builds one row per 5 s, applies 21 checks that implement the pass rules of Table 15, and plots temperature, RH, CO2 and soil moisture against their target bands together with relay states and mode (Figure 15).

The tool has 102 tests with 98 % line coverage, using synthetic lines and fixture logs. Its formats were verified against the firmware source only, because no real board log exists. The demonstration output comes from an idealised synthetic log generated by the tool itself. That log passes the boot-pulse check, although the real firmware pulses the pump at boot after every reset (finding 02, Table 16); a passing demonstration therefore says nothing about the board, and the checks remain unvalidated on a real capture. A fixture that must fail this check has not yet been added.

![Figure 15. Output of the data-logging tool on an idealised synthetic log — not a real run.](figures/fig13-datalog-synthetic.png)

## 8.2 Read-only Wi-Fi status endpoint

Plan step 7 asks for Wi-Fi reporting to the grower. No Wi-Fi code exists in the firmware, and the firmware is the partner's, so the work here is a specification and recommendation. The sensor board would join the farm network as a station and fall back to its own access point; it would serve a human-readable page and a JSON status document, and accept no remote commands. The JSON follows a schema derived from the serial status lines, so that the same data can be logged by `fyplog`. The specification covers memory and timing impact (estimates only), security, failure modes and six bench tests for the partner.

A standard-library Python mock serves the status pages on the loopback interface only, from a replayed log or synthetic data, and converts JSON back into serial-style lines so that the round trip through `fyplog` can be tested. It has 127 tests with 99 % line coverage; a manual check confirmed that a write request to the status page is refused (HTTP 405). Thirteen questions for the partner remain open, and the board-side memory and timing numbers are estimates.

## 8.3 Detector integration

The interface between the camera side and the laptop detector was exercised only with fake data streams (48 tests, 99 % coverage). A browser viewer shows the detector's state per cell (Figure 16); the alarm and low-light states in the figure come from the test stream, not from any camera.

![Figure 16. Browser viewer of the detector output, driven by a fake stream of synthetic frames. The ALARM_WHITE and low-light states shown come from the test stream, not from any real camera.](figures/fig12-viewer.png)

---

# 9 Results against the requirements

## 9.1 Implementation status

**Table 23. Implementation status (19 December 2026).**

| Part | Status |
|---|---|
| Sensor board with 2 × DS18B20, DHT22, 2 soil probes, MH-Z14A | Built and bench-tested (single runs, 10 December) |
| Relay board, 4 channels | Built; click test passed (11 December) |
| Pump via relay | Bench-tested on a separate 5 V supply (15 December); 2 A fuse not fitted |
| AUTO mode | Ran on USB power (16 December); one DS18B20 read error (loose wire); humidifier relay switched ON at 66 % RH |
| Fans and humidifier as relay loads | Built; never tested as loads |
| Peltier cooler | Kit present; designed by calculation; never powered in the box |
| 12 V supply rating, final fuses | Open |
| Camera board with 2 × ESP32-CAM and DS3231 | Self-test on 7 December; off in current build |
| Wi-Fi in firmware | Does not exist |
| Firmware fixes (12 proposals) | Patches only; never compiled |
| Behaviour model, log tool, Wi-Fi mock | Laptop software only (Table 25) |
| Mold detection v2.2, v3, proof of concept | Laptop software; synthetic and public photos only |
| Multi-hour run, pull-down test, CO2 zero calibration | Not done |

## 9.2 Hardware bench tests

All hardware tests were carried out by the partner between 7 and 16 December 2026. Each is a single run with no reference instrument, so none establishes accuracy; they show that each part responds (Table 24, Figures 17 and 18).

**Table 24. Bench tests that exist.**

| Date | Part | Result |
|---|---|---|
| 7 Dec | Camera board, 2 × ESP32-CAM | Self-test 3/3 captures per camera; links PASS; images about 11 KB and 8 KB; first photo had a green tint |
| 10 Dec | 2 × DS18B20 | Both found; readings 16–21 °C; pairs 16.19/15.81, 21.38/18.25, 20.06/17.88 °C |
| 10 Dec | DHT22 | Room 20.2–20.3 °C and 57.8–58.3 % RH; breath peak 28.3 °C and 100 % RH |
| 10 Dec | Soil probes | Dry 4095 ADC counts; wet 1331 and 1734 in a cup of water (not compost) |
| 10 Dec | MH-Z14A | Warm-up 1232 → 998 ppm; room 995 → 969 ppm; breath reached the 5000 ppm full scale; 4295 ppm falling to 1183 ppm after about 3 min |
| 11 Dec | Relay board | All 4 channels click correctly (PASS); coil draw about 290 mA stated, not measured |
| 15 Dec | Pump through relay | Pulses correctly on a separate 5 V supply; 2 A fuse not fitted; current 0.1–0.4 A is a label estimate |
| 16 Dec | AUTO mode on USB | Ran; one DS18B20 read error from a loose wire; humidifier relay switched ON at 66 % RH as expected |

![Figure 17. CO2 sensor bench test, 10 December 2026: warm-up, room air and breath. Source: the project partner's sensor test files.](figures/fig05-co2-test.png)

![Figure 18. DHT22 humidity bench test, 10 December 2026. Source: the project partner's sensor test files.](figures/fig06-humidity-test.png)

The two DS18B20 sensors disagreed by up to about 3 °C in one pair, which may reflect placement rather than error. The DHT22 was never tested in the 85–90 % RH band where control happens (Section 4.5), and the CO2 sensor was never zero-calibrated. The fans and humidifier as loads, the cooler, a multi-hour AUTO run, the pull-down test and Wi-Fi were never tested.

## 9.3 Software tests

**Table 25. Software test suites (all run on the laptop only).**

| Component | Tests | Line coverage | Data |
|---|---|---|---|
| Control behaviour model | 85 | 99.8 % | Simulated sensor traces |
| Patched model | 200 | 99.7 % | Simulated |
| Data-logging tool | 102 | 98 % | Synthetic lines and fixtures |
| Wi-Fi mock | 127 | 99 % | Synthetic and replayed demo log |
| Integration with fake streams | 48 | 99 % | Fake streams |
| Mold detector and photo check | 338 | 96–97 % (detector and photo check); 69 % (evaluation script) | Synthetic; public photos |
| Proof-of-concept unit tests | 22 | not measured | Unit fixtures |

## 9.4 Evidence per requirement

**Table 26. Requirement traceability.**

| Req. | Pass test (Table 1) | Evidence | Verdict |
|---|---|---|---|
| R1 temperature | AUTO run; pull-down curve | Thermal calculation (Section 4.4); no cooler test | Not shown |
| R2 humidity | AUTO run, time in band | Relay switched at 66 % RH on USB; no humidifier load test; sensor accuracy ±5 % max against a 5-point band | Not shown |
| R3 CO2 | AUTO run with CO2 log | Sensor responds; fans not tested; no zero calibration | Not shown |
| R4 watering | Bench pulse; AUTO run | Pump bench test (separate supply); boot pulse and dry-probe risks found | Partly shown |
| R5 offline | Run with laptop disconnected | Architecture property; not run | Not shown |
| R6 mold warning | Detection on chamber images | v2.2 does not discriminate on public photos; CNN studies depart from R6 | Not met for the box |
| R7 logging | Log captured and checked | Tool built; synthetic logs only | Partly (tool ready) |
| R8 Wi-Fi | Status page reachable | Specification and mock | Not implemented |
| R9 budget | Costed parts list | Brief's design about USD 266–316; current build not costed | Not shown |
| R10 safety | Inspection; boot test | Design measures; FMEA (Table 11); pump test without its fuse | Partly |

No requirement among R1–R3 is shown to be met, because the loop from sensors to actuators to chamber climate has never been closed under load.

---

# 10 Discussion

## 10.1 Meaning of the results

**The hardware is a set of tested parts, not a tested system.** Each sensor responds, the relays click and the pump runs, but the loop that matters has never been closed under load. The most important single gap is a multi-hour AUTO run with the cooler, fans and humidifier connected, which would test R1–R3 at once and reveal the fan–humidifier interaction and the cooler's condensation.

**The cooling choice is the biggest design risk.** The thermal study shows that the kit covers the range only with insulation and, for margin, a cold-side fan, and that cold rooms need a heater the design no longer has. The analysis in Section 4.4.1 adds three points. The cold fins run below the dew point at every humidity target, so the cooler will dehumidify the chamber continuously while the humidifier works against it. The cooler draws about 15.6 A and 2.2–3.8 kWh/day, 6–11 times the no-heating load the brief assumed, in a setting chosen for unreliable power. And no plausible backup battery can carry it. The original brief rejected Peltier cooling for these reasons. Whether option A (current build), B (brief) or a hybrid is graded is an open team decision (Appendix C).

**The firmware review found real, cheap-to-fix risks.** A stray character putting the board in MANUAL with no timeout, a pump pulse after every reset, unlimited watering with a dry-reading probe, and the cooler starting about 2 s after boot would each matter in an unattended box, and they lead the FMEA ranking. None needs new hardware. They remain proposals until the partner compiles and bench-tests them.

**The mold-detection results are mostly negative.** Their value lies in showing, with controlled protocols, where the brief's approach fails and why synthetic verification could not reveal it. The rule-based detector passed every synthetic check it was designed against and then did not discriminate on real photographs. The supervised CNN looked perfect on one cabin and failed elsewhere, the classic signature of a shortcut. The healthy-only detector is the most promising result — 20 healthy photos sufficed in one controlled setting — but it failed on another dataset, false-alarmed on healthy beds and was chosen after the earlier test results had been seen. Without the pre-registration, locked runs, cluster-level intervals and cross-bank controls, the Zenodo results alone would suggest a working detector.

**Comparison with the literature.** [16] benchmarked 20 CNNs on images from the same collection as D-ZEN [36] and [19] reports precision 94.35 % on its own farm data. The v3 in-domain AUC of 1.000 on D-ZEN is consistent with such high figures, but the comparison is not direct: D-ZEN and [16] share images, the metrics differ (cluster AUC against accuracy and F1), and this report's cross-domain tests suggest that in-domain figures on controlled images say little about performance on a different camera and setting.

## 10.2 Should requirement R6 be revised?

The R6-compliant detector does not discriminate on the real photographs available, and the methods that worked on any dataset violate R6. Two parts of R6 are in tension with the evidence. The ban on trained CNNs excludes the only approach that separated classes at all, and the healthy-only variant needs no labelled mold photos from the box, which was the brief's practical reason for avoiding training. A defensible revision would allow a frozen pretrained backbone with a healthy-only bank built from the box's own early-cycle photos, combined with the brief's growth-rate cue, while keeping the advisory-only output and the laptop-side processing. Whether that revision is accepted is a decision for the team and supervisor; no detector, under either form of R6, has been validated on the box.

## 10.3 Threats to validity

**Internal validity.** The proof of concept is not blind: the approach was chosen after the v3 results were seen. The pre-registration timestamps are local and self-asserted. The v2.2 synthetic passes are confirmations on the set used to find the fixes. One v3 deviations file was edited after scoring (its frozen version is recorded), and most D-ZEN clusters are single photos, so sequential frames can fall on both sides of a split. The same AI agents designed, implemented and reviewed much of the work, so independent reviews were independent sessions, not independent people.

**External validity.** No mold result uses a chamber, a chamber camera or an ESP32-CAM image. The datasets differ from the box in species (D-HF), viewpoint, camera and light, and D-ZEN is one cabin under one light. The bench tests are single runs; the cooler, fans and humidifier have not been tested as loads.

**Construct validity.** D-HF labels are AI-made, with 45 % spot-check agreement for one class; M18K "healthy" is an assumption; no person labelled any image. Synthetic images were made by the same project that designed the detector. Growth-rate detection and cobweb on beds were never tested on real time series. The soil index is a calibration in water, not casing moisture, and the DHT22 accuracy at high RH is unverified. The literature search was limited, several references were checked by record or abstract only (Appendix F), and no grower guide for stage-dependent set points was verified.

---

# 11 Conclusion and future work

## 11.1 Conclusion

This project set out to design and verify a low-cost, offline growing box for *Agaricus bisporus* with laptop-side mold warning. Against its objectives:

1. **Requirements** were derived and traced (Table 1, Table 26). Two remain contested between the original brief and the current build: the temperature targets and the heating/cooling method. The current build has not been costed against the USD 400 cap; the only costed design, the brief's, came to about USD 266–316.
2. **Hardware.** The sensor board, relay stage and pump were built and bench-tested in single runs without reference instruments. The fans, humidifier and cooler have not been tested as loads.
3. **Closed-loop control** exists in firmware and ran in automatic mode on USB power, but has not been run with its actuators. The requirements on temperature, humidity and CO2 (R1–R3) are therefore not yet shown to be met. The thermal analysis indicates that the Peltier cooler can hold the range only with insulation and a cold-side fan, cannot hold 18 °C in a cold room without a heater, and draws about 15.6 A at 12 V by calculation. Its cold side runs below the dew point at every humidity target, so it will condense water continuously. A firmware behaviour model identified twelve risks relevant to unattended operation, with fixes proposed but not yet compiled.
4. **Mold warning** was not achieved for the box. The rule-based RGB detector required by the brief passed its synthetic logic checks but did not discriminate mold from healthy scenes on real public photographs. A supervised CNN failed its pre-registered cross-domain test. A healthy-only anomaly detector separated healthy from diseased *Agaricus* with 20 healthy photos in one controlled dataset, but failed on a second dataset and raised false alarms on healthy time-lapse photos. All mold results come from public photographs, and none from a growing chamber.
5. **Logging and status reporting** are available as tested host-side tools and a specification. Neither has been used with a real board.
6. **A multi-hour system run** has not been carried out.

The main engineering findings are three. First, the cooling choice is the dominant design risk, in power, condensation and the absence of heating. Second, low-cost firmware faults, not hardware, are the most likely cause of failure in unattended operation. Third, synthetic verification by the same team that designs a detector cannot reveal whether it works on real images. Pre-registered tests on independent real data are needed, and on such data the brief's colour-rule approach failed. The next decisive steps are a multi-hour closed-loop run with all actuators connected, and a once-only evaluation of the frozen detectors on human-labelled images from the box camera.

## 11.2 Future work

In priority order:

1. **Close the control loop.** Test the fans, humidifier and cooler as loads; make one multi-hour AUTO run with the box closed; record a pull-down curve, the cooler current and the condensate; capture the serial log and check it with `fyplog`.
2. **Decide the design baseline** (current build, brief or hybrid; Appendix C), including a heater and a drip tray, and produce a costed parts list for the chosen build against the USD 400 cap.
3. **Apply the firmware proposals** one at a time on a copy, compile and bench-check each, starting with 01, 02, 08 and 04; add a float switch and hot-side fan monitoring.
4. **Calibrate the sensors** against reference instruments: DHT22 (or a sensor rated for high humidity) at 85–90 % RH, CO2 zero point, soil probes in casing.
5. **Collect real images** from the box camera with the reference card, have them labelled by a person (ideally a grower), and score the frozen detectors once, including a healthy-only bank built from about 20 early-cycle box photos; decide whether R6 should be revised (Section 10.2).
6. **Implement the read-only Wi-Fi endpoint** after its six bench tests; MQTT [32]–[35] only as a later, local-network extension with images kept off the broker.
7. **Run a full growing cycle** (about 17 days) with logging and photographs.

A live demonstration of the laptop software with a webcam or phone (not the box camera) was planned for Tuesday 22 December 2026, after this report was written. It had not taken place at the time of writing, and no result from it appears in this report; at most it could show the software running on live images.

---

# References

[1] C. J. Clopper and E. S. Pearson, "The use of confidence or fiducial limits illustrated in the case of the binomial," *Biometrika*, vol. 26, no. 4, pp. 404-413, 1934, doi: 10.1093/biomet/26.4.404.

[2] L. D. Brown, T. T. Cai, and A. DasGupta, "Interval estimation for a binomial proportion," *Statist. Sci.*, vol. 16, no. 2, pp. 101-133, 2001, doi: 10.1214/ss/1009213286.

[3] G. Buchsbaum, "A spatial processor model for object colour perception," *J. Franklin Inst.*, vol. 310, no. 1, pp. 1-26, 1980, doi: 10.1016/0016-0032(80)90058-7.

[4] G. D. Finlayson and E. Trezzi, "Shades of gray and colour constancy," in *Proc. 12th Color Imaging Conf.*, 2004, pp. 37-41, doi: 10.2352/cic.2004.12.1.art00008.

[5] A. Gijsenij, T. Gevers, and J. van de Weijer, "Computational color constancy: Survey and experiments," *IEEE Trans. Image Process.*, vol. 20, no. 9, pp. 2475-2489, 2011, doi: 10.1109/TIP.2011.2118224.

[6] G. J. Samuels, S. L. Dodd, W. Gams, L. A. Castlebury, and O. Petrini, "*Trichoderma* species associated with the green mold epidemic of commercially grown *Agaricus bisporus*," *Mycologia*, vol. 94, no. 1, pp. 146-170, 2002, doi: 10.1080/15572536.2003.11833257.

[7] L. Hatvani, L. Kredics, H. Allaga, L. Manczinger, C. Vágvölgyi, K. Kuti, and A. Geösel, "First report of *Trichoderma aggressivum* f. *aggressivum* green mold on *Agaricus bisporus* in Europe," *Plant Dis.*, vol. 101, no. 6, p. 1052, 2017, doi: 10.1094/PDIS-12-16-1783-PDN.

[8] Agriculture and Horticulture Development Board, "Symptoms and biology of *Trichoderma aggressivum* in mushrooms." [Online]. Available: https://horticulture.ahdb.org.uk/knowledge-library/symptoms-and-biology-of-trichoderma-aggressivum-in-mushrooms (accessed Dec. 19, 2026).

[9] L. Šašić Zorić, L. Janjušević, M. Djisalov, T. Knežić, J. Vunduk, I. Milenković, and I. Gadjanski, "Molecular approaches for detection of *Trichoderma* green mold disease in edible mushroom production," *Biology*, vol. 12, no. 2, Art. no. 299, 2023, doi: 10.3390/biology12020299.

[10] J. Carrasco, M. J. Navarro, M. Santos, F. Diánez, and F. J. Gea, "Incidence, identification and pathogenicity of *Cladobotryum mycophilum*, causal agent of cobweb disease on *Agaricus bisporus* mushroom crops in Spain," *Ann. Appl. Biol.*, vol. 168, no. 2, pp. 214-224, 2016, doi: 10.1111/aab.12257.

[11] J. Carrasco, M. J. Navarro, and F. J. Gea, "Cobweb, a serious pathology in mushroom crops: A review," *Span. J. Agric. Res.*, vol. 15, no. 2, Art. no. e10R01, 2017, doi: 10.5424/sjar/2017152-10143.

[12] F. J. Gea, M. J. Navarro, M. Santos, F. Diánez, and J. Carrasco, "Control of fungal diseases in mushroom crops while dealing with fungicide resistance: A review," *Microorganisms*, vol. 9, no. 3, Art. no. 585, 2021, doi: 10.3390/microorganisms9030585.

[13] V. Parrag, J. Felföldi, L. Baranyai, A. Geösel, and F. Firtha, "Early detection of cobweb disease infection on *Agaricus bisporus* sporocarps using hyperspectral imaging," *Acta Aliment.*, vol. 43, Suppl. 1, pp. 107-113, 2014, doi: 10.1556/AAlim.43.2014.Suppl.16.

[14] J. J. P. Baars, K. Scholtmeijer, A. S. M. Sonnenberg, and A. van Peer, "Critical factors involved in primordia building in *Agaricus bisporus*: A review," *Molecules*, vol. 25, no. 13, Art. no. 2984, 2020, doi: 10.3390/molecules25132984.

[15] N. C. Sabeh, E. F. Wheeler, P. H. Heinemann, and D. M. Beyer, "Environmental conditions within small-scale *Agaricus bisporus* mushroom production rooms," *Appl. Eng. Agric.*, vol. 22, no. 6, pp. 907-917, 2006, doi: 10.13031/2013.22252.

[16] U. Albayrak, A. Golcuk, S. Aktas, U. Coruh, S. Tasdemir, and O. Baykan, "Classification and analysis of *Agaricus bisporus* diseases with pre-trained deep learning models," *Agronomy*, vol. 15, no. 1, Art. no. 226, 2025, doi: 10.3390/agronomy15010226.

[17] Ü. Albayrak, A. Gölcük, and S. Aktaş, "*Agaricus bisporus*'ta görüntü tabanlı hastalık sınıflandırması için kapsamlı veri seti" (in Turkish), *Mantar Dergisi*, vol. 15, no. 1, pp. 29-42, 2024, doi: 10.30708/mantar.1452976.

[18] R. K. Yacharam and V. Chandra Sekhar, "Semantic segmentation of diseases in mushrooms using Enhanced Random Forest," *Mach. Graph. Vis.*, vol. 32, no. 2, pp. 129-146, 2023, doi: 10.22630/MGV.2023.32.2.7.

[19] C. Jareanpon, S. Khummanee, P. Sriputta, and P. Scully, "Developing an intelligent farm system to automate real-time detection of fungal diseases in mushrooms," *Curr. Appl. Sci. Technol.*, vol. 24, no. 1, Art. no. e0255708, 2024, doi: 10.55003/cast.2023.255708. (Published online 2023.)

[20] H. Ujir, I. Hipiny, M. H. Bolhassan, K. N. F. K. Azir, and S. A. Ali, "Automating mushroom culture classification: A machine learning approach," *Int. J. Adv. Comput. Sci. Appl.*, vol. 15, no. 4, 2024, doi: 10.14569/IJACSA.2024.0150454.

[21] L. Shi et al., "OMC-YOLO: A lightweight grading detection method for oyster mushrooms," *Horticulturae*, vol. 10, no. 7, Art. no. 742, 2024, doi: 10.3390/horticulturae10070742.

[22] A. Zakeri et al., "M18K: A multi-purpose real-world dataset for mushroom detection, 3D pose estimation, and growth monitoring," *Computers*, vol. 14, no. 5, Art. no. 199, 2025, doi: 10.3390/computers14050199.

[23] A. Mazumdar, J. A. B. Shawon, S. Debnath, and M. Abdullah, "Mushroom disease dataset (healthy, single infected & mixed infected)," Mendeley Data, V2, 2025, doi: 10.17632/jrbx34k77g.2.

[24] S. Sangeetha et al., "Trcihoderma-Disease-Oyster-Mushroom-Dataset" [sic], Hugging Face. [Online]. Available: https://huggingface.co/datasets/sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset (accessed Dec. 19, 2026).

[25] S. Sangeetha, G. Nithish Kumar, T. Nisanth, S. Sibi, J. Sri Hari, and V. Siva Chandru, "Automated real-time infection detection in oyster mushroom using smart farming system," in *Proc. Int. Conf. Signal Process., Comput., Electron., Power Telecommun. (IConSCEPT)*, 2024, pp. 1-6, doi: 10.1109/IConSCEPT61884.2024.10627894.

[26] T. H. Nasution, M. Yasir, Fahmi, and Soeharwinto, "Designing an IoT system for monitoring and controlling temperature and humidity in mushroom cultivation fields," in *Proc. Int. Conf. Elect. Eng. Comput. Sci. (ICECOS)*, 2019, pp. 326-331, doi: 10.1109/ICECOS47637.2019.8984446.

[27] Espressif Systems, "ESP32 Series Datasheet," Version 5.3. [Online]. Available: https://documentation.espressif.com/esp32_datasheet_en.pdf (accessed Dec. 18, 2026).

[28] OmniVision Technologies, "OV2640 Color CMOS UXGA (2.0 MegaPixel) CameraChip with OmniPixel2 Technology," Advanced Information Preliminary Datasheet, Version 1.6, Feb. 28, 2006. [Online]. Available: https://www.uctronics.com/download/cam_module/OV2640DS.pdf (accessed Dec. 18, 2026).

[29] Aosong (Guangzhou) Electronics Co., Ltd., "Digital relative humidity and temperature sensor AM2302/DHT22," datasheet. [Online]. Available: https://cdn-shop.adafruit.com/datasheets/Digital+humidity+and+temperature+sensor+AM2302.pdf (accessed Dec. 18, 2026).

[30] Dallas Semiconductor, "DS18B20 Programmable resolution 1-Wire digital thermometer," datasheet (preliminary copy). [Online]. Available: https://cdn.sparkfun.com/datasheets/Sensors/Temp/DS18B20.pdf (accessed Dec. 18, 2026).

[31] Zhengzhou Winsen Electronics Technology Co., Ltd., "Intelligent infrared carbon dioxide module (Model: MH-Z14A), User's Manual V1.4," Mar. 31, 2021. [Online]. Available: https://static.chipdip.ru/lib/162/DOC045162736.pdf (accessed Dec. 18, 2026).

[32] A. Banks and R. Gupta, Eds., "MQTT Version 3.1.1," OASIS Standard, Oct. 29, 2014. [Online]. Available: http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html

[33] A. Banks, E. Briggs, K. Borgendale, and R. Gupta, Eds., "MQTT Version 5.0," OASIS Standard, Mar. 7, 2019. [Online]. Available: https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html

[34] Espressif Systems, "ESP-MQTT," ESP-IDF Programming Guide v6.1.1. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/mqtt.html (accessed Dec. 19, 2026).

[35] Espressif Systems, "ESP-TLS," ESP-IDF Programming Guide. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/esp_tls.html (accessed Dec. 19, 2026).

[36] Ü. Albayrak, A. Gölcük, and S. Aktaş, "Comprehensive image dataset of *Agaricus bisporus* diseases under controlled illumination conditions," Zenodo, version 1.0, May 17, 2026, doi: 10.5281/zenodo.20260929.

[37] K. Roth, L. Pemula, J. Zepeda, B. Schölkopf, T. Brox, and P. Gehler, "Towards total recall in industrial anomaly detection," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2022, pp. 14298-14308, doi: 10.1109/CVPR52688.2022.01392.

[38] M. Tan and Q. V. Le, "EfficientNet: Rethinking model scaling for convolutional neural networks," in *Proc. 36th Int. Conf. Mach. Learn. (ICML)*, PMLR vol. 97, 2019, pp. 6105-6114.

[39] K. He, X. Zhang, S. Ren, and J. Sun, "Deep residual learning for image recognition," in *Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2016, pp. 770-778, doi: 10.1109/CVPR.2016.90.

[40] R. Wightman, H. Touvron, and H. Jégou, "ResNet strikes back: An improved training procedure in timm," arXiv:2110.00476, 2021.

[41] R. Wightman, "PyTorch Image Models," Zenodo, doi: 10.5281/zenodo.4414861.

---

# Appendix A Protocol deviations of the v3 study

Eight deviations from the v3 protocol were recorded. Items 1–7 were written on 18 December 2026 before any model was trained or any test score was seen; item 8 was added after the locked scoring, so the deviations file no longer matches its pre-training hash (its frozen version is recorded by commit).

1. **Duplicate check by image hash was unusable.** On D-ZEN about 10 % of all photo pairs looked like near-duplicates to the perceptual hash, so the planned hash rules would have dropped almost all photos or merged whole classes. D-ZEN and M18K were therefore grouped by exact file hash and the dataset's own specimen or time-lapse block; D-MEND and D-HF used a looser hash rule. Leakage between training and test was then checked only by an embedding nearest-neighbour test, which flagged 13 of 1,302 test photos (12 D-ZEN, 1 D-MEND); a "de-leaked" result with those clusters removed is reported and changes no verdict. D-MEND has no usable timestamps, so photos of the same bag probably fall in both training and test; this inflates the variant B (seen-domain) result only, because variant A never trains on D-MEND.
2. **D-HF kept only clear labels.** Only the 240 photos with clear AI labels were used (160 mold, 80 healthy; 51 unclear photos excluded). A scene containing both classes can have its mold part in training and its healthy part in test. The D-HF test set has only 5 healthy and 4 mold clusters, so that test is inconclusive by the protocol's own rule.
3. **Input geometry changed.** Instead of resizing to 256 and cropping the centre 224 × 224, every photo was resized whole to 224 × 224 (aspect ratio not kept, nothing cropped), so that mold at the edges of wide M18K photos is not cut off. The same rule was applied to every candidate, dataset and split.
4. **Model selection used only the variant A pool.** Cross-validation (5 folds) used D-ZEN, D-HF and M18K only, so no D-MEND score influenced selection; variant B reused the chosen configuration with D-MEND training data added. A "tie" was defined as pooled cluster AUC within 0.005, after which the smaller model wins.
5. **Leak-check threshold.** The similarity threshold for flagging possible leaks was set per dataset at the 99th percentile of training-photo nearest-neighbour similarity, because the literal rule would have flagged nearly every photo.
6. **Split script extended.** The split script gained an optional column for D-MEND's three folders (for stratification); its output for the other datasets is byte-identical, and its hash was recorded before training.
7. **Weights.** The leak check used a generic ImageNet ResNet-50; all candidate weights were generic ImageNet or self-supervised weights, and their hashes were recorded when first downloaded, before any training.
8. **Baseline harness failure (added after scoring).** The first run of the v2.2 baseline harness read the wrong field and produced no usable verdicts; no number was read from it. The harness was corrected and run once more. The v2.2 detector itself was unchanged and deterministic, so the rerun could not be tuned to the test set. The v3 models themselves were scored exactly once.

Two further limitations are not protocol deviations but affect the results: 2,351 of the 2,729 D-ZEN clusters are single photos, so sequential frames of one specimen can fall in both training and test; and macro-F1, named in the in-domain gate, was not computed.

# Appendix B Unresolved hardware specification conflicts

1. **Design baseline:** the brief (one ESP32, PTC heater, Peltier rejected, stage temperatures) against the current build (two boards, Peltier, single range); no decision recorded.
2. **Mendeley dataset status:** older project documents describe the download as incomplete and unused; later ones show a complete copy used in v3 and the proof of concept. This report follows the later documents.
3. **Soil-probe type:** resistive with an LM393 module, or capacitive.
4. **Pump flyback diode:** 1N5819 (schematic) or 1N4007.
5. **Pump pulse length:** 2 s (schematic) or 5 s (code after 15 December).
6. **Buck converter output:** 5.1 V (schematic) or 5.00 V (set on 16 December).
7. **Number of cameras:** one (plan) or two (hardware specification).
8. **Camera protocol:** three incompatible command sets in the files.
9. **Insulation:** the thermal study concludes "5 cm required" for the kit as delivered, while 2 cm with a cold-side fan gives about twice the margin; the plan adopts 5 cm plus fan.
10. **Pump power path:** the pump test used a separate bench supply; the status notes describe the pump on the buck converter, for which there is no test report.
11. **Wall heat loss:** about 75 W (brief) against about 46 W (study's coefficients) for a bare box at a 10 K difference (Section 4.4.1).
12. **Air changes:** 10 ACH assumed in the thermal study against about 39 ACH implied by the brief's example fan duty (Section 4.4.1).
13. **Mold requirement R6 (no CNN)** against v3 and the proof of concept, which use pretrained CNNs (Section 7.4).

# Appendix C Design decision record (open)

No decision between the options below is recorded in any project document.

**Table 27. Unresolved design baseline.**

| | Option A — current build | Option B — design brief | Option C — hybrid |
|---|---|---|---|
| Boards | Two ESP32 (sensor, camera) | One ESP32 plus one Wi-Fi ESP32-CAM | to be decided |
| Temperature control | Peltier cooler, no heater | PTC heater; Peltier rejected | e.g. Peltier plus small heater |
| Temperature targets | Single 18–25 °C range | Stage targets (Table 10) | to be decided |
| Cameras | Two (hardware specification) or one (plan) | One wide-angle | to be decided |
| Cost | Not costed | About USD 266–316 | — |

# Appendix D AI use by work package

**Table 28. Work packages, AI production and the student's role.**

| Work package | Produced by | Student's role (decided, checked, changed) |
|---|---|---|
| Analysis of received documents; software scope | AI agents | [TO FILL] |
| Mold designs v1/v2, detector code, synthetic data, photo check | AI agents | [TO FILL] |
| Hugging Face image labels | AI agents only (no human label) | None |
| v3 study and proof of concept (protocols, training, locked scoring, audits) | AI agents | Decision of 18 December 2026: public data only; [TO FILL: other decisions] |
| Firmware model and review; logging tool; Wi-Fi design; integration | AI agents | [TO FILL] |
| Engineering calculations, references check, drafts of this report | AI agents | [TO FILL: what the student reviewed and changed] |
| Hardware, bench tests, schematics, thermal study, firmware | Project partner (partly AI-assisted per file footers) | [TO FILL: partner to confirm] |

# Appendix E Software availability and reproduction

All software runs on a laptop and none touches a board. Each component has its own Python environment and a pytest suite (Table 25): the control behaviour model and patched model; the data-logging tool, which can replay a saved log into tables, checks and plots; the Wi-Fi mock, which serves synthetic status on the loopback interface; the mold-detection packages, with a reproduction script that verifies file hashes; and the proof-of-concept code, whose locked run refuses to run a second time. Public datasets must be downloaded separately from their sources [22]–[24], [36]; the M18K images may not be redistributed until their licence is confirmed.

# Appendix F Reference verification note

On 19 December 2026 each reference was checked against its bibliographic record (Crossref, OpenAlex, Zenodo, DataCite) and, where open, its abstract or text; no reference was found to be non-existent or retracted. The claims for which each is cited were judged supported for [1], [2], [4]–[8], [14]–[18], [20]–[22], [24]–[27] and [31]–[35]; supported with a qualification for [19], [23] and [29]; partly supported for [9]–[13], [28] and [30], whose citing sentences were narrowed to what was seen; and not assessable from the record for [3]. Entries [36]–[41] were checked against their records. Datasheets [27]–[31] were last opened on 18 December 2026.
