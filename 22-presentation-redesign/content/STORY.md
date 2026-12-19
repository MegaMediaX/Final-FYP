# STORY: factual source for the examiner walkthrough

Written 2026-12-19 from the project files only. No code was run, no test image opened, nothing re-scored.

All paths are relative to `/home/marven/Documents/Final-FYP/`.

| Short name | File |
|---|---|
| TH §x | `16-thesis/THESIS-v3.md`, section x |
| FR | `15-mold-v3/04-reports/FINAL-REPORT.md` |
| POC | `15-mold-v3/04-reports/POC-REPORT.md` |
| PROTO | `15-mold-v3/07-proof-of-concept/PROTOCOL.md` |
| RES | `15-mold-v3/07-proof-of-concept/locked-run-1/result.json` (wins over any other file) |
| REG | `14-review-fixes/results-register.md` |

## Status labels

| Label | Meaning |
|---|---|
| **[BENCH]** | Built and bench tested on real hardware. Single runs, no reference instrument. |
| **[SIM]** | Tested on a laptop only (model, simulation, demo or synthetic data). Never on the hardware. |
| **[PUBLIC]** | Scored on public photos. Not the box, not the box camera. |
| **[CALC]** | Calculated. Not measured. |
| **[DESIGN]** | Written down or coded, not built or not run. |

## Read first: wording rule and claims that would become false

Project owner's rule for the walkthrough: the work is described as done by the team with the assistance of outside help, and the walkthrough does not say that AI built it.

The files say something more specific, and the examiners will have the thesis:

- The thesis states that AI agents (Claude Code) wrote essentially all software, analysis and drafts, over about 24 hours on 17–18 December (TH "Statement of generative-AI use", §1.4, Appendix D Table 28; `17-defence/QA.md` Q1–Q3; `16-thesis/INDEX.md`).
- All Hugging Face (D-HF) labels were made by AI. No person labelled any image. The reviews were AI sessions, not independent people (same sources; FR "Honest limits").
- The hardware work, bench tests, schematics, thermal study and firmware are attributed by the thesis to the partner (Ameer), partly AI-assisted (TH §1.4; schematic credit noted in `02-team-and-roles/team.md`).
- `02-team-and-roles/team.md` says no file assigns hardware, software, report, camera or thermal work to named people.

So the walkthrough **must not** say any of these:

| Claim | Why it is false or unsupported |
|---|---|
| "The team wrote the code / the analysis" (stated as the team's own hand work) | The thesis says AI wrote it. |
| "The team labelled the images" or "checked every photo" | No person labelled any image. |
| "Independently reviewed", "peer reviewed" | Reviews were AI sessions. |
| "The team soldered / built / tested the box" | Files show bench tests attributed to the partner only. No record of soldering. No record that the student did hardware work (`[TO FILL]` in the thesis). Safe: "bench tests were run on the sensor board and relays". |
| "Outside help" meaning a person or lab helped with software | Not documented. |
| "Validated", "detects mold in our box", "targets achieved", "tested on hardware" (for the host software), "the demo proves accuracy" | Banned by `17-defence/CHEATSHEET.md`. |

Flag for the owner: the neutral wording in the walkthrough and the AI disclosure in the thesis will be read side by side. This document does not change the thesis. Using passive voice ("the detector was built and scored") keeps the walkthrough true without naming who typed it, but it must not be used to deny AI use if asked.

---

## Chapter 1. The problem and the goal

**Plain English:** Grow button mushrooms in a small, cheap box that keeps its own climate and warns the farmer if mold appears. The work is a design and a proof of concept, not a finished product.

**What was done:** Problem statement and six objectives written (TH §1.2–1.3). Literature reviewed (TH §2).

**Thinking and decisions:**
- Crop: *Agaricus bisporus*; harvest is manual (TH §1, §3; `00-inbox-raw/status.md`).
- Mold matters because *Trichoderma aggressivum* (green mold) is white early and turns green at sporulation, about 3–5 days later, and cobweb (*Cladobotryum*) is white growth on white (TH §2.2, ref [8]). A colour method therefore warns late for green mold and struggles with cobweb.
- Why mushrooms rather than another crop: not documented.

**Dead ends and mistakes:** none documented at this stage.

**Key numbers:**

| Item | Value | Source |
|---|---|---|
| Box | 80 L clear polypropylene, 680 × 465 × 360 mm | TH §1, §3 |
| Cycle length | about 17 days | TH §1, §3 |
| Budget cap | USD 400 | TH §3 Table 1 (R9) |

**Status:** [DESIGN].

---

## Chapter 2. Requirements and constraints

**Plain English:** Ten requirements were set. Most are still "not shown", because the full box was never run.

**What was done:** Requirements R1–R10 with pass tests (TH §3 Table 1), traced to evidence (TH §9.4 Table 26).

**Requirements and thesis verdicts** (TH §3 Table 1; §9.4 Table 26):

| Req | Content | Verdict |
|---|---|---|
| R1 | Air temperature 18–25 °C | Not shown |
| R2 | Relative humidity 85–90 % | Not shown |
| R3 | CO2 below 1000 ppm | Not shown |
| R4 | Pump pulses when soil below 60 % | Partly shown |
| R5 | Works offline | Not shown |
| R6 | Mold warning: RGB grid cells, no grayscale, no trained CNN, growth rate per cell, reference re-taken at casing, advisory only | Not met for the box |
| R7 | Data logging | Partly |
| R8 | Wi-Fi | Not implemented |
| R9 | Budget | Not shown |
| R10 | Safety | Partly |

**Thinking and decisions:**
- A design brief of 4 December 2026 proposed: one ESP32 plus a Wi-Fi camera, a PTC heater, no Peltier cooler, and separate targets per growth stage (TH §4.5 Table 10, Appendix C).
- Current build: two boards, Peltier cooler, no heater, one range for the whole cycle (TH Appendix C).
- **Who changed this and why: not documented.** The thesis keeps it as an open decision with options A, B, C (Appendix C).

| Brief stage (not implemented; TH Table 10) | Temp °C | RH % | CO2 ppm | Fans |
|---|---|---|---|---|
| Case, days 0–7 | 24–25 | 90–95 | 5000–15000 | off |
| Pinning, days 7–10 | drop to 16–18 | 85–95 | < 1000 | continuous |
| Fruiting, days 10–17 | 16–22 | 85–92 | 800–1500 | intermittent |

**Dead ends and mistakes:** the brief's design was not followed and the reason was not recorded (TH Appendix C).

**Status:** [DESIGN].

---

## Chapter 3. Chamber hardware and control logic

**Plain English:** One ESP32 reads the sensors and switches four relays using simple on/off rules with a gap between on and off. Sensors and some relays were tried on the bench; the whole loop was never run.

**What was done:** (TH §4.1–4.7; `00-inbox-raw/hardware.md`, `status.md`, `software.md`)
- Sensor board NodeMCU-32S: 2 × DS18B20 (GPIO33), DHT22 (GPIO27), 2 soil probes (GPIO34/35, powered from GPIO26), MH-Z14A CO2 (UART GPIO16/17, auto-calibration off) (TH §4.2 Table 2).
- Relays, active high: humidifier GPIO18, fans GPIO19, pump GPIO23, cooler GPIO25 through a 30 A relay; fuses 20/2/2/2/1 A; 12 V supply of at least 25 A plus a 5 V buck (TH §4.2).
- Camera board: 2 × ESP32-CAM (OV2640, 640 × 480) and a DS3231 clock; switched off in the current build (TH §4.3).

**Control rules, read from the code** (TH §4.5 Tables 7–9):

| Output | On | Off | Timing |
|---|---|---|---|
| Fans | CO2 > 1000 ppm (after 180 s warm-up) or RH > 95 % | CO2 < 800 and RH < 90 % | 30 s |
| Humidifier | RH < 85 % | RH ≥ 90 % | 30 s |
| Cooler | > 24 °C | ≤ 21 °C | 180 s minimum |
| Pump | soil < 60 % : 5 s pulse | | 600 s lockout; at most 144 pulses a day (0.83 %) |

The board starts in AUTO. Any serial line that is not "A" switches to MANUAL.

**Thinking and decisions:**
- Cooling was sized by a calculation study: a "240 W" kit of 4 × TEC1-12705 and 5 cm XPS insulation (TH §4.4).
- No heater, so 18 °C cannot be held in a cold room (TH §4.4).
- The reasons for choosing each sensor model: not documented.

**Bench results** [BENCH] (TH §9.2 Table 24; `00-inbox-raw/status.md`):

| Test | Result |
|---|---|
| DS18B20 pairs | 16.19/15.81, 21.38/18.25, 20.06/17.88 °C (differ by up to about 3 °C) |
| DHT22 | room 20.2–20.3 °C, 57.8–58.3 % RH; breath 28.3 °C, 100 % |
| CO2 (MH-Z14A) | warm-up 1232→998 ppm; room 995→969; breath reaches 5000 full scale; 4295→1183 in about 3 min; about 660 ppm indoors on 16 Dec |
| Relay click | passed 11 Dec |
| Pump | passed 15 Dec, on a separate 5 V supply, without the 2 A fuse |
| AUTO on USB power, 16 Dec | humidifier relay switched on at RH 66 %; no humidifier wired; one DS18B20 had a loose wire |
| Camera self-test, 7 Dec | 3 of 3 captures, about 11 KB and 8 KB, green tint |

**Not built or not tested:** fans and humidifier never run as loads; cooler **never powered** [CALC]; no Wi-Fi in this firmware; no multi-hour run, no pull-down test, no CO2 zero calibration (TH §9.1 Table 23).

**Cooling numbers, all [CALC]** (TH §4.4 Tables 3–6, §4.7 Tables 12–13):

| Item | Value |
|---|---|
| Heat gain (5 cm XPS) | 25 W at 25 °C, 32 W at 18 °C |
| Balance temperature, kit as delivered (none / 2 cm / 5 cm) | 29.8 / 23.9 / 19.3 °C |
| Balance temperature, with cold-side fan | 25.1 / 16.1 / 10.3 °C |
| Cooler draw | 15.6 A, 187 W, COP 0.34, 63 W cooling |
| Everything on | 17.0 A, 204 W |
| Energy | 2.3–3.8 kWh/day (cooler only, recomputed: 2.2–3.6) |
| Pull-down time | 107–118 min |
| 7 Ah battery | 25–27 min of cooling (12–13 min at 50 % discharge) |
| Coil current | about 290 mA, stated not measured |

The cold fins are below the dew point at all targets, so water will condense (TH §4.4 Table 6).

**Cost:** brief's design about USD 266–316 (priced lines USD 146.58–153.59). **The current build is not costed** (TH §4.8 Table 14).

**Failure analysis:** top risk scores: dry soil probe 224; four others 168. Scores are AI judgement and not confirmed by a person (TH §4.6 Table 11).

**Dead ends, mistakes, open conflicts** (TH Appendix B): soil probe resistive or capacitive; pump diode 1N5819 or 1N4007; pulse 2 s or 5 s; buck 5.1 or 5.00 V; one or two cameras; camera command protocol (three versions); pump power path.

**Status:** sensor board [BENCH] in part; cooler [CALC]; full loop [DESIGN].

---

## Chapter 4. Checking the firmware

**Plain English:** The controller's logic was copied into a test model to look for faults. Twelve were found, fixes were proposed, and none is recorded as adopted or loaded onto the board.

**What was done:**
1. Python behaviour model of the firmware: 85 tests, 99.8 % line coverage. A later AI review found 6 more risks (TH §6.1; `08-control-sim/INDEX.md`).
2. 12 findings and 13 patch files (12 singles plus all); patched model: 200 tests, 99.7 % (TH §6.2 Table 16; `09-firmware-review/INDEX.md`, `README.md`).
3. 11 mismatches between documents and code (TH §6.2).
4. Later, 19 Dec: all 18 sketches compiled (ESP32 core 2.0.17 and 4.0.0) and the sensor board sketch run in a host simulation: 13 scenarios, 99 checks, 94 passed, 5 failed (4 bugs) (`18-firmware-sim/REPORT.md` §1–§2).

**Top four risks** (TH §6.2 Table 16):
1. A stray serial line puts the board in MANUAL with no time limit.
2. The pump pulses after every reset.
3. A dry or unplugged soil probe waters every 10 minutes for ever.
4. The cooler starts about 2 s after boot.

In the simulation a removed probe gave 36 pulses (180 s of pumping) in 6 hours (`18-firmware-sim/REPORT.md` §2).

**Thinking and decisions:** each fix has a trade-off, for example a reset loop would silently stop cooling and watering, and the meaning of command `H0` would change (TH §6.3). The ranked order to apply first: proposals 01, 02, 08, 04 (TH §11.2).

**Dead ends and mistakes:** the simulation also found an uninitialised camera setting and library log text on the camera link (`18-firmware-sim/REPORT.md` §2). A camera-board claim in `00-inbox-raw/software.md` (controller reads the clock) was found overstated (same report).

**Not shown:** QEMU booted the images but has no analogue inputs; nothing was uploaded to hardware (`18-firmware-sim/REPORT.md` §5).

**Status:** [SIM]. **Contradiction:** TH §6.2, §9.1, §11.1 and `09-firmware-review/README.md` say the patches were never compiled; `18-firmware-sim/REPORT.md` says the combined fixes compile on core 2.0.17 (281105 bytes) and pass in simulation. The later report is newer. Safe wording: "compiled and simulated on a PC, not loaded onto the board".

---

## Chapter 5. IoT link, server, safety rules, farmer phone screen, data logging

**Plain English:** A web server and a phone screen were written so a farmer can see readings. They work with made-up data; the real board has never talked to them.

**Design path:**
1. MQTT option studied; recommendation was no remote commands (`13-iot-architecture/INDEX.md`).
2. Read-only status endpoint on the board, tested with a mock: 127 tests, 99 % (`11-wifi-design/INDEX.md`; TH §8.2).
3. 19 Dec: the board calls a server every 2 s over HTTP, messages signed with HMAC-SHA256; server has control routes (`20-iot/INDEX.md`, `API.md` §1, §5). Why the design moved from read-only to commands: not documented in my reading.

**What was built:**
- New sketch `fyp_iot_client`: compiles (core 2.0.17: 70 % flash, 16 % RAM; 4.0.0: 85 % / 17 %), **never run on an ESP32** (`20-iot/INDEX.md`).
- Server: 172 tests pass, coverage not measured; container built (`20-iot/INDEX.md`).
- **Deployed** at `https://oradion.tech/chamber` with no sign-in and made-up demo data; equipment control refused from the web; anyone with the address can change the camera timer (`20-iot/DEPLOY.md`, "Public at https://oradion.tech/chamber").
- Remote commands are off in the board sketch by default (`REMOTE_COMMANDS 0`); the loop watchdog and pump timer are untested (`20-iot/INDEX.md`).

**Safety rules (checked on the board)** (`20-iot/API.md` §6): MANUAL ends after at most 900 s, after 60 s without the server, or at reboot; "off" is never refused; cooler forced off without a temperature or below 18 °C; humidifier off without an RH reading or at 98 % and above. Traffic is plain HTTP on the local network, not encrypted.

**Refusal limits** (`API.md` §3, §6): cooler refused below 18 °C; too wet at 98 % RH or 95 % soil; 3 min minimum off time for the cooler (5 s others); 60 s between pump pulses; 60 s of pumping per hour; pulse 1–30 s. Board-offline alarm after 30 s or more.

**Camera and mold result:** timer 1–168 h, up to 16 bays (default 2). A mold result is advisory, never drives a relay, and is marked `validated: false`. No camera is connected and there is no adapter from the mold detector (`API.md` §4, camera schedule; `20-iot/INDEX.md`).

**Farmer phone screen** (`21-farmer-ui/INDEX.md`): phone-first, English and Arabic (right-to-left), tabs Now / Settings / Controls, 8 rule tests, 320 px width without sideways scroll, a code review found 4 problems that were fixed. Tested in a desktop browser with demo data. **Not** tested on real phones or with the box; **Arabic not reviewed by a speaker** (as recorded).

Colour bands in the screen: temperature good 18–25, bad < 16 or > 28; RH good 85–95, bad < 75; CO2 good ≤ 1000, bad > 1500; soil good ≥ 60, bad < 40. **Contradiction:** RH "good" 85–95 against the requirement 85–90.

**Data logging** (`10-data-logging/INDEX.md`; TH §8.1): 102 tests, 98 %, 21 checks, synthetic data only. The demo log is idealised: it passes a boot-pulse check that the real firmware would fail.

**Detector integration:** 48 tests, 99 %, fake image streams only (`07-mold-detection/06-integration`, REG §C; TH §8.3).

**Dead ends and mistakes:** the MQTT option was not built. A first hosting plan using the sub-domain `chamber.oradion.tech` was dropped for the path address (`20-iot/DEPLOY.md`).

**Status:** [SIM] with a public demo. The thesis does not describe `20-iot` or `21-farmer-ui`, and says Wi-Fi is not implemented (TH §8.2, Table 26). That remains true for the box.

---

## Chapter 6. Mold detection attempts, in order

**Plain English:** Colour rules were tried first and failed on real photos. A trained network did very well on one photo set and failed on another. A method that learns only healthy photos worked on one set and failed on the other.

### 6.1 Colour rules v1 [SIM] (TH §7.2)
- **Done:** 48 cells (1,200 sub-cells) compared with a baseline frame; growth over time raises a warning.
- **Results (synthetic):** 4 of 5 no-mold scenarios gave false alarms at first; after tuning precision 0.98, recall 0.73, cobweb recall 0.42; 17-day simulation 3.7 false alarms a week (upper 6.5), 16 of 36 events found. Public HF photos: fired on 67 of 291; cell AUC 0.64 against a proxy label.
- **Why next:** an adversarial review (3 critical, 7 high, 8 medium, 7 low): the baseline hides anything present at the start; fixed cells cut growing patches.

### 6.2 Colour rules v2, v2.1, v2.2 [SIM] then [PUBLIC] (TH §7.2, §7.5, §7.6)
- **Done:** reference card colour correction, rolling references, green hue rule 80–200°, white growth in mm²/day. Settings tuned on synthetic data and frozen with SHA-256.
- **Documented deviation:** minimum saturation set to 0.08 by project decision, although the selection rule favoured 0.10.
- **v2.1:** watering pause, cobweb only at WATCH level. **v2.2:** fixed a crash, a degraded state during watering and a mushroom label on soft cobweb. 338 tests, 97 % coverage on the detector package.
- **Synthetic (logic only):** see TH §7.5 Table 19. Green 18 of 18; cobweb WATCH 22 of 25; mushrooms 0 of 793; 39.8 % of frames paused for watering. These were v2.1 runs that failed three criteria; the v2.2 re-score is a regression check, not an independent test.
- **Real public photos:** failed (chapter 8.1).
- **Why next:** it did not tell mold from no mold. The student authorised a CNN study, **a declared departure from R6** (TH §7.4).

### 6.3 Supervised CNN, v3 [PUBLIC] (FR; TH §7.7)
- **Done:** 8 candidates, 5-fold cluster cross-validation, gates written before the test was scored once.
- **Decision:** all 8 had pooled cluster AUC 0.9991–0.9999, so the pre-set tie rule picked the smallest, EfficientNet-B0 (4.0 M parameters).
- **Documented mistake in hindsight:** per-source CV did separate the candidates (HF AUC 0.818 against 0.916 for another candidate) and the rule did not use it. The warning was visible before the test (M18K healthy score 0.59 out of fold, 0.90 on validation).
- **Other documented problems:** 8 protocol deviations (TH Appendix A); duplicate-hash method unusable; macro-F1 not computed; the deviations file was edited after scoring, so its frozen hash no longer matches; a first baseline run failed and was rerun.
- **Why next:** not passed: failed on a different site (chapter 8.2).

### 6.4 Research step [PUBLIC, validation only] (`15-mold-v3/06-better-approach/RANKING.md`)
- **Done:** options ranked (AI synthesis, 18 Dec) for a detector on the box's own camera.
- **Recommended:** healthy-only memory bank first, then a few-shot probe or a vision-language model.
- **Advised against:** fine-tuning the CNN, test-time augmentation, more public-data training, zero-shot CLIP, SAM2, more colour tuning.
- **Prototype numbers (validation, Mendeley):** AUC 0.78 with 164 healthy photos, 0.70 with 50, 0.62 with 20; bank from another camera 0.38. One claim (0.78 "above" 0.625) was withdrawn as not like-for-like (RANKING §5).

### 6.5 Healthy-only detector [PUBLIC] (POC; PROTO §0–1; TH §7.8)
- **Decision (18 Dec):** no real chamber will ever be tested; proof of concept on public data only (FR, POC).
- **Method:** frozen ResNet50 features, 256 × 256 input, a memory of healthy patches (10 % coreset), score = most unusual patch, threshold from healthy validation photos set for about 5 % false alarms, N = 20, 50 or all, 5 seeds. **No diseased photo is ever used to set it up.**
- **Pass rule written beforehand:** AUC ≥ 0.85 (lower bound ≥ 0.75), recall ≥ 0.75, false alarm ≤ 0.20.
- **Not blind:** chosen after the v3 test results had been seen (FR, POC §3).

### 6.6 Demo (not yet held)
`15-mold-v3/09-demo-tuesday`: live page with heat map for a webcam or phone with stand-in objects; tests pass; never run with a real camera. Planned for Tuesday 22 Dec. It cannot show accuracy. A planned blind check (`08-blind-check`) was not run.

---

## Chapter 7. Datasets

**Plain English:** Four public photo sets and computer-made images were used. None shows the box.

**Splitting:** 55 / 15 / 30 % train / validation / test by a SHA-256 hash, keeping each group ("cluster") of related photos together (`15-mold-v3/ML-HANDOFF.md` §2). Counts below from `15-mold-v3/01-data/manifests/split.csv`; description and licence from `01-data/DATASETS.md`, TH §7.3 Table 18, FR.

| Set | Contents | Used | Train / Val / Test photos | Test clusters (mold or disease / healthy) | Licence | Main weakness |
|---|---|---|---|---|---|---|
| D-ZEN (Zenodo; Albayrak, Golcuk, Aktas 2026) | *Agaricus*: healthy, bacterial blotch, cobweb, dry bubble, wet bubble. 9,403 JPG, 912 × 912 | white-light part only, 3,195 | 1771 / 482 / 942 (healthy train 410) | 652 / 167 | CC BY 4.0 | one cabin, one light, probably one session per class, centred specimens, **no green mold**, sequential frames can cross splits |
| D-MEND (Mendeley jrbx34k77g v2) | mushroom growing bags: 299 healthy, 147 single-infection, 315 mixed | 761 | 415 / 112 / 234 (healthy train 164) | 128 / 89 | CC BY 4.0 "as recorded"; re-check failed (API error 502) | same-bag leakage probable; species: see contradiction 4 |
| D-HF (Hugging Face, sangeetha-s-ads) | oyster mushroom, *Trichoderma*, phone photos, 291 JPG, 28 scenes | 240 (160 mold, 80 healthy; 51 excluded) | 136 / 23 / 81 (healthy train 37) | 4 / 5 | Apache-2.0 | **AI-made labels**; spot check 90/85/45 %, 19 of 148 changed (12.8 %); far too small |
| D-M18K | time lapse of growing beds, sample of 150 (of 2121) | 150 | 75 / 30 / 45 (all healthy) | 0 / 3 blocks | **image licence unconfirmed**: local use only, never redistribute | "healthy" is assumed; threshold from 2 validation clusters |
| Synthetic | 69 scenarios, 25,272 frames (v3 set); 6,432 frames (v2b) | colour rules | n/a | n/a | own | made by the same project as the detector: logic checks only |

**Dead ends:** an earlier register entry called the Mendeley download incomplete and unusable (REG §C, §E); it was used later (TH Appendix B). Photo-hash duplicate detection was unusable on Zenodo and M18K (FR).

---

## Chapter 8. Locked test results

**Plain English:** The colour check did not work. The trained network worked on its own photo set and failed on another. The healthy-only method worked on one set, missed most mold on the second, and raised many false alarms on the healthy time lapse.

All intervals are 95 %. "Cluster" = group of related photos. All [PUBLIC].

### 8.1 Colour check v2.2 on real photos (REG §A; TH §7.6 Table 20)
| Measure | Result |
|---|---|
| No-mold photos flagged | 4/40 = 10.0 % (2.8–23.7) |
| Green mold photos flagged | 2/57 = 3.5 % (0.4–12.1) |
| Dark | 4/17 (6.8–49.9) |
| All mold pooled | 6/74 = 8.1 % (3.0–16.8) |
| Scene level: green / all mold / no-mold | 1/6, 3/8, 3/11; Fisher p = 1.0 |
| AUC | 0.598 (0.477–0.693); green only 0.577 |
| M18K healthy | 0/75 photos, 0/5 blocks flagged |

A ±10 % shift of red or blue changed the number of flagged cells 2–4 times. An older one-photo green rule flagged 49/75 healthy M18K, 24/40 HF no-mold and 52/57 HF green mold.

### 8.2 Supervised v3, locked run (FR "Verdict"; TH §7.7 Table 21)
| Test | AUC | Recall | False alarm | Verdict |
|---|---|---|---|---|
| Same site (D-ZEN) | 1.000 [1.000, 1.000] | 1.000 [0.994, 1.000] | 0.066 [0.033, 0.115] | Pass on point values; upper false-alarm bound is above 0.10 |
| New site (D-MEND) | 0.625 [0.548, 0.699] | 0.852 [0.778, 0.908] | 0.820 [0.725, 0.894] | **FAIL** |
| Trained on Mendeley too | 0.893 [0.843, 0.937] | 0.711 [0.624, 0.788] | 0.090 [0.040, 0.169] | **FAIL** (recall) |
| D-HF | | | all 5 healthy clusters flagged | Inconclusive |
| D-M18K healthy | | | 95.6 % of photos, 3/3 blocks | **FAIL** |

Per-class recall on D-ZEN: bacterial blotch 0.970, cobweb 0.964, dry bubble 0.907, wet bubble 0.978. The recall on the new site is high only because nearly everything alarms. **Overall: NOT PASSED.** Never show the 1.000 without the failure beside it (FR). The old colour check returned "cannot judge" on all 942 D-ZEN test photos, and flagged about 89 % of both healthy and mold Mendeley photos.

### 8.3 Healthy-only detector (RES; POC §1)
| Test | AUC | Recall | False alarm | Verdict |
|---|---|---|---|---|
| D-ZEN, all healthy photos | 0.999 [0.998, 1.000] | 650/652 = 0.997 [0.989, 1.000] | 6/167 = 0.036 [0.013, 0.077] | **PASS** |
| D-ZEN, 20 healthy photos (mean of 5 seeds) | 0.996 (lowest seed 0.995) | 0.986 | 0.053 | 20 was enough (smallest tested) |
| D-ZEN, 50 | 0.997 | 0.990 | 0.057 | |
| D-MEND, all | 0.782 [0.717, 0.843] | 24/128 = 0.188 [0.124, 0.266] | 4/89 = 0.045 [0.012, 0.111] | **FAIL** |
| D-MEND, 20 / 50 | 0.646 / 0.713 | 0.119 / 0.192 | 0.061 / 0.052 | fail |
| D-HF, all | 0.35 [0.00, 0.75] | 0/4 | 0/5 | **INCONCLUSIVE** (too few clusters) |
| D-M18K healthy, all | n/a | n/a | 35/45 = 78 % of photos, 2/3 blocks (range 62–84 %) | the 15 % line is **not met** (not a gate) |

**Both controls** (RES; POC §1):

| Control | AUC | Recall | False alarm |
|---|---|---|---|
| C1: Zenodo memory scored on Mendeley | 0.426 [0.351, 0.504] (no better than chance) | 0/128 | 1/89 |
| C2: Mendeley memory scored on Zenodo | 0.816 [0.785, 0.844] | 431/652 = 0.661 [0.623, 0.697] | 14/167 = 0.084 [0.047, 0.137] |

In C2 bacterial-blotch recall was 36/167 = 0.216. The predicted outcomes of the controls were written after a validation dry run had been seen, so they are not independent foresight (POC §1).

**Thinking:** allowed statement: on one controlled cabin set, 20 healthy photos of the same site were enough; the recipe failed on the other usable set, so it is not general (POC §2–3; ML-HANDOFF §5–6).

---

## Chapter 9. Limits and what is not tested

**Plain English:** Nothing here shows that the box grows mushrooms or that the camera finds mold in it.

(TH §10.3, §11; POC §3; `20-iot/INDEX.md`, `21-farmer-ui/INDEX.md`; `17-defence/QA.md`)

- No image from the box or its camera was ever scored.
- The control loop was never closed with loads; no multi-hour run; the cooler was never powered.
- The host software, server and new sketch never ran on the hardware.
- Healthy-only test: not blind; timestamps self-asserted and not externally anchored; no drift test; not on mushroom beds.
- D-HF labels are AI-made; D-M18K "healthy" is assumed.
- Near-perfect same-site scores may come from the cabin, light or session.
- Cobweb on beds and the growth-rate logic on a real time series: untested.
- Current build not costed; sensors not calibrated.
- Phone screen not tried on real phones; Arabic not reviewed.
- Public web page has no sign-in (`20-iot/DEPLOY.md`).
- University items in the thesis are still `[TO FILL]` (`16-thesis/INDEX.md` says 19 markers; `THESIS-v3.md` has 18 lines containing one).

**Status:** this chapter applies to everything above.

---

## Chapter 10. Next steps

**Plain English:** Close the control loop safely, fix the known firmware faults, then measure on the real box.

Priority order from TH §11.2 (all [DESIGN]):
1. Close the loop on the bench.
2. Decide the design baseline (brief or current), heater, drip tray, and cost it.
3. Apply firmware proposals 01, 02, 08, 04; add a float switch and hot-side fan monitoring.
4. Calibrate the sensors.
5. Collect box images labelled by people, score the frozen detectors once, then decide R6.
6. Read-only Wi-Fi after six bench tests.
7. Run a full 17-day cycle.

Also: the demo planned for 22 Dec (TH §5, §7.9). Keep the real board disconnected from the server until the firmware safety faults are patched (recorded in project notes; `18-firmware-sim/REPORT.md` lists the faults).

**Contradiction:** step 5 (box images) conflicts with FR and POC, which record the 18 Dec decision that no real chamber will ever be tested. The owner must choose which the walkthrough says. RANKING §3's collection protocol is a proposal that was not carried out.

**Dead ends:** none yet.

---

## Contradictions between files

`result.json` agrees with the thesis on every mold number checked (rounding only).

| # | Conflict | Files | Use in walkthrough |
|---|---|---|---|
| 1 | Firmware patches "never compiled" vs compiled and simulated | TH §6.2, §9.1, §11.1; `09-firmware-review/README.md` vs `18-firmware-sim/REPORT.md` | "compiled and simulated, not loaded on the board" |
| 2 | Thesis: Wi-Fi not implemented, read-only design with no remote commands; `20-iot` has a server with commands and a public demo | TH §8.2 vs `20-iot/INDEX.md`, `API.md` | say both: written and demoed, not on the box |
| 3 | Screen "good" RH 85–95 vs target 85–90 | `21-farmer-ui/INDEX.md` vs TH Table 1 | quote target 85–90; fix is a code change |
| 4 | Mendeley species "not stated" vs "other species" | TH §7.3 vs FR, POC | "a different setting and camera; species not stated" |
| 5 | C2 weak class: "bacterial-blotch" vs "blue-blotch" recall 0.22 | TH §7.8 and RES vs POC §1 | bacterial blotch |
| 6 | Box images as future work vs no real chamber ever | TH §11.2 vs FR, POC | owner decides |
| 7 | Who did what: thesis gives hardware to the partner; team file says no file assigns work | TH §1.4 vs `team.md` | do not assign tasks to people |
| 8 | Hosting address: `chamber.oradion.tech`, `oradion.tech/finalyearproj`, `oradion.tech/chamber` | `20-iot/INDEX.md`, `21-farmer-ui/INDEX.md`, `20-iot/DEPLOY.md` | `oradion.tech/chamber` (latest DEPLOY entry) |
| 9 | Hardware details (probe type, pulse, diode, buck, camera count) | TH Appendix B | follow the firmware; mark as open |
| 10 | "v2.2 caught 3.5 % of mold photos" is green mold only; all mold 8.1 % | `15-mold-v3/INDEX.md` vs REG §A | give both |
| 11 | Mendeley "incomplete, unusable" vs used | REG §C, §E vs FR | used |
| 12 | Thesis page count 74 vs 75 | `16-thesis/INDEX.md` vs `FINAL-CHECK.md` | do not quote |
| 13 | `16-thesis/figures/fig02` (schematic) is marked "Not yet built or tested" (Rev A, 11 Dec) and shows 2 s pump pulses; later bench tests exist and the code uses 5 s | the figure vs TH Table 24, Table 8 | caption it as the 11 Dec drawing |

---

## Figures for the web page

### `16-thesis/figures`

| File | Use | Restriction |
|---|---|---|
| fig02-control-schematic | Only with consent | **Partner's schematic: consent pending** (`16-thesis/INDEX.md`, `TODO-MARVEN.md`). Stale notes (contradiction 13) |
| fig03-cooling-capacity | Only with consent | **Partner's thermal graph: consent pending.** Label "calculated, not measured" |
| fig05-co2-test | Only with consent | **Partner's test graph: consent pending.** Bench, 10 Dec |
| fig06-humidity-test | Only with consent | **Partner's test graph: consent pending.** Bench, 10 Dec; gaps are unlogged periods |
| fig08-hf-rule-overlay | Possible | Contains third-party dataset photos (HF, Apache-2.0): attribute; labels AI-made |
| fig12-viewer | Yes, labelled | Must say fake image stream |
| fig13-datalog-synthetic | Yes, labelled | Must say "synthetic, not a real run" |
| fig01, 04, 07, 09, 10, 11 | Do not use | Superseded by v3 figures |

### `16-thesis/v3-work/figures` (described as own charts and diagrams in `CAPTIONS.md`, no dataset photos; not opened to confirm)

| File | Note to put in the caption |
|---|---|
| v3_01_architecture | Older than `20-iot`; status of the web part is out of date |
| v3_02_control_bands | Thresholds from the partner's firmware |
| v3_03_control_state_machine | Logic, not a measured run |
| v3_04_detector_pipeline | v2 design; does not show the watering pause |
| v3_05_poc_protocol_flow | |
| v3_06_photocheck_rates | Small samples |
| v3_07_poc_auc_vs_n | Axis is zoomed |
| v3_08_poc_score_histograms, v3_09_poc_roc | Public data only |
| v3_10_results_summary | v2.2 row is not head-to-head with the others |
| v3_11_recall_false_alarm | Public data only |

Dataset credit: charts drawn from D-ZEN and D-MEND numbers should cite the sets (CC BY 4.0). Numbers from M18K may be shown; **M18K photos or heat maps made from them must never be shown or shared.** `21-farmer-ui/screenshots` can be used if labelled as demo (made-up) data.

The consent for the four partner figures also applies to redrawing their content closely; if consent is refused, the thesis plan is to delete them (`16-thesis/TODO-MARVEN.md` item 5).
