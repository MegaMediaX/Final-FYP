# DRAFT - Design decision record: 4 Dec brief versus the current build

**STATUS: DRAFT for Marven, Ameer and the team to complete. Every [UNKNOWN] cell is a fact that no project file records. The helper has not guessed who did or decided anything.**

Written 2026-12-18 in response to examiner issue H6 (`12-academic-review/review.md`: "Project scope, ownership and design baseline are unresolved"). Sources: `01-project-overview/overview.md`, `02-team-and-roles/team.md`, `04-remaining-work/remaining.md`, `05-research-findings/02-documents-analysis.md` (sections 1-6), `05-research-findings/03-code-analysis.md`, `05-research-findings/04-reports-analysis.md`. Only the received files in `00-inbox-raw/` were the ground for those summaries; the helper did not re-read the raw inbox.

---

## 1. Decision to be recorded

Which system design is the project's design, since when, who decided, and why.

## 2. Facts known (from the files)

| Topic | 4 Dec brief (Ameer, `Ameer_Design_Brief_2026-12-04.md`) | 4 Dec pin record | 10-16 Dec files (status.md, plan.md, hardware.md, software.md, thermal study) |
|---|---|---|---|
| Controllers | One ESP32 plus one Wi-Fi ESP32-CAM; laptop is the server; a "second camera" was rejected | Two NodeMCU boards, wired UART, "Wi-Fi is not used" | Two ESP32 boards "settled"; wired camera link; Wi-Fi only for farmer reporting (step 7, not started) |
| Temperature actuator | PTC heater chosen; Peltier explicitly REJECTED (dew point, COP, current) | Peltier postponed | Four TEC1-12705 Peltier modules as cooler, 30 A relay, 20 A fuse; no heater anywhere; winter nights below 18 C cannot be handled (thermal study) |
| Temperature targets | 24-25 C case run, 16-18 C pinning, 16-22 C fruiting | n/a | One range, 18-25 C |
| Cameras | One camera, wide angle | Two cameras | plan.md: one on the lid; hardware.md: two ESP32-CAM; camera board OFF in the current build |
| Air sensor | DHT22 or SHT31 x2 | DHT11 x2 | One DHT22 (DHT11 dropped) |
| Humidifier | 5 V atomizer disc in a partitioned 10 L reservoir, float switch | "USB humidifier" unidentified | USB float-type ultrasonic humidifier on relay CH1; no partitioned reservoir |
| Power | 12 V 20 A SMPS plus battery plus XL4016 buck | S-100-5 5 V for cameras | 12 V supply of at least 25 A needed for the cooler; label/rating not recorded; S-100-5 still listed for the cameras |
| Fans | Duty-cycle bursts; 2 x 80 mm | n/a | CO2-triggered continuous (burst mode still to do); two fans on one relay channel |
| Pump | RobotPiShop (USD 4.99, 1 m head) | SHX-150 | SHX-150 type, relay CH3, 5 s pulse, 10 min lockout |
| Budget | USD 400 cap, about USD 266-316 tracked | n/a | USD 400 repeated; Peltier kit (about USD 69) and 25 A supply not re-costed; no budget file |
| Deadline | "Never given" | | Still not given on 16 Dec (it decides whether the cooler is needed) |

Facts that no file contradicts:
- Owner: Ameer; repo `Fyp-balamand` is his. The step order was "agreed with Ameer on 11 Dec" (plan.md).
- Hard rules from Ameer: 18-25 C; do not compile, upload or touch any board unless he asks; one hardware step at a time; a test package per part (code, schematic, report PDF and DOCX, photos, graphs).
- plan.md calls the two-board design "settled; do not reopen without a real flaw". That sentence is the only record of the choice. Ameer's design review (item 10, 4 Dec) left the choice to him.
- The thermal study (10 Dec) is calculation only; all its verification tests are open.

## 3. Options (as the helper reads the files; none is a recommendation)

| Option | What it means | Supported by | Cost of choosing it |
|---|---|---|---|
| A. Current build is the design | Two ESP32 boards, relay board, Peltier cooler with cold-side fan and 5 cm XPS, no heater, camera board OFF until needed | plan.md "settled", hardware.md, all bench tests of 10-15 Dec, thermal study | The report must justify reversing the brief's rejection of Peltier (dew point, COP, current); requirements chapter uses 18-25 C; condensation on cold fins and no heater are open risks |
| B. The 4 Dec brief is the design | One ESP32 plus Wi-Fi camera, PTC heater, no Peltier, laptop server | The brief is the owner's own words | Nearly all bench work, schematics and the thermal study would be out of scope; no PTC or single-ESP32 tests exist |
| C. Hybrid / staged | Brief as the target, current build as an interim prototype | Nothing in the files | Needs an explicit statement of scope for the marked report |

## 4. What is not recorded anywhere (blank in the files)

1. Who decided the switch from the brief to the current build, when, and for what reason.
2. Whether Ameer approved it in writing. plan.md says the order was agreed on 11 Dec; it does not say the Peltier choice was.
3. Why Peltier was chosen after being rejected on 4 Dec (cost? parts on hand? donation?).
4. Which design the graded proposal described, and whether the supervisor knows of the change.
5. Whether one camera or two is the build (plan.md versus hardware.md).
6. The project deadline, the supervisor's name, the team size.
7. Who did hardware, software, report, camera, thermal work.
8. The 12 V supply rating (label photo is an open item).

## 5. Questions for Ameer and the team

Design
1. Which design is the project's design: A, B or C (section 3)? Who decided, on what date, and what was the reason? [UNKNOWN]
2. Was the Peltier choice a team decision or Ameer's? Why was it adopted after the 4 Dec rejection? [UNKNOWN]
3. Are the graded temperature targets the single 18-25 C range or the brief's stage targets (24-25, 16-18, 16-22 C)? [UNKNOWN]
4. One camera on the lid or two? Is the camera board in the final build? [UNKNOWN]
5. Is the budget cap still USD 400 and where is the current cost table (Peltier kit, 25 A supply)? [UNKNOWN]
6. What is the deadline, and who is the supervisor? [UNKNOWN]

Camera protocol (examiner H6 asks for one)
7. Which protocol is final: CAPTURE/CAPTURE_OK, PING/PONG, or the older SNAP/PING? Static read: `camerascode_camera.ino` answers both CAPTURE and PING; the controller sends CAPTURE only; the wiring-test camera sketch answers PING only; the wiring-test controller sends PING only. [UNKNOWN: Ameer]
8. Can the stale sensor-board wiring-test sketches (DHT11 on GPIO27/32, CO2 PWM on GPIO36) be retired or updated? [UNKNOWN: Ameer]

Soil probe
9. Which probe type is installed: resistive fork with LM393 (the 10 Dec reports and schematics) or capacitive (hardware.md "Parts list")? Which calibration applies (cup of water: dry 4095, wet 1331 and 1734)? Has it been recalibrated in compost? [UNKNOWN: Ameer]

Pump circuit
10. Flyback diode on the pump: 1N4007 or 1N5819? [UNKNOWN: Ameer] (The pump report listed 1N5819 as next step; status/hardware later say 1N4007.)
11. Pump pulse: 2 s (automatic-control schematic) or 5 s (code, `PUMP_PULSE_MS = 5000`)? [UNKNOWN: Ameer; the code says 5 s]
12. Buck converter output: 5.1 V (schematic) or 5.00 V (status.md, 16 Dec)? Is the pump on the buck now (status says so, no test report exists)? Is the 2 A fuse fitted? [UNKNOWN: Ameer]

Process
13. Who is "Hasan" (named in an earlier handover, `Claude_REVIEW.md`)? [UNKNOWN]
14. Which parts of the files were produced with AI help on Ameer's side? (needed for the AI statement) [UNKNOWN: Ameer]

## 6. Role table (do not fill by guessing)

The files name only Ameer (owner, brief author) and megamediax ("partner", the receiver of the handoff; related to Marven's side per the project index). No file assigns work. Leave [UNKNOWN] until the people concerned confirm.

| Area | Person responsible | Evidence | Confirmed by |
|---|---|---|---|
| Overall owner, brief, firmware repo | Ameer | handoff.md, status.md | [UNKNOWN: team to confirm] |
| Sensor-board hardware (wiring, sensors) | [UNKNOWN] | no file | [UNKNOWN] |
| Relay, pump and actuator wiring and tests | [UNKNOWN] | the 10-15 Dec reports have no author | [UNKNOWN] |
| Firmware (`automatic_control_code.ino`, camera sketches) | [UNKNOWN; Ameer owns the repo] | file headers mention a Claude session | [UNKNOWN] |
| Cooling / thermal study | [UNKNOWN] | study says "the team"; DOCX metadata is the python-docx default (2013) | [UNKNOWN] |
| Camera board and capture scripts | [UNKNOWN] | camerascode README (7 Dec) | [UNKNOWN] |
| Mold-detection software and evaluation | AI helpers under Marven's session, 16-18 Dec (per `07-mold-detection/INDEX.md`) | helper register | [MARVEN TO CONFIRM: your own part] |
| Data-logging parser, Wi-Fi design (WP3, WP5) | AI helpers under Marven's session (per INDEX) | `10-data-logging/`, `11-wifi-design/` | [MARVEN TO CONFIRM] |
| Report writing | [UNKNOWN: who writes which chapter] | none | [UNKNOWN] |
| Supervisor | [UNKNOWN] | none | [UNKNOWN] |
| Budget / purchasing | [UNKNOWN] | none | [UNKNOWN] |

## 7. How to close this record

1. Ask Ameer questions 1-12 in one message (Marven sends; nothing is sent by the helper).
2. Write the answers into section 2 as dated facts with the source (message, meeting).
3. Choose A, B or C and write one paragraph of rationale with the date and who agreed.
4. Update `report-skeleton.md` Chapters 3 and 4 and `HANDOFF-AMEER.md` to match.
5. Keep this file as an appendix of the report.

Decision: [TO BE FILLED]   Date: [TO BE FILLED]   Agreed by: [TO BE FILLED]
