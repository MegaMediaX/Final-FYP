# FYP handoff: automated Agaricus mushroom farm (19 Dec 2026)

University of Balamand FYP. An automated *Agaricus bisporus* (button mushroom) farm in an 80 L clear plastic box, under a $400 cap. Targets: 18-25 °C, 85-90 % RH, CO2 below 1000 ppm, battery backup, Wi-Fi reporting.

This file replaces the 17 Dec handoff set (`status.md`, `plan.md`, `hardware.md`, `software.md`, `handoff.md`). Those are kept in `original_handoff_17dec/` and `claude_output/handoff_updates/` for history only. Where they differ from this file, this file wins.

---

## 1. Read this first

**Where things stand (19 Dec):** every part has been tested on its own, except the cooler in automatic mode and the 12 V pump re-test. Nothing has yet run in automatic mode as a whole system. Fuses and capacitors are still **not fitted**. The Blynk IoT code is written and compiles, but it isn't uploaded.

**Board state right now:**
- **Sensor board:** still runs the water level **calibration sketch**, with all relays held OFF. The main control code must be uploaded again before any automatic run.
- **Camera board:** runs controller v2.1 (schedule, CH7 light). The schedule is OFF (AUTO OFF, saved in flash).
- **Both ESP32-CAMs:** run camera firmware v2 with the colour lock and AEC 120.

**Safety rules that still apply:**
1. No unattended cooler run until the fuses are fitted (list in section 5).
2. TEC (Peltier) return wires must be short and 2.5 mm² or thicker, on screw terminals, with no breadboard or twisted joints. On 16 Dec a thin common negative burned twice.
3. Never power an ESP32 from USB and VIN at the same time.
4. Switch the 12 V off before any wiring change. Close the Arduino Serial Monitor before any upload, because COM5 is busy otherwise.
5. Wire the float switch straight to the pins (soldered or screw terminal). A breadboard joint caused all the failed water level tests on 17-18 Dec.

---

## 2. Status by part

| Part | Channel / pin | State | Evidence |
|---|---|---|---|
| DHT22 (air T, RH) | GPIO27 | Passed | humidity sensor report (PC) |
| DS18B20 x2 | GPIO33, 4.7 kΩ pull-up from GPIO33 to 3V3 | Passed | temperature report (PC) |
| Soil probes x2 (resistive fork + LM393, not capacitive) | AO GPIO34/35, VCC pulsed GPIO26 | Passed (wet 1331/1734, dry 4095) | soil moisture report (PC) |
| MH-Z14A CO2 | UART GPIO16/17, ABC off | Passed (about 660 ppm indoors) | co2 sensor report (PC) |
| Relay board, 8 ch | CH1-CH7 used | Passed | relay report (PC) |
| Humidifier | CH1, GPIO18, 5 V | Manual test passed 17 Dec (H1/H0, 10 s and 60 s) | humidifier report |
| Chamber fans (intake + exhaust) | CH2, GPIO19, 12 V | Manual test passed 17 Dec (60 s, CO2 fell 910 to 797 ppm) | fans report + graph |
| Pump | CH3, GPIO23, now **12 V** | Passed at 5 V on 15 Dec. **12 V re-test pending** | pump report (PC), water tank report |
| Cooler hot-side fans (4) | CH4, GPIO25, 12 V | Wired | cooler report |
| TEC half 1 / half 2 | CH5 GPIO13 / CH6 GPIO14, 12 V | Short manual runs passed 16 Dec. **Automatic test pending** | cooler report |
| LED light strips (2, for photos) | CH7, IN7 from camera-board GPIO27, 12 V | Passed 17 Dec | camera report |
| Float water level switch | GPIO36 (SVP), 560 Ω to GND | Passed 18 Dec (down 4095, up 0). **Re-test after float flip pending** | water level report |
| Camera 1 / Camera 2 (ESP32-CAM) | Camera board GPIO16/17 and GPIO25/26 | Both pass PING/CAP, reflashed, calibrated on white paper 18 Dec | camera report |
| Mushroom colour check (laptop) | mushroom_status.py | Works on white paper. **Not yet tested on real mushrooms** | camera report |
| Blynk IoT, both boards | Wi-Fi | Written, compiles, **not uploaded**. Waiting for the Blynk account and tokens | iot/README.md |
| Water tank | Acrylic, 15 L design | Built, fill test held | water tank report |
| Physical build | Base board, electric box | Built | physical design report |
| Battery backup | Parallel pack | **Not wired yet**. Design given 18 Dec | cooler report (power path) |

---

## 3. Physical build (as built, 18 Dec)

- **Chamber:** clear plastic storage box, 80 L (680 x 465 x 360 mm).
- **Base board:** wood, 76 cm long x 62 cm wide, covered with green carpet, stiffened underneath with a double-H wooden frame. The chamber and the electric box are fixed on it, and the batteries sit beside the electric box.
- **Electric box contents:** the 12 V power supply (moved inside on 18 Dec, so leave vent holes), 2 ESP32 (NodeMCU-32S), 1 buck converter, 1 breadboard and the relay board.
- **Relay COM jumpers:** one daisy chain fed from 12 V (pump CH3, cooler fans CH4, TEC CH5/CH6, LEDs CH7) and a separate chain fed from 5 V. The loads are electrically in parallel. The first 12 V link carries about 15 A, so it must be thick wire with a fuse on the feed. A separate feed for CH5/CH6 is better. *Open: the user hasn't yet confirmed which channels are on the 5 V chain (expected CH1 humidifier, and CH2 if the fans are on 5 V, but the fans are 12 V).*
- **Chamber fans:** holes drilled in the two **wide** walls, facing each other.
- **Cooler:** Peltier kit fitted through the chamber **roof**, sealed with silicone. It has **4 fans, all on the hot side** (kit as delivered). Don't describe any cold-side fan in the reports. The thermal study says 5 cm XPS insulation is needed to hold 18-25 °C on a 35 °C day.
- **Water tank:** 2 mm acrylic, 38 x 16 x 27.5 cm outside (37.6 x 15.6 x 27.3 cm inside), joints hot glue plus silicone. 15 L design capacity, which is 25.6 cm depth (the full rim is 16.0 L). Stress analysis: long wall 14.5 MPa, a safety factor of 4.8 against 70 MPa. The team fill test held with no leak. Check the walls once a week.
- **Pump and watering:** pump in the middle of the tank's wide side facing the mushrooms. It feeds a tube that is capped at the end and drilled with small holes, so it works like a sprinkler.
- **Sensor placement:** soil probes 45 cm apart, about 11-12 cm from each short end, on the bed centre line. The DHT22 is mid-height on a side wall. The CO2 sensor is on the same wall below it, 5-10 cm above the bed and at least 10 cm lower than the DHT22. The float switches about 3 mm above its bottom stop (dead zone).
- **Cameras:** one on each opposite wall, facing each other (documented as the short end walls). The final mounting isn't done.
- **Common ground:** supply V−, buck IN− and OUT−, both ESP32s, all sensors, cameras and the relay board share one ground (confirmed by the user 18 Dec). Heavy returns (TEC, fans) go to V− on thick wire, not through the breadboard strip. The battery − joins the same ground.
- **No heating (design decision, 18 Dec):** the TEC stays cooling-only, because the enclosure is plastic and could melt. Low temperature raises an alert only. The cooler report has a "Heating capability (future work)" section that explains polarity reversal.

---

## 4. Wiring and pins

### Sensor board (NodeMCU-32S)

| GPIO | Use |
|---|---|
| 27 | DHT22 data (VCC 3V3, module has its own pull-up) |
| 33 | DS18B20 bus, both probes. 4.7 kΩ from GPIO33 to 3V3 |
| 34 / 35 | Soil probe 1 / 2 AO |
| 26 | Soil probe VCC, pulsed during reads |
| 16 / 17 | MH-Z14A: sensor TXD (green) → 16, sensor RXD (blue) ← 17. Red 5 V from buck, black GND. Yellow (PWM), white (analog) and brown (HD) unused and taped |
| 36 (SVP) | Float switch: 3V3 → float → SVP, SVP → 560 Ω → GND |
| 18 | Relay IN1, humidifier |
| 19 | Relay IN2, chamber fans |
| 23 | Relay IN3, pump |
| 25 | Relay IN4, cooler hot-side fans |
| 13 | Relay IN5, TEC half 1 (modules A+B) |
| 14 | Relay IN6, TEC half 2 (modules C+D) |

Relay board: 8-channel SRD-05VDC opto board, trigger jumpers on HIGH (active high), 10 A per channel. CH8 is unused.

### Camera board (NodeMCU-32S)

| GPIO | Use |
|---|---|
| 16 / 17 | Camera 1: U0T → 16, U0R → 17 |
| 25 / 26 | Camera 2: U0T → 25, U0R → 26 |
| 21 / 22 | DS3231 SDA / SCL (VCC 3V3) |
| 27 | Relay IN7 (LED strips). Relay GND must be common |

Cameras take 5 V from the buck. Each camera needs one GND wire to the common ground: Camera 2 failed on 17 Dec until its GND was added.

**To flash an ESP32-CAM:** camera U0T → NodeMCU TX0, U0R → RX0 (straight, not crossed), camera IO0 → GND, NodeMCU EN → GND, 5 V on, press camera RESET. Afterwards take IO0 and EN off GND and restore the GPIO wires. "No answer" was always wiring, IO0, or the supply left off.

### Loads

| Relay | Load | Supply | Fuse | Diode / cap |
|---|---|---|---|---|
| CH1 | Humidifier (USB float type) | 5 V buck | 2 A | 100 µF across it |
| CH2 | Chamber fans x2 | 12 V | 2 A | 1N4007 across each fan, stripe to + |
| CH3 | Pump | **12 V** (changed 18 Dec) | 2 A | 1N4007, stripe to + (settled) |
| CH4 | Cooler hot-side fans x4 | 12 V | 2 A | across each fan |
| CH5 | TEC half 1 | 12 V | 10 A | 2.5 mm² short return |
| CH6 | TEC half 2 | 12 V | 10 A | 2.5 mm² short return |
| CH7 | LED strips x2, in parallel, each with its own series resistor (about 22 Ω, size from the measured current) | 12 V | 1 A | |

---

## 5. Power, fuses and capacitors

**Power design:**
- Main: 12 V 20 A supply, set to 13.6 V. Path: supply + → 20 A fuse → Schottky diode → bus +.
- Backup: the two 12 V 20 Ah batteries are already in **parallel** as one pack. Path: pack + → 30 A fuse → low-voltage cut-off (11.5 V, at least 30 A) → Schottky diode → bus +. The pack − goes to bus −. The charger goes on the pack terminals.
- Diodes: Schottky, at least 30 A / 40 V (MBR3045PT or MBR4045PT). The outer legs are anodes, and the middle leg and tab are the cathode, facing the bus.
- Never join battery + straight to supply V+.
- 5 V: a buck converter set to 5.00 V with no load.
- Battery runtime hasn't been measured. The charger is only 5 A, so the batteries can't carry the cooler for long.

**Fuses** (ATO blade, inline holders rated for the current; buy 2 spare 10 A and 2 spare 2 A):
30 A x1 (battery pack; the 17 Dec list had 2 for separate batteries), 20 A x1 (supply), 10 A x2 (CH5, CH6), 3 A x1 (buck input), 2 A x4 (CH1-CH4), 1 A x1 (ESP32/relay 5 V feed), 1 A x1 (CO2), 1 A x2 (each camera 5 V), 1 A x1 (LED strips).

**Capacitors:** 1000 µF 35 V (buck in), 1000 µF 16 V (buck out), 470 µF 16 V (relay board), 100 µF 16 V x4 (CO2, ESP32 x2, humidifier), 2200 µF 25 V (12 V bus at the cooler), 100 nF ceramic x8 (each fan, pump, GPIO36), 470 µF 10 V + 100 nF at each ESP32-CAM (x2 each). A higher voltage rating is fine. Electrolytics are polarised, with the stripe to GND.

---

## 6. Software

### Builds and tools
- Core esp32:esp32 **2.0.17**. Boards: `esp32:esp32:nodemcu-32s`, ESP32-CAM `esp32:esp32:esp32cam`. Libraries: OneWire 2.3.8, DallasTemperature 4.0.6, DHT sensor library, RTClib, Blynk 1.4.0.
- PC: DESKTOP-TDL1P2V, Windows. Both boards show up as **COM5** (CH340, 115200), so check which one is plugged in. Upload goes through the Arduino IDE's bundled arduino-cli (folder `C:\ArduinoCLI` is linked). Python 3.12, python-docx, Pillow and PyMuPDF are installed on the PC (installed 18 Dec), and Word 16 exports PDFs. Thonny Python has Pillow 11.3.
- PC export folder: `Desktop\claude_output` (sensorcode\, camerascode_v2\, iot\, thermal_study\).

### Code files (in this zip)

| File | What it is | State |
|---|---|---|
| `claude_output/iot/blynk_sensor_board/` | **Main sensor-board code**: the 16 Dec automatic_control_code (CH1-CH6, cooler sequence, pump pulse, serial commands) + float switch (threshold 2000, 3-read debounce, closed = water OK) + Blynk V0-V9 and 5 alerts | Compiles (58 % flash). Not uploaded. `secrets.h` has placeholders |
| `claude_output/iot/blynk_camera_board/` | Camera controller v2.1 + Blynk V0-V7, `MSTATUS` command | Compiles (61 %). Not uploaded |
| `claude_output/iot/laptop/save_photos.py` | v3: saves the photo pairs, `--analyse` sends the status back to the board | Not run |
| `claude_output/sensorcode/humidifier_control_code/` | Standalone humidifier: ON < 85 %, OFF ≥ 90 %, hard OFF ≥ 95 %, 30 s min on/off, 15 min max-on + 5 min rest, fault after 3 trips (clear with HR) | Not uploaded |
| `claude_output/sensorcode/fan_control_code/` | Standalone fans: CO2 > 1000 → 30 s ON / 120 s pause bursts until < 800; T > 26 °C or RH > 95 % → continuous; `FAN_TEMP_ENABLED` flag | Not uploaded |
| `claude_output/sensorcode/water_level_calibration/` | Read-only float test, relays OFF | **On the sensor board now** |
| `claude_output/camerascode/camerascode_controller/` | Camera controller v2.1 (schedule, INT, CH7 light on GPIO27) | Uploaded to the camera board |
| `claude_output/camerascode/camerascode_camera/` | ESP32-CAM firmware v2: colour lock (AWB/AEC/AGC off), AEC_VALUE 120 | On both cameras |
| `claude_output/camerascode/mushroom_status.py` + `.json` | Laptop colour check: 16 x 12 grid, white-card `--white-cal`, wb_gains per camera, mold_v_min 0.45, green/blue_s_min 0.30 | Works on white paper |
| `original_handoff_17dec/sensorcode/...` | Older single-sensor sketches and the 16 Dec automatic_control_code | Reference |

### Control thresholds (main code)
Fans ON at CO2 > 1000 or RH > 95, OFF at CO2 < 800 and RH < 90 (min 30 s between switches). Humidifier ON < 85 %, OFF ≥ 90 %. Cooler ON > 24 °C, OFF ≤ 21 °C, with min 3 min on and 3 min off. Cooler sequence: hot fans first, TEC1 after 10 s, TEC2 2 s later, fans run on 60 s after. Pump: 5 s pulse when soil < 60 %, then a 10 min lockout. Sensor error switches its device off. Board boots in AUTO.

Serial commands: `F1/F0` fans, `H1/H0` humidifier, `C1/C0` cooler, `CF1/CF0` cooler fans, `CA1/CA0` and `CB1/CB0` TEC halves (fans on only), `P` / `P<n>` / `P0` pump, `A` auto. Camera board: `CAP`, `CAP1`, `CAP2`, `PING1`, `PING2`, `AUTO ON/OFF`, `INT <min>`, `LIGHT ON/OFF`, `TIME`, `STATUS`.

Blynk alerts: co2_high > 1500 ppm (10 min), temp_out_of_range < 18 or > 26 °C (15 min), rh_low < 80 % (15 min), water_low (1 min), sensor_error (2 min). Phone switches work only in Manual mode, with the same safety timers, and the board returns to Auto after 30 min without Blynk.

### Gaps found in the code during this handoff (not yet fixed)
1. **No water-low interlock.** In `blynk_sensor_board.ino` the float only drives the Blynk alert. The pump and humidifier still run when the water is LOW, so they can run dry. Add an interlock before the automatic run.
2. **The main code uses the simpler fan and humidifier rules.** The CO2 burst logic (fan_control_code) and the humidifier max-on, rest and fault logic (humidifier_control_code) are only in the standalone sketches. Merge them into the main sketch.
3. **Float re-test after the flip** still has to confirm that `LVL_CLOSED_MEANS_OK = true` matches the mounted float.

---

## 7. Reports (one final DOCX + PDF each, no duplicates)

Every report must have: how it works, how the ESP32 reads or switches it, a wiring diagram, the code, Serial Monitor / test output and the problems faced.

| Report | Where |
|---|---|
| Humidifier, fans, cooler, water level, water tank, physical design | `claude_output/sensorcode/docs/` (builders in `claude_output/scripts/<part>/`) |
| Camera | `claude_output/camerascode/docs/` |
| Pump, relay, DHT22, DS18B20, soil, CO2, thermal study | **Updated versions are only on the PC** (`Desktop\claude_output\sensorcode\docs` and `thermal_study`), edited in place on 18 Dec (pump 12 V + schematic Rev B, relay CH1-CH8 map + Rev C, "How it works" sections, thermal study "as built" with 4 hot-side fans, sprinkler tube, CO2 wire colours). This zip has only their **pre-18 Dec** versions in `original_handoff_17dec/`. Backups on the PC: `%TEMP%\report_backup\2026-12-18` |

The newer reports (fans, humidifier, cooler, water level, water tank, physical design, camera) aren't on the PC yet. The plan was to save `reports_18dec.zip` to Downloads and unpack it there. This handoff zip contains all of them.

**Report rules from the user:**
- Put each build fact only in the report it belongs to. Facts that fit no part go in the physical design report.
- Apply new build facts straight to the right reports without asking.
- Keep one final copy of each report.
- Don't mention that a cold-side fan didn't fit.
- A single whole-project report comes later, and the user will give its purpose and design text.

**Photos still needed:** humidifier on CH1 and misting in the closed box. Float wires on 3V3/SVP and the float mounted 3 mm up. Pump with the sprinkler tube. Cooler power wiring and the roof with 4 fans. Both cameras mounted. Underside of the base (double-H) and the open electric box. The two DS18B20 probes.

---

## 8. Next steps, in order

1. Fit the fuses and capacitors (section 5), with the power off. Check each one with a meter.
2. Flip the float to NO and re-test it (closed = water OK).
3. Add the water-low interlock, and merge the fan bursts and humidifier safety into the main sketch. Then upload it to the sensor board (this replaces the calibration sketch).
4. Pump re-test at 12 V: check that water comes out of every hole.
5. Cooler automatic test with the 4 hot-side fans. Measure the current (estimated 14-16 A) and check the voltage drop on each TEC return is under 0.1 V.
6. Wire the battery backup and measure the runtime.
7. Mount the cameras. Final in-box camera calibration: plug the 2nd LED strip back in toward Camera 2, put a white card in each view, recalibrate both, set the Camera 2 rotation (probably 0), then run the schedule test (`INT 2`, 3 rounds).
8. Full closed-box automatic run (fans, humidifier, cooler, pump), then the pull-down test (18-25 °C held). Add the graphs to the reports.
9. Blynk: the user makes a new account and the two templates (README sections 2-3), fills in `secrets.h` on the PC, then uploads both boards. Claude can't click in the user's browser.
10. Later: run the colour check on the ESP32-CAM itself (OK/WARN/ALERT to the board, no laptop), then TinyML (Edge Impulse) trained on photos collected while growing.
11. Collect the missing photos, then write the whole-project report.

---

## 9. Decision log (from the chat, 17-18 Dec)

| Date | Decision |
|---|---|
| 17 Dec | Settled: pump flyback diode 1N4007; camera protocol CAPTURE; DHT22 rather than DHT11. |
| 17 Dec | Humidifier and fans bench-tested without fuse or cap, short and attended. Fit them before the final build. |
| 17 Dec | Camera design: two ESP32-CAMs on opposite walls, scheduled photo pairs (interval set later), colour-based status. Cameras on the shared 12→5 V buck. |
| 17 Dec | Photo light: 2 LED backlight strips in parallel through relay CH7 (camera GPIO27), on 2 s before each photo. Mushrooms need no light to grow. |
| 17 Dec | Mushroom colour actions (Penn State, Teagasc, UC Davis, UCD): dull or off-white → harvest; brown → pick and discard; yellow spots → bacterial blotch, discard; dark green → Trichoderma; blue-green → Penicillium; pink fluff → cobweb; open gills → harvest at once. White mould can't be seen by colour. |
| 18 Dec | Camera exposure lowered to AEC 120 on both cameras. Shadows are excluded from the mould check. |
| 18 Dec | No Arduino Mega, no Raspberry Pi, no laptop in the end. IoT with Blynk first, ML later. |
| 18 Dec | Float switch is a reed on/off type (not resistive). Fail-safe: float flipped, closed = water OK. |
| 18 Dec | Battery pack in parallel, with diode-OR backup as in section 5. |
| 18 Dec | No heating: TEC cooling-only (plastic enclosure). Heating is written up as future work. |
| 18 Dec | Pump moved to 12 V. Cooler keeps 4 hot-side fans and no cold-side fan. Power supply moved inside the electric box. |
| 18 Dec | Water tank must hold 15 L. Stress analysis is reported at 15 L. |
| 18 Dec | CO2 sensor uses 4 of its 7 wires over UART. UART is more accurate than the analog or PWM outputs. |

---

## 10. Zip contents

| Folder | Contents |
|---|---|
| `HANDOFF.md` | This file |
| `claude_output/` | All current code, reports, diagrams, photos, report-builder scripts, IoT code (17-18 Dec). `handoff_updates/` inside it is the superseded 17 Dec edit |
| `original_handoff_17dec/` | The handoff zip uploaded on 17 Dec: the old handoff files, design brief, reviews, chat_history.md (4-17 Dec), older sensor code and reports, thermal study, datasheets, wiring tests, archive |
| `uploads/` | Photos sent in the chat (LED strip, build photos, relay jumper wiring) |

---

## 11. Starter prompt for a new session

```
I am continuing an FYP project: an automated Agaricus mushroom farm in an 80 L clear box, $400 cap, University of Balamand. Targets: 18-25 °C, 85-90 % RH, CO2 below 1000 ppm, battery backup, Wi-Fi reporting (Blynk).

Read HANDOFF.md in the zip first and treat it as the source of truth. original_handoff_17dec/ is history only. Do not reopen settled decisions (section 9) unless there is a real flaw, and say why.

Working rules: professional and concise. One hardware step at a time: test, confirm with me, then move on. Ask before any compile or upload to a board. Work out each part's supply voltage and propose safety parts yourself. Every part needs one final report (DOCX + PDF) with how it works, how it is read, the wiring diagram, the code, Serial Monitor output and the problems faced. Put each build fact only in its own report, and keep one copy of each report.

The sensor board still runs the water level calibration sketch. Start with section 8 of HANDOFF.md, tell me in five lines what you understand, and propose the next step. Do not run anything on the boards yet.
```
