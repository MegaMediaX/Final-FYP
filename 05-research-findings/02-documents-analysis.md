# Documents analysis: Agaricus mushroom farm FYP

Scope: handoff/status/plan/software/hardware (the five top-level copies are byte-identical to those in extracted/Fyp-balamand), the 4 Dec design brief, summary/rebuild plan, both Claude reviews, 4 Dec pin record, camerascode/README, Claude_Wiring_Test/README, and the thermal study DOCX. Sensor-part reports (PDF/DOCX), code and images were not read. Nothing was run or modified. Paths below are relative to `00-inbox-raw/extracted/Fyp-balamand/` unless noted.

## 1. What the project is

- **Goal:** fully automated *Agaricus bisporus* farm in an 80 L clear PP box (680x465x360 mm) for a graded course project. Harvest is manual, everything else automated. One ~17-day cycle on pre-colonized compost (Ameer_Design_Brief_2026-12-04.md).
- **Requirements (brief, 4 Dec):** hard cap $400 (donated), marks partly on budget and energy efficiency, every component needs a justification; offline (urban Lebanon, unreliable power); RGB-only grid-cell mold detection on a laptop (grayscale banned, no CNN); RH must read to 95 %.
- **Requirements (current, status.md / plan.md, 16 Dec):** chamber 18-25 C, RH 85-90 %, CO2 below 1000 ppm, offline, Wi-Fi reporting to the farmer, $400 cap (status.md). Wi-Fi reporting is step 7, not started.
- **Architecture (current, plan.md "Settled design", hardware.md):** two ESP32 boards.
  - Sensor board (NodeMCU-32S): DHT22, 2x DS18B20, 2 soil probes, MH-Z14A (UART, ABC off), 4 of 8 relay channels (humidifier GPIO18, fans GPIO19, pump GPIO23, cooler GPIO25), Wi-Fi.
  - Camera board (NodeMCU-32S): 2x ESP32-CAM over wired UART plus DS3231. Camera board is OFF in the current build (hardware.md).
  - Laptop: mold detection (grid cells, RGB comparison, logging).
  - Cooling: 4x TEC1-12705 Peltier plate (240 W kit) with cold-side 12 V fan, 5 cm XPS outside the box, 30 A automotive relay, 20 A fuse (plan.md, Claude thermal study).
- **Key design choices:** controller keeps running if laptop dies (brief); relays active-high, loads on NO contacts, relays off at boot (brief, plan.md); fuse per load, flyback diodes, common ground (handoff.md); one-step-at-a-time bench testing with a report/schematic/photos/graph package per part (handoff.md); control thresholds in software.md (cooler ON above 24 C / OFF at 21 C, humidifier ON below 85 %, fans CO2 above 1000 ppm, pump soil below 60 % with 10 min lockout).
- **Thermal study (thermal_study/cooling system thermal study report.docx, 10 Dec):** at 35 C outside, the kit as delivered only covers 18-25 C with 5 cm XPS and a small margin; with a cold-side fan and at least 2 cm XPS it has about 2x margin. Expected current 14-16 A at 12 V (estimate, not measured). Study has no heater and says winter nights below 18 C cannot be handled.

## 2. People and roles

What the files say:
- **Ameer: owner** (handoff.md, status.md). Sets the rules (18-25 C, do not compile/upload/touch boards unless Ameer asks, one hardware step at a time, per-part package format). Plan step order "agreed with Ameer on 11 Dec" (plan.md). Ameer's own words are the 4 Dec brief.
- **megamediax: "the partner"** the handoff is addressed to (handoff.md, status.md). Related repo owner per INDEX.md is MegaMediaX (../../INDEX.md, outside the project files).
- **Claude (AI)** wrote the reviews, the wiring test sketches and apparently the status/plan files and reports; Claude_REVIEW.md addresses an earlier AI handover to "Hasan" (unclear who Hasan is; possibly Ameer's other name or a third person).
- The thermal study uses "the team" and "your question" without naming anyone.

What the files do NOT say: no assignment of hardware, software, report, camera or thermal work to any named teammate; no role for megamediax beyond "partner"; no supervisor name (the brief only says "ask my supervisor"); no team size. Handoff says "send questions through the project thread" and gives no contact. Who is "Marven" does not appear in any project file (only in INDEX.md).

## 3. Timeline and deadline

- **Deadline: never given.** Brief open item 1 ("never given"), reviews and summary repeat it, handoff.md still lists it as undecided on 16 Dec. It decides whether the cooler is needed.
- 4 Dec 2026: design brief, both reviews, pin record, summary/rebuild plan.
- 7 Dec: camerascode tested (camerascode/README.md); Claude_Wiring_Test sketches written (not compiled or run in that session; software.md later says compiled on PC, not run on hardware).
- 10 Dec: thermal study (calculation only).
- 11 Dec: relay board click test passed; step order agreed with Ameer; automatic_control_code uploaded.
- 15 Dec: pump test passed, code updated (5 s pulse).
- 16 Dec: status/plan/software/hardware/handoff last updated; new 5 V buck set to 5.00 V; sensor board running AUTO on USB. One ERR on DS18B20 (loose wire).
- Brief says cycle is ~17 days, so a full cycle plus build is a real scheduling risk against an unknown deadline.

## 4. Decided vs open vs conflicting

**Decided (explicitly settled, plan.md "do not reopen without a real flaw"):** two ESP32 boards; 18-25 C, RH 85-90 %, CO2 under 1000 ppm; Peltier cooler with fan and 5 cm XPS; one ESP32-CAM in a light-tight lid box with RGB grid mold detection; 8-channel active-high relay board with 4 used. Also tested/kept: DHT22 over DHT11, UART CO2 with ABC off, 2 soil probes pulsed on GPIO26.

**Open (status.md issues, handoff.md):** camera protocol (CAPTURE/CAPTURE_OK vs PING/PONG, and the earlier SNAP/PING); pump flyback diode (1N5819 vs 1N4007); project deadline; 12 V supply label/rating (sets fuses); lid fogging test and lens hole; battery runtime and charger-to-supply path; fail-safes (boot, sensor ERR, Wi-Fi loss); humidifier current and diode; mold detection software; Wi-Fi reporting; `H0` command meaning (software.md).

**Conflicts between documents:**
| Topic | 4 Dec brief | 4 Dec pin record | Later (10-16 Dec) |
|---|---|---|---|
| Architecture | One ESP32 + one wifi ESP32-CAM, laptop server, "second camera" rejected | Two NodeMCUs, wired UART, "Wi-Fi is not used" | Two ESP32 boards (settled); wired camera link; Wi-Fi only for farmer reporting. Design review item 10 left the choice to Ameer; plan.md declares it settled without recording the decision. |
| Cooling | Peltier explicitly REJECTED (dew point, COP, current), heater PTC chosen | Peltier postponed | Peltier is the cooler; no heater anywhere in hardware.md/thermal study. Brief's growth targets (24-25 C case run, 16-18 C pinning, 16-22 C fruiting) differ from the single 18-25 C range. |
| Cameras | one camera, wide-angle | two cameras | plan.md: one camera on the lid; hardware.md: two ESP32-CAM; camera board off |
| Air sensor | DHT22 or SHT31 x2 | DHT11 x2 | one DHT22 |
| Humidifier | 5 V atomizer disc in the 10 L partitioned reservoir, float switch | "USB humidifier" unidentified | USB float-type humidifier; no reservoir partition, float switch, heater, LEDs, override button, or DS3231 on sensor board in hardware.md |
| DS3231 | brief/review: move to controller | on camera board | still on camera board (hardware.md) |
| Pump | RobotPiShop $4.99, 1 m head | SHX-150 | SHX-150 type (adopted per review) |
| Power | 12 V 20 A SMPS + battery + XL4016 buck | S-100-5 5 V for cameras | review says S-100-5 has no role; hardware.md still lists S-100-5 for cameras; a 12 V supply of at least 25 A needed for cooler |
| Fans | duty-cycle bursts; 2x 80 mm | n/a | thresholds in software.md are continuous-type (on above 1000 ppm); plan.md says move to CO2 bursts later |
| Budget | $400 tracked in brief (~$266-316) | n/a | $400 repeated in status.md; the Peltier kit ($69) and 25 A supply not re-costed; no budget file seen |

## 5. Review flaws and closure

From Claude_Design_Review.md (4 Dec) as carried into plan.md "Design flaws still to close". None is marked closed in any file.
| Flaw | State |
|---|---|
| Power path: charger/battery vs SMPS, use silicon diode, verify ~0 A | Open (plan.md; status issue 6) |
| Battery runtime ~42 Wh usable; mains-loss detect, shed loads | Open |
| Fans continuous during pinning dry the air; use CO2 bursts | Open (software.md says will change) |
| Atomizer needs floating holder, mist to outlet at low water | Open |
| Foam over lid: lens hole, lid clarity, acrylic window | Open (status issue 5) |
| Minor: PTC standoffs, slow-blow heater fuse, DS3231 coin-cell diode, casing start time in NVS | Not mentioned later; PTC/heater dropped, others unaddressed |
| Pin record conflicts (DHT11, CO2 PWM, soil, relays, pump, ...) | Closed by hardware.md "Differences" table for DHT22, soil, CO2, relays, pump; camera/DS3231/S-100-5 items remain |
| Camera protocol clash (Claude_REVIEW.md) | Open (status issue 1) |
| Unbuilt per brief: grid detection, GPIO map, two-mode control, fail-safes, test checklist | GPIO map done; fail-safes and detection open; two-mode control not implemented (single threshold set) |
| Rebuilt BOM (HTML/XLSX outdated) | No BOM in files; hardware.md "Parts list (working)" is the nearest |

## 6. Unclear or contradictory within the handoff files

- software.md command table lists `H0` as both "humidifier off" and "manual mode"; the note says the sketch is the source of truth. Risk: sending `H0` while the pump is running may change mode, not stop the humidifier. Needs the sketch read (not done here).
- status.md says relay board "left in manual mode, all off" (11 Dec) but 16 Dec output shows AUTO with humidifier relay ON though the humidifier is not wired.
- Fans: "intake and exhaust both on CH2" while the thermal study and brief describe CO2 fans on separate openings; hardware.md has one relay for two fans with a 2 A fuse (plan expects 0.21 A each, fine).
- handoff.md says folder `archive_superseded/`, `scripts/pump/`, camerascode `docs/` exist; some of these were not in the first 100 listed files, so presence is unverified.
- hardware.md "Mains supply feeds ... S-100-5 at 5 V for the cameras" while status says "no Arduino Mega" and camera board is off; camera power path unconfirmed.
- Sample output on 16 Dec: t1 14.0, air 14.9, soil2=0 (probe 2 reading 0 vs probe 1 at 11); room is below the 18 C range. Probe 2 behaviour is not explained.
- plan.md says cooler pass test is "Reach 18 C from 25 C" while the thermal study warns of overcooling and relies on the 21 C OFF threshold; consistent only if control works.
- Handoff says do not compile or touch boards unless Ameer asks, yet software.md reports a running sensor board and compiled wiring tests (done by earlier sessions or Ameer).
- Wiring test sketches follow the 4 Dec record (DHT11 x2, PWM CO2, PING/PONG) so they are out of date versus the tested build.

## Evidence list

- handoff.md: rules, safety, undecided items, roles (owner/partner).
- status.md: summary, done/in progress, open issues 1-6, dates.
- plan.md: settled design, steps 1-8, flaws, risks.
- software.md: code table, serial commands, thresholds, `H0` ambiguity.
- hardware.md: boards, pins, relays/fuses, power, diffs from 4 Dec.
- Ameer_Design_Brief_2026-12-04.md: requirements, decided/rejected items, deadline "never given".
- 00_Summary_and_Rebuild_Plan.md: decisions waiting on Ameer, 7-stage rebuild.
- Claude_Design_Review.md: flaws 1-6, pin-record conflicts, open items.
- Claude_REVIEW.md: old handover to "Hasan", camera protocol conflict.
- FYP_Components_and_Connection_Pins_as_received.txt: 4 Dec build, "Wi-Fi is not used".
- camerascode/README.md (7 Dec) and Claude_Wiring_Test/README.md: camera status, tests not run.
- thermal_study/cooling system thermal study report.docx: cooling sizing, insulation, verification tests still to do.
- ../../INDEX.md (outside project files): repo and ownership context only.
