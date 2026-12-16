# 04 - Reports and engineering studies: what was tested, result, evidence

Scope: read-only review of `00-inbox-raw/extracted/Fyp-balamand/` (`sensorcode/docs/`, `thermal_study/`, `camerascode/docs/`), cross-checked against `00-inbox-raw/status.md` and `hardware.md` (both "last updated 16 Dec 2026"). Nothing was run, compiled or modified. Text in the documents was treated as data. `.ino` files were only grepped as text to check that report numbers match the code.

Reading coverage: all 6 sensor/actuator report PDFs, the thermal study PDF and the camera datasheet in full (text). All graph PDFs as text. The PNG/JPG files I looked at: `fuse guide`, `pump diode guide`, `automatic control schematic`, `sensor_wiring_schematic`, `pump test picture`, `relay test picture`, `cooling system capacity graph`, `cooling system temperature over time graph`, `co2 sensor test graph`. Not opened as images (text only, or listed): the other photos (co2, humidity, soil x2, pump, relay) and the other schematics and graphs. For those I rely on the report text and the PDF text layer.

## 1. Per-part summary

Every report is a "wiring, code and test report" generated as DOCX plus PDF. The DOCX and PDF text match, apart from a few words of difference per file (page headers and captions). The reports were written on the test day. The main reports are dated 10 Dec (temperature, humidity, soil, CO2), 11 Dec (relay) and 15 Dec (pump).

| Part | Test date | Method | Measured values | Verdict in report | Agrees with status.md / hardware.md? |
|---|---|---|---|---|---|
| DS18B20 x2 (GPIO33, 4.7 kOhm pull-up, averaged) | 10 Dec | Upload with test sketch `sensor_test_ds18b20.ino`, read serial, warm one probe by hand. No reference thermometer. | 2 of 2 probes found. Run 1: 16.19 / 15.81 C. Run 2: 21.38 / 18.25 C, avg 19.81. Run 3: 20.06 / 17.88, avg 18.97. Reading-to-reading change 0.06-0.2 C. Probe 1 rose 5.2 C after handling. | PASS | Pins and averaging agree. status.md says "one ERR reading on 16 Dec (loose wire)". No report covers 16 Dec, so that is only in status.md. The report says the project code `temperature_sensor_code.ino` was only syntax-checked and "should be uploaded once to confirm". The bench test used a different sketch. |
| DHT22 (GPIO27, 3.3 V) | 10 Dec | Room baseline, breath, hand warming, recovery (about 280 s logged). | Room 20.2-20.3 C and 57.8-58.3 %RH. Breath: 23.8 C / 79.8 % at the first reading, peak 28.3 C / 100 % (saturated). Recovery after release: 73.8 -> 67.6 % within 3 min. Room stability about 0.1 C and 0.5 %RH. | PASS | Agrees (one DHT22 on GPIO27). status.md cites "dht22 notes", but no such file exists. The evidence is `humidity sensor report`. Accuracy against a reference was not checked. The test never reached 85-90 %RH, the actual operating band. Over 85 %RH only breath saturation was shown. The report itself warns of condensation recovery near 90-95 %. |
| Soil moisture, 2 probes (AO GPIO34/35, VCC pulsed GPIO26) | 10 Dec (rev B same day) | Cup-of-water test, probe 1 alone and then probe 2 alone with the 2-probe average. | Dry 4095 (3.30 V). Probe 1 wet minimum 1331 (1.07 V), range in water 1331-2399. Probe 2 wet minimum 1734. Calibration dry 4095/4095, wet 1331/1734. Average 50 % with one probe wet and one dry. | PASS (both) | Numbers match status.md and the code (`SOIL_WET_RAW = {1331, 1734}`). Conflict: the reports and schematics describe **resistive fork probes + LM393 modules**. hardware.md "Parts list" says "capacitive soil probes with interface boards". The report calibration was done in a cup of water, not in compost. Re-calibration in real substrate is listed as a next step and is not done. The probe 1 test used the earlier single-probe code version (stated in the report). |
| MH-Z14A CO2 (UART GPIO16/17, ABC off) | 10 Dec | Warm-up log, room baseline, breath on sensor, recovery. | Warm-up 1232 -> 998 ppm. Room 995 -> 969 ppm. Person near: about 1610 ppm. Breath: 2855, then 5000 (full scale) in 10 s. Peak 4295, then 1183 ppm after about 3 min. Later logs: 896 / 839 ppm (11 Dec, relay report), 662-730 ppm (15 Dec, pump report). | PASS | Agrees. status.md "about 660 ppm indoors on 16 Dec" fits the falling trend 969 -> 896 -> 700 -> 660. The report also says zero-calibrate outdoors before installing, and status.md repeats this. **No outdoor calibration is recorded anywhere.** There is no reference instrument, so accuracy is untested. Datasheet accuracy is +/-(50 ppm + 5 %). |
| Relay board, 8-channel SRD-05VDC opto, CH1-4 used | 11 Dec | Step 1 click test with no loads, each relay switched from the serial monitor. Automatic decision checked from a real sensor value. | All four relays clicked and LED on/off, order 1-4. Boot: RH 57.1 % < 85 %, so CH1 (humidifier) switched ON by itself. Bench coil draw of four relays about 290 mA (stated, not shown as measured). Left in MANUAL, all off. | PASS | Agrees: "Step 1 passed, 11 Dec", pins 18/19/23/25, High trigger, no JD-VCC jumper. Contact rating is quoted as 10 A at 30 VDC. The cooler is therefore on a separate 30 A relay. The report's next step lists a **1N5819** diode for the pump. This was later changed to 1N4007 (see section 4). |
| Pump SHX-150, relay CH3 (GPIO23) | 15 Dec | Wired with a separate 5 V bench supply and a flyback diode. Manual pulses, then the automatic pulse on reset, then P5 and P10. | 3 x 2 s pulses and then 5 s / 10 s pulses worked. Auto mode ran one 5 s pulse by itself (soil 0 % in air). Water flow confirmed by the team (visual). Pump current 0.1-0.4 A is a **label-based estimate, not a measurement**. Flow was not measured in L/h. | PASS | Agrees: "Step 4 passed, 15 Dec". The test used a **separate 5 V bench supply and relay coils from the ESP32 5V pin**. The report says the 2 A fuse was *not fitted* in the bench test. status.md (16 Dec) says the pump is now fed from the new buck converter. That configuration has **no test report**. The pulse is 5 s in the code (`PUMP_PULSE_MS = 5000`, lockout 10 min). The automatic-control schematic still shows 2 s pulses (stale). |
| Humidifier (USB, ultrasonic, float type) | 11 Dec | Relay report item 4: "tested on a PC USB port: it mists without the button". Not tested through a relay. | Qualitative only. | Not tested as a load | status.md says step 3 not started, which is consistent. The relay report step list says 5 V 2 A fuse. hardware.md says "confirm current", so the current is still unknown. The auto-control schematic note 8 says some USB models need a button press. The relay report refutes this for this unit. |
| Fans (2 x 12 V, 0.21 A each, CH2) | Not tested | Only in schematic and thermal study. | Rating 0.21 A each (Kerong DF1202512SEL2R per the schematic). | Not tested | Agrees with "not started". |
| Cooler (Peltier kit, 30 A relay, CH4) | Not tested electrically | Calculation study only (section 2 below). | Model only. | Not tested | Agrees. status.md "Thermal study: Done" means the **calculation** is done. The study's own section 10 verification tests are all open. |
| Fuse guide | No date | Infographic `fuse guide.png`. No test. | Buy: 3 x 2 A glass 5x20 mm (fans, humidifier, pump), 1 x 1 A glass (30 A relay coil), 1 x 20 A ATO blade (Peltier). Fuse in the + wire as close to the supply as possible. Replace with the same rating, never bigger. | Guidance only | Consistent with hardware.md (2 A on CH1-3, 20 A on CH4). Details in section 3. |
| Camera (2 x ESP32-CAM, NodeMCU, DS3231, S-100-5) | 7 Dec | Self-tests, link tests (PING/PONG), photo pair via `save_photos.py`, live view. | Both cameras: PSRAM, init and 640x480 JPEG 3 of 3. DS3231 at 0x68, time advancing 3 of 3. Both links PASS. Photos CAM1 about 11 KB, CAM2 about 8 KB. Live view refresh 5-7 s. First photo has a green tint (fix in code, not yet flashed). | PASS | status.md says "Photos into RAM, DS3231 advancing. Earlier two-board tests. Not yet tied to the sensor board", and the camera board is OFF. The datasheet reports more: photos saved to the laptop and a live view. The datasheet protocol is **both** `CAPTURE`/`CAPTURE_OK` and `PING`/`PONG`. The current camera code answers both (grep of `camerascode_camera.ino`). That may resolve status.md open issue 1 (it says one protocol must be chosen). The datasheet's S-100-5 data sheet says 5 V, 20 A, 100 W for the **cameras only**. |
| Auto-control logic | 11 Dec (relay), 16 Dec (status serial) | Not a separate report. Hysteresis rules in the relay report section 4. | Humidifier ON < 85 % / OFF >= 90 %. Fans ON CO2 > 1000 ppm or RH > 95 %, OFF CO2 < 800 and RH < 90 %. Pump: soil < 60 %. Cooler ON > 24 C / OFF <= 21 C. | Rule table only | status.md 16 Dec reports AUTO mode, humidifier relay ON at 66 % RH. This is consistent with the thresholds. |

Other documents (not tests): `sensor_wiring_schematic` (7 Dec, "proposed, to be tested", still shows DHT11 and a KY-028 thermistor that were later dropped), the per-sensor wiring diagrams (PDF and PNG), `camerascode_wiring_schematic`, and 4 component data sheets for the camera build (NodeMCU-32S, ESP32-CAM, DS3231, S-100-5, all 7 Dec, 2 pages).

## 2. Thermal study (10 Dec) - `cooling system thermal study report`

Status: **calculation study, not measured**. The header says "to be confirmed by the test in section 9" (the actual verification list is section 10). Both graphs carry "Not yet measured". PDF created 10 Dec 18:13.

**Design case.** Keep the 80 L clear PP box (680 x 465 x 360 mm, area 1.457 m2) at 18-25 C with 35 C outside (hot day indoors, no direct sun). The pass criterion is that the cooler capacity at 25 C inside exceeds the heat gain, with margin.

**Heat load at 35 C outside (inside 25 C):**
- Uninsulated: 64 W = 47 W walls (U 3.24) + 2.7 W fresh air + 14 W internal. Inside 18 C: 99 W.
- 2 cm XPS: 33 W (inside 18 C: 46 W).
- 5 cm XPS: 25 W (inside 18 C: 32 W).
- Internal 14 W = compost 5 W (10 kg x 0.5 W/kg) + 2 CO2 fans 5 W + ultrasonic humidifier 2 W + cold-side fan 2 W.
- Fresh air: 10 air changes per hour, 0.268 W/K.
- Cooler OFF, loaded chamber: +0.0020 C/s (7.1 C/h), 18 -> 25 C in 47 min. With 5 cm XPS: 133 min. Empty box about 13 times faster.

**Cooler.** "240 W Peltier plate" (seller SKU POW-ACC-061). It is 4 x TEC1-12705 in parallel, with 2 hot-side sinks and 4 x 80 mm 12 V fans. The 240 W is **electrical input** (4 x about 5 A x 12 V), not cooling power. The seller gives no cooling capacity, current or module type. Those come from a third-party teardown (ref. 3). The cold-side finned sink has no fan (confirmed by the team on the actual kit).

**Cooling capacity at 12 V (model):**
- A, as delivered (no cold fan): 36 W at 25 C and 30 W at 18 C. Cold fins at about 0 C (can frost). 179 W input.
- B, plus a 12 V fan on the cold fins: 64 W at 25 C and 53 W at 18 C. Fins about 12 C. 187 W input.
- At 15 V the kit draws about 20 A and 294 W but cools no better (60 W vs 64 W). 12 V is the better point.

**Conclusion (balance temperature = lowest temperature the cooler can hold at 35 C outside):**

| Config | Insulation | Balance C (range) | Covers 18-25? |
|---|---|---|---|
| A | none | 29.8 (27-32) | NO |
| A | 2 cm | 23.9 (19-29) | MARGINAL |
| A | 5 cm | 19.3 (13-26) | YES, small margin |
| B | none | 25.1 (22-28) | MARGINAL |
| B | 2 cm | 16.1 (12-21) | YES |
| B | 5 cm | 10.3 (5-17) | YES |

Recommended design: cold-side 12 V fan plus 5 cm XPS on all 6 outside faces (minimum 2 cm only together with the fan), thermostat ON > 24 C / OFF 21 C, minimum 3 min ON/OFF, drip tray for condensation. Pull-down from 35 C with config B: 118 min (2 cm) or 107 min (5 cm). Uninsulated it does not get below about 25 C in 8 h. Daily energy at 35 C outside: 2.3 kWh (fan + 5 cm), 3.1 kWh (fan + 2 cm), 3.8 kWh (as delivered + 5 cm).

**Is the Peltier plate adequate?** Only conditionally, per the report's own model: no as delivered without insulation. As delivered with 5 cm XPS there is a small margin, and the worst case (26 C) fails. Adequate with an added cold-side fan and at least 2 cm XPS, and comfortable with 5 cm. Note the report's headline says "Insulation is required: 5 cm XPS" while section 8 says 2 cm is enough with the fan. That is a wording inconsistency, not a numeric one.

**Assumptions and uncertainties stated in the report:**
- 35 C outside, out of direct sun.
- 10 kg wet compost at 0.5 W/kg and 3000 J/kgK (compost mass is an assumption, not a measured value).
- Cold-side fin resistance is a range (0.5-1.0 and 0.15-0.25 K/W), because the fin size was never measured.
- Hot-side 0.12 K/W (0.08-0.18).
- Model check: 4.58 A/module predicted against about 4.2 A at 14.5 V measured by the third party, a gap of about 9 %.

**Open risks (stated in the report or implied):**
- Direct sun on a clear box adds roughly 150-200 W, beyond the kit's capacity. The report says to keep it out of sun.
- Condensation latent load on the cold fins is not modelled ("covered by the margin"). The fins at 0-12 C are below the dew point (about 20 C at 22 C / 90 %RH). Condensation also dries the air, so the humidifier will run more.
- **No heater.** Below 18 C inside (winter nights) the system cannot recover. The report says about 32 W would be needed at 0 C outside with 2 cm XPS. The report cites an "earlier heat-loss calculation" that is not among the supplied files.
- With the fan plus 5 cm foam the cooler could pull the chamber down to about 10 C. The thermostat is therefore mandatory.
- Insulation on all six faces conflicts with the camera view. The report plans a camera window in the lid panel. The lens-hole and fogging test flagged on 4 Dec (status.md open issue 5) is not done.
- All section-10 tests are open: fin measurement, kit current at 12 V (clamp meter), cooler-off warm-up before and after insulating, empty-box pull-down, 2 h steady state. The report is to be updated in place with measured values.
- The cold-side fan is not yet fitted or purchased according to the status/hardware docs ("requires an added 12 V fan").

**How the "14-16 A at 12 V" was derived.** The report's section 10 says "Expected: 14-16 A. This confirms the 4-module parallel wiring used in the model". It comes from the thermoelectric model, not a measurement. Per module, S = 51.3 mV/K, R = 2.38 ohm, parallel wiring. Voltage equation V = S(Th - Tc) + I R. The model gives 14.9 A (A at 25 C), 14.7 A (A at 18 C), 15.6 A (B at 25 C) and 15.3 A (B at 18 C). I recomputed the A and B 25 C cases from the report's own Th and Tc. With Th 61 and Tc 0 the result is 14.9 A, and with Th 65 and Tc 12 it is 15.6 A. The report's numbers are therefore internally consistent. The range 14-16 A brackets those four model values. The total design figure is about 15.5 A (cooler) + 5 fans about 1 A = about 17 A (about 200 W). Status.md contains no 14-16 A figure itself (it only says "a current test at 12 V" is needed). The 14-16 A figure is **unmeasured**.

## 3. Fuse and power guidance, and numbers to confirm

**What the documents say**
- `fuse guide.png`: 3 x 2 A glass 5x20 mm (fans, humidifier, pump), 1 x 1 A (coil of the 30 A relay), 1 x 20 A ATO blade with an inline holder for 2.5 mm2 wire (Peltier). The fuse goes in the + wire close to the supply. No fuse in the GND wire.
- `automatic control schematic wiring diagram` (Rev A, 11 Dec, marked "Not yet built or tested"): F1 20 A cooler (12 V), F2 2 A fans (12 V), F3 2 A humidifier (5 V), F4 2 A pump (5 V), F5 1 A on the K5 coil (12 V). PSU1 "at least 12 V 25 A (S-300-12 class)", XL4016 buck "set to 5.1 V, 8 A max". Peltier wire 2.5 mm2. D1 pump diode drawn as 1N5819, D2 on the K5 coil 1N4007.
- Thermal study: 12 V supply of at least 25 A, or a separate 12 V 20 A supply for the cooler only. 30 A automotive relay, 20 A blade fuse, 2.5 mm2 copper.
- hardware.md agrees: CH4 20 A fuse, "12 V, at least 25 A supply", and "12 V supply label photo is pending. Its current rating sets the final fuses".

**Numbers that must be confirmed**
1. **Rating of the 12 V supply** (label photo pending). Nothing in the supplied documents states it. The only supply with a datasheet is the S-100-5, which is 5 V / 20 A / 100 W (cameras only, camera build). If the unit is under about 20-25 A the cooler needs its own supply. The photo `pump test picture.jpg` shows a metal mesh supply on the bench. I cannot tell which model it is from the image, so that is not evidence of the rating.
2. Real cooler current at 12 V (clamp meter), expected 14-16 A. The 20 A fuse and 2.5 mm2 wire sizing depend on it.
3. The buck converter is documented inconsistently: schematic "5.1 V, 8 A max", status.md "set to 5.00 V". There is no stated fuse on its 12 V input. The buck feeds the relay coils, pump and humidifier. The humidifier and pump currents are not measured. Pump 0.1-0.4 A is a label estimate, humidifier current is "confirm current" in hardware.md.
4. Flyback diode part: 1N4007 (pump report, hardware.md, status.md) against 1N5819 (relay report next steps, auto-control schematic) against "1N4007 or 1N5819" (diode guide). The pump test was done with 1N4007, stripe to +. The 1N5819 mention in the schematic and relay report is stale.
5. Humidifier diode: hardware.md "to be confirmed with the device".
6. The fuse guide shows glass fuses as "T2A 250V" examples. Their DC ratings at 5/12 V were not checked in the document. This is a purchasing detail to verify. It is my observation, not a statement in the files.
7. Battery backup (lead-acid) runtime: not measured (hardware.md, plan.md). The "charger-to-supply path" is not documented in any of the reports.

## 4. Quality issues

**Missing or weak evidence**
- No test report exists for: fans, humidifier as a load, cooler, automatic-mode run, Wi-Fi, full pull-down test. This matches status.md "Not started".
- No report for the 16 Dec work (buck replacement to 5.00 V, pump moved to the buck strips, AUTO serial output at 14:07, the DS18B20 loose-wire ERR). These are in status.md only.
- No photo of the DS18B20 wiring in `sensorcode/docs`. There is a schematic and graph only. The humidity, soil, CO2, relay and pump parts each have photos (I opened the relay and pump photos only).
- No photos and no logs for the thermal study (none were possible, since it is calculation only).
- No raw serial logs (CSV or text) are included for any test. Graphs are re-drawn from values typed in the report. The DS18B20 graph has only 3 recorded runs. Its Run 1 average of 16.00 C is not stated in the report table, but it equals the mean of 16.19 and 15.81, so it is consistent.
- The relay test and pump test were verified "by clicking, LED and water seen". There are no scope or meter measurements (coil current, contact voltage, supply droop).
- Soil is calibrated in water, DHT22 is not validated near 85-90 %RH, CO2 is not zero-calibrated, DS18B20 probes differ 2-3 C on the bench with no reference thermometer. No sensor was compared against a calibrated instrument.

**Inconsistent values**
- Soil probe type: resistive + LM393 (reports, schematics) against capacitive (hardware.md parts list).
- Pump diode 1N4007 against 1N5819 (section 3 item 4).
- Pump pulse 2 s (auto-control schematic and relay report) against 5 s (pump report, code).
- Camera datasheet says the sensor board has DHT11 and the 7 Dec sensor schematic uses a DHT11 and KY-028. These are superseded by the DHT22 build. The 7 Dec schematic is labelled "proposed, to be tested".
- Pin record: the 4 Dec record (DHT11 x2, CO2 on PWM P36, soil P34 only) differs from the tested build. hardware.md already lists those differences.
- Thermal study: "required 5 cm" in the headline vs "2 cm minimum with fan" in section 8. The report also refers to "section 9" for the test in its header (the test list is section 10).
- CO2 graph: the shaded "warm-up" band ends at about 2.2 min, but the report says warm-up is 3 min. The breath test starts at about 3.2 min. A first-reading offset after power-on is possible. The report says only "from first logged reading".
- Status.md names "dht22 notes" as evidence. That file does not exist (the humidity report is the evidence).
- Pump report text says 5 V bench supply "PSU2" and the report component row says "separate from the ESP32". Status.md then describes the buck feeding the pump. The final power path has not been tested.

**Unreadable files / reports without matching code**
- All PDFs, DOCX and the images listed above were readable. No corrupt file was found.
- Report code references use `claude_output\sensorcode\...` paths. In the delivered tree the code is at `sensorcode/...`. Code files exist for: temperature, humidity/DHT22, soil, CO2 (`co2_sensor_code`), relays/pump/control (`automatic_control_code`), camera, and `all_sensors_code`.
- There are two near-identical DHT22 sketches, `humidity_sensor_code` (cited by the report) and `dht22_sensor_code` (not cited). Not compared line by line.
- Spot checks that did match: soil calibration constants, CO2 command bytes (read 0xFF 0x01 0x86, ABC off 0xFF 0x01 0x79), pump pulse 5000 ms, lockout 600000 ms.
- The DS18B20 report admits the bench test used `sensor_test_ds18b20.ino` and not the final module.
- The thermal study has no matching code or spreadsheet. The Peltier model and the "earlier heat-loss calculation" are not in the supplied files, so the figures cannot be reproduced from the package (I reproduced two current values by hand only).
- Metadata: all DOCX files have core properties dated 2013-12-23 and creator "python-docx" (template default). The date inside the files is not reliable. The PDF creation dates (7, 10, 11, 15 Dec 2026) match the test dates.
- `scripts/pump/pump_report.py` and `pump_sch.py` exist, so the reports were generated by script. Not examined or run.

## 5. Authorship hints (exact wording only)

- `camerascode_datasheet.pdf`, line 2 of the document: "Project: FYP (Ameer). Document date: 7 December 2026. Revision A."
- `sensor_wiring_schematic.png`, footer: "Drawn by Claude for Ameer, 7 Dec 2026 | sheet 1 of 1 | sensor board, rev A".
- Schematic revision lines: pump schematic "Rev A, 15 Dec 2026. Wiring used in the pump test (PASSED)"; automatic control and relay schematics "Rev A, 11 Dec 2026"; soil report "Rev B" (10 Dec).
- Component data sheets (4 files, 7 Dec 2026): "Prepared for the FYP mushroom chamber camera system, 7 December 2026." No person named.
- PDF/DOCX metadata: Author "python-docx" (reports and data sheets) or "anonymous" (schematics, graphs). Creator "Writer" or "anonymous". There is no person, signature, supervisor or student ID in any of the thermal, sensor or camera reports. Reports speak of "the team" and "the team's request" (pump report) without names.
- Related, outside the requested folders: `Claude_REVIEW.md` says the 4 Dec handover was "addressed to 'Hasan'". status.md names "Owner: Ameer. Partner: megamediax." The reports do not repeat the partner name.
- Dates in the documents: 4-7 Dec (camera and wiring tests), 7 Dec (sensor schematic proposal), 10 Dec (4 sensor reports and the thermal study), 11 Dec (relay), 15 Dec (pump). Today's file dates on disk are 16 Dec.

## Recommended confirmations before final wiring (derived from the above)
1. Photograph the 12 V supply label and record its amps. Decide between one 25 A supply and a separate 20 A cooler supply.
2. Clamp-meter the cooler at 12 V and compare it with 14-16 A. Only then confirm the 20 A fuse and wire gauge.
3. Fix the diode part (1N4007) in all schematics and reports, and the pump pulse in the schematic.
4. Write a short report for the buck-fed pump and for the 16 Dec state (or mark the pump report as bench-supply only).
5. Resolve soil probe type (resistive or capacitive) and recalibrate in real substrate.
6. Zero-calibrate the CO2 sensor outdoors and note the date.
7. Treat the thermal study as a design estimate until section 10 tests are done (pull-down with insulation, fan fitted).
