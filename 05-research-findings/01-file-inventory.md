# File inventory: Fyp-balamand received project

Built 2026-12-16 by read-only inspection (ls, find, stat, wc, file, head). No file was run, compiled, flashed or modified.

Scope:
- Extracted tree: `00-inbox-raw/extracted/Fyp-balamand` (110 files)
- Inbox top level: 5 markdown notes and 3 zip archives in `00-inbox-raw/`

Conventions:
- Paths are relative to `00-inbox-raw/extracted/Fyp-balamand` unless marked with `00-inbox-raw/`.
- Size is in bytes.
- "Not opened" means the file was described from its filename only (PDF, DOCX, PNG, JPG).
- Descriptions for text and code files come from the first lines (head -n 4).

## 1. File table (extracted tree, 110 files)

### Top level (10)

| Relative path | Type | Size | Description |
|---|---|---|---|
| 00_Summary_and_Rebuild_Plan.md | Markdown | 2986 | FYP summary and rebuild plan, 4 Dec 2026 |
| Ameer_Design_Brief_2026-12-04.md | Markdown | 14552 | Design brief pasted by Ameer, 4 Dec 2026: automated button-mushroom farm |
| Claude_Design_Review.md | Markdown | 5847 | Review of the design brief; proposals only, nothing built |
| Claude_REVIEW.md | Markdown | 3476 | Review of an earlier AI handover package addressed to "Hasan" |
| FYP_Components_and_Connection_Pins_as_received.txt | Text | 9861 | Component and pin connection record, 4 Dec 2026 |
| handoff.md | Markdown | 3710 | Handoff note for partner (megamediax), owner Ameer |
| hardware.md | Markdown | 3967 | Boards, pins, relays, power; updated 16 Dec 2026 |
| plan.md | Markdown | 3420 | Remaining steps and pass tests; updated 16 Dec 2026 |
| software.md | Markdown | 4013 | Code, commands, thresholds; updated 16 Dec 2026 |
| status.md | Markdown | 3973 | Project status; updated 16 Dec 2026 |

### archive_superseded (10)

| Relative path | Type | Size | Description |
|---|---|---|---|
| archive_superseded/Claude_Capture_Test/Claude_Capture_Controller/Claude_Capture_Controller.ino | Arduino sketch | 3578 | Camera controller ESP32: photo request and JPEG stream over USB (superseded) |
| archive_superseded/Claude_Capture_Test/Claude_Capture_ESP32CAM/Claude_Capture_ESP32CAM.ino | Arduino sketch | 3464 | ESP32-CAM firmware, CAM_ID CAM1/CAM2, UART0 protocol (superseded) |
| archive_superseded/Claude_Capture_Test/live_view.html | HTML | 1323 | Live view page for both cameras (same name and size as camerascode copy) |
| archive_superseded/Claude_Capture_Test/live_view.py | Python | 2707 | Live view script that polls the controller (same name and size as camerascode copy) |
| archive_superseded/Claude_Capture_Test/photos/CAM1_20261207_144919.jpg | JPEG | 16253 | Sample camera 1 photo, 7 Dec 2026 (not opened) |
| archive_superseded/Claude_Capture_Test/photos/CAM1_20261207_145140.jpg | JPEG | 16977 | Sample camera 1 photo, 7 Dec 2026 (not opened) |
| archive_superseded/Claude_Capture_Test/photos/CAM2_20261207_144920.jpg | JPEG | 13178 | Sample camera 2 photo, 7 Dec 2026 (not opened) |
| archive_superseded/Claude_Capture_Test/photos/CAM2_20261207_145141.jpg | JPEG | 13518 | Sample camera 2 photo, 7 Dec 2026 (not opened) |
| archive_superseded/Claude_Capture_Test/save_photos.py | Python | 1977 | Laptop script: sends 'c' to controller on a timer, saves both JPEGs (same name and size as camerascode copy) |
| archive_superseded/Claude_Main_UART_Monitor/Claude_Main_UART_Monitor.ino | Arduino sketch | 1625 | Main-board UART monitor; revision fixing a broken newline literal |

### camerascode (18)

| Relative path | Type | Size | Description |
|---|---|---|---|
| camerascode/camerascode_camera/camerascode_camera.ino | Arduino sketch | 3459 | ESP32-CAM camera firmware (CAM1/CAM2), UART0 protocol |
| camerascode/camerascode_controller/camerascode_controller.ino | Arduino sketch | 3575 | Camera controller ESP32: photo request and JPEG stream to laptop |
| camerascode/README.md | Markdown | 1331 | Two-camera system README, tested 7 Dec 2026 |
| camerascode/live_view.html | HTML | 1323 | Live view page for both cameras |
| camerascode/live_view.py | Python | 2707 | Live view script (polls controller, writes latest_CAM1/2.jpg) |
| camerascode/save_photos.py | Python | 1977 | Laptop script that saves photos from the controller on a timer |
| camerascode/docs/camerascode_datasheet.docx | Word | 443573 | Camera system datasheet (not opened) |
| camerascode/docs/camerascode_datasheet.pdf | PDF | 432582 | Camera system datasheet (not opened) |
| camerascode/docs/camerascode_wiring_schematic.pdf | PDF | 6246 | Camera wiring schematic (not opened) |
| camerascode/docs/camerascode_wiring_schematic.png | PNG | 448435 | Camera wiring schematic image (not opened) |
| camerascode/docs/component_datasheets/DS3231 RTC module data sheet.docx | Word | 38258 | DS3231 RTC module datasheet (not opened) |
| camerascode/docs/component_datasheets/DS3231 RTC module data sheet.pdf | PDF | 62592 | DS3231 RTC module datasheet (not opened) |
| camerascode/docs/component_datasheets/ESP32-CAM data sheet.docx | Word | 38702 | ESP32-CAM datasheet (not opened) |
| camerascode/docs/component_datasheets/ESP32-CAM data sheet.pdf | PDF | 69421 | ESP32-CAM datasheet (not opened) |
| camerascode/docs/component_datasheets/NodeMCU-32S data sheet.docx | Word | 38854 | NodeMCU-32S datasheet (not opened) |
| camerascode/docs/component_datasheets/NodeMCU-32S data sheet.pdf | PDF | 74783 | NodeMCU-32S datasheet (not opened) |
| camerascode/docs/component_datasheets/S-100-5 power supply data sheet.docx | Word | 38188 | S-100-5 power supply datasheet (not opened) |
| camerascode/docs/component_datasheets/S-100-5 power supply data sheet.pdf | PDF | 60069 | S-100-5 power supply datasheet (not opened) |

### Claude_Wiring_Test (5)

| Relative path | Type | Size | Description |
|---|---|---|---|
| Claude_Wiring_Test/README.md | Markdown | 3469 | Wiring test code README, built from the 4 Dec pin record |
| Claude_Wiring_Test/Claude_Wiring_Test_Camera_ESP32/Claude_Wiring_Test_Camera_ESP32.ino | Arduino sketch | 6549 | Camera ESP32 wiring test, one PASS/FAIL line per check |
| Claude_Wiring_Test/Claude_Wiring_Test_ESP32CAM/Claude_Wiring_Test_ESP32CAM.ino | Arduino sketch | 4181 | ESP32-CAM wiring test; CAM_ID set before flashing |
| Claude_Wiring_Test/Claude_Wiring_Test_Sensor_ESP32/Claude_Wiring_Test_Sensor_ESP32.ino | Arduino sketch | 5458 | Sensor ESP32 wiring test, one PASS/FAIL line per check |
| Claude_Wiring_Test/Claude_Wiring_Test_Sensor_PinCheck/Claude_Wiring_Test_Sensor_PinCheck.ino | Arduino sketch | 2355 | Sensor ESP32 raw pin-level diagnostic, printed once a second |

### scripts (2)

| Relative path | Type | Size | Description |
|---|---|---|---|
| scripts/pump/pump_report.py | Python | 9936 | Builds the pump report .docx with python-docx |
| scripts/pump/pump_sch.py | Python | 3810 | Draws the pump schematic PDF with reportlab; reads a hard-coded /tmp path |

### sensorcode (59: 9 code, 50 docs)

| Relative path | Type | Size | Description |
|---|---|---|---|
| sensorcode/all_sensors_code/all_sensors_code.ino | Arduino sketch | 13874 | Combined sensor code for the sensor board test |
| sensorcode/automatic_control_code/automatic_control_code.ino | Arduino sketch | 22161 | Automatic control firmware on the sensor ESP32 |
| sensorcode/co2_sensor_code/co2_sensor_code.ino | Arduino sketch | 5360 | MH-Z14A CO2 sensor code |
| sensorcode/dht22_sensor_code/dht22_sensor_code.ino | Arduino sketch | 3512 | DHT22 sensor code |
| sensorcode/humidity_sensor_code/humidity_sensor_code.ino | Arduino sketch | 3603 | Humidity sensor (DHT22) code |
| sensorcode/sensor_test_ds18b20/sensor_test_ds18b20.ino | Arduino sketch | 2789 | Test for the two waterproof DS18B20 probes |
| sensorcode/sensor_test_soil/sensor_test_soil.ino | Arduino sketch | 2354 | Test for soil probe and LM393 module |
| sensorcode/soil_moisture_sensor_code/soil_moisture_sensor_code.ino | Arduino sketch | 5752 | Soil moisture code, two probes averaged |
| sensorcode/temperature_sensor_code/temperature_sensor_code.ino | Arduino sketch | 5362 | Temperature code, two DS18B20 probes |
| sensorcode/docs/2 soil moisture sensor picture.jpg | JPEG | 143115 | Soil moisture sensor photo (not opened) |
| sensorcode/docs/automatic control schematic wiring diagram.pdf | PDF | 6069 | Automatic control wiring diagram (not opened) |
| sensorcode/docs/automatic control schematic wiring diagram.png | PNG | 206909 | Automatic control wiring diagram (not opened) |
| sensorcode/docs/co2 sensor picture.jpg | JPEG | 250209 | CO2 sensor photo (not opened) |
| sensorcode/docs/co2 sensor report.docx | Word | 634816 | CO2 sensor report (not opened) |
| sensorcode/docs/co2 sensor report.pdf | PDF | 674141 | CO2 sensor report (not opened) |
| sensorcode/docs/co2 sensor schematic wiring diagram.pdf | PDF | 4668 | CO2 sensor wiring diagram (not opened) |
| sensorcode/docs/co2 sensor schematic wiring diagram.png | PNG | 291707 | CO2 sensor wiring diagram (not opened) |
| sensorcode/docs/co2 sensor test graph.pdf | PDF | 12190 | CO2 sensor test graph (not opened) |
| sensorcode/docs/co2 sensor test graph.png | PNG | 104670 | CO2 sensor test graph (not opened) |
| sensorcode/docs/fuse guide.png | PNG | 129699 | Fuse guide image (not opened) |
| sensorcode/docs/humidity sensor picture.jpg | JPEG | 112017 | Humidity sensor photo (not opened) |
| sensorcode/docs/humidity sensor report.docx | Word | 378796 | Humidity sensor report (not opened) |
| sensorcode/docs/humidity sensor report.pdf | PDF | 446899 | Humidity sensor report (not opened) |
| sensorcode/docs/humidity sensor schematic wiring diagram.pdf | PDF | 4054 | Humidity sensor wiring diagram (not opened) |
| sensorcode/docs/humidity sensor schematic wiring diagram.png | PNG | 164244 | Humidity sensor wiring diagram (not opened) |
| sensorcode/docs/humidity sensor test graph.pdf | PDF | 8984 | Humidity sensor test graph (not opened) |
| sensorcode/docs/humidity sensor test graph.png | PNG | 101906 | Humidity sensor test graph (not opened) |
| sensorcode/docs/pump diode breadboard wiring.pdf | PDF | 6332 | Pump flyback diode breadboard wiring (not opened) |
| sensorcode/docs/pump diode breadboard wiring.png | PNG | 96674 | Pump flyback diode breadboard wiring (not opened) |
| sensorcode/docs/pump diode guide.png | PNG | 95468 | Pump diode guide image (not opened) |
| sensorcode/docs/pump picture.jpg | JPEG | 159080 | Pump photo (not opened) |
| sensorcode/docs/pump report.docx | Word | 530272 | Pump report (not opened) |
| sensorcode/docs/pump report.pdf | PDF | 632963 | Pump report (not opened) |
| sensorcode/docs/pump schematic wiring diagram.pdf | PDF | 4110 | Pump wiring diagram (not opened) |
| sensorcode/docs/pump schematic wiring diagram.png | PNG | 155388 | Pump wiring diagram (not opened) |
| sensorcode/docs/pump test picture.jpg | JPEG | 125254 | Pump test photo (not opened) |
| sensorcode/docs/relay picture.jpg | JPEG | 78742 | Relay photo (not opened) |
| sensorcode/docs/relay report.docx | Word | 393753 | Relay report (not opened) |
| sensorcode/docs/relay report.pdf | PDF | 455124 | Relay report (not opened) |
| sensorcode/docs/relay schematic wiring diagram.pdf | PDF | 5070 | Relay wiring diagram (not opened) |
| sensorcode/docs/relay schematic wiring diagram.png | PNG | 185060 | Relay wiring diagram (not opened) |
| sensorcode/docs/relay test picture.jpg | JPEG | 124700 | Relay test photo (not opened) |
| sensorcode/docs/sensor_wiring_schematic.pdf | PDF | 7231 | Whole-sensor wiring schematic (not opened) |
| sensorcode/docs/sensor_wiring_schematic.png | PNG | 243241 | Whole-sensor wiring schematic (not opened) |
| sensorcode/docs/soil moisture sensor probe 2 test graph.pdf | PDF | 10694 | Soil probe 2 test graph (not opened) |
| sensorcode/docs/soil moisture sensor probe 2 test graph.png | PNG | 131641 | Soil probe 2 test graph (not opened) |
| sensorcode/docs/soil moisture sensor report.docx | Word | 721732 | Soil moisture sensor report (not opened) |
| sensorcode/docs/soil moisture sensor report.pdf | PDF | 789910 | Soil moisture sensor report (not opened) |
| sensorcode/docs/soil moisture sensor schematic wiring diagram.pdf | PDF | 5083 | Soil moisture wiring diagram (not opened) |
| sensorcode/docs/soil moisture sensor schematic wiring diagram.png | PNG | 280734 | Soil moisture wiring diagram (not opened) |
| sensorcode/docs/soil moisture sensor test graph.pdf | PDF | 7218 | Soil moisture test graph (not opened) |
| sensorcode/docs/soil moisture sensor test graph.png | PNG | 106219 | Soil moisture test graph (not opened) |
| sensorcode/docs/soil moisture sensor testing picture.jpg | JPEG | 88502 | Soil moisture testing photo (not opened) |
| sensorcode/docs/temperature report.docx | Word | 252553 | Temperature report (not opened) |
| sensorcode/docs/temperature report.pdf | PDF | 334722 | Temperature report (not opened) |
| sensorcode/docs/temperature sensor test graph.pdf | PDF | 2976 | Temperature test graph (not opened) |
| sensorcode/docs/temperature sensor test graph.png | PNG | 79774 | Temperature test graph (not opened) |
| sensorcode/docs/temperature wiring diagram schematic.pdf | PDF | 4871 | Temperature wiring diagram (not opened) |
| sensorcode/docs/temperature wiring diagram schematic.png | PNG | 168219 | Temperature wiring diagram (not opened) |

### thermal_study (6)

| Relative path | Type | Size | Description |
|---|---|---|---|
| thermal_study/cooling system capacity graph.pdf | PDF | 7730 | Cooling capacity graph (not opened) |
| thermal_study/cooling system capacity graph.png | PNG | 150248 | Cooling capacity graph (not opened) |
| thermal_study/cooling system temperature over time graph.pdf | PDF | 5380 | Cooling temperature over time graph (not opened) |
| thermal_study/cooling system temperature over time graph.png | PNG | 103360 | Cooling temperature over time graph (not opened) |
| thermal_study/cooling system thermal study report.docx | Word | 266632 | Cooling system thermal study report (not opened) |
| thermal_study/cooling system thermal study report.pdf | PDF | 434809 | Cooling system thermal study report (not opened) |

## 2. Inbox top level (00-inbox-raw, outside the extracted tree)

| Path | Type | Size | Description |
|---|---|---|---|
| 00-inbox-raw/handoff.md | Markdown | 3710 | Handoff note; same size as extracted/Fyp-balamand/handoff.md |
| 00-inbox-raw/hardware.md | Markdown | 3967 | Hardware note; same size as extracted root copy |
| 00-inbox-raw/plan.md | Markdown | 3420 | Plan note; same size as extracted root copy |
| 00-inbox-raw/software.md | Markdown | 4013 | Software note; same size as extracted root copy |
| 00-inbox-raw/status.md | Markdown | 3973 | Status note; same size as extracted root copy |
| 00-inbox-raw/part1-docs-camera-thermal.zip | ZIP | 2297502 | Archive, contents not listed; `file` reports first-entry uncompressed size 0 |
| 00-inbox-raw/part2-sensor-reports.zip | ZIP | 5729060 | Archive, contents not listed; `file` reports first-entry uncompressed size 455124 (equal to the size of sensorcode/docs/relay report.pdf) |
| 00-inbox-raw/part3-sensor-code-images.zip | ZIP | 3320997 | Archive, contents not listed; `file` reports first-entry uncompressed size 0 |

Zip contents were not listed (only `file` was allowed). Whether the zips match the extracted tree was not checked.

## 3. Counts

### By folder (extracted tree, 110 files)

| Folder | Files |
|---|---|
| Top level (Fyp-balamand root) | 10 |
| archive_superseded | 10 |
| camerascode | 18 |
| Claude_Wiring_Test | 5 |
| scripts/pump | 2 |
| sensorcode (code 9, docs 50) | 59 |
| thermal_study | 6 |
| **Total** | **110** |

Inbox top level: 5 markdown files and 3 zip files (8 items).

### By extension (extracted tree)

| Extension | Count |
|---|---|
| .pdf | 29 |
| .png | 19 |
| .docx | 12 |
| .jpg | 12 |
| .ino | 18 |
| .md | 11 |
| .py | 6 |
| .html | 2 |
| .txt | 1 |
| **Total** | **110** |

Sum check: 29 + 19 + 12 + 12 + 18 + 11 + 6 + 2 + 1 = 110.

## 4. Duplicates, near-duplicates and odd names

Same name in several folders:
- `live_view.html`: archive_superseded/Claude_Capture_Test/ and camerascode/. Both are 1323 bytes.
- `live_view.py`: archive_superseded/Claude_Capture_Test/ and camerascode/. Both are 2707 bytes.
- `save_photos.py`: archive_superseded/Claude_Capture_Test/ and camerascode/. Both are 1977 bytes.
- `README.md`: camerascode/ and Claude_Wiring_Test/. Different files (1331 and 3469 bytes).
- `handoff.md`, `hardware.md`, `plan.md`, `software.md`, `status.md`: in the extracted root and in 00-inbox-raw/. Sizes match. Contents were not compared byte by byte.

Same content under a different name (superseded or renamed):
- `archive_superseded/Claude_Capture_Test/Claude_Capture_Controller/Claude_Capture_Controller.ino` (3578 bytes) and `camerascode/camerascode_controller/camerascode_controller.ino` (3575 bytes).
- `archive_superseded/Claude_Capture_Test/Claude_Capture_ESP32CAM/Claude_Capture_ESP32CAM.ino` (3464 bytes) and `camerascode/camerascode_camera/camerascode_camera.ino` (3459 bytes).
- Sizes are close but not equal, so the pairs differ.

Same report in two formats (not duplicates, but one document twice):
- Report pairs in sensorcode/docs/ and thermal_study/: `.docx` plus `.pdf` of the same name. Also camerascode/docs/camerascode_datasheet.docx and .pdf.

Odd or notable names and extensions:
- Filenames with spaces and mixed case, e.g. "DS3231 RTC module data sheet.pdf", "2 soil moisture sensor picture.jpg", "fuse guide.png". Mixed styles: spaces in sensorcode/docs and component_datasheets, underscores in sensor_wiring_schematic.* and camerascode_*.
- Inconsistent naming for the same thing: `sensor_wiring_schematic` (underscores) versus "... schematic wiring diagram" (spaces) in the same folder.
- `fuse guide.png`, `pump diode guide.png`: guide images with no matching schematic or report by name.
- `archive_superseded/` holds old firmware and scripts. It is not clear from names alone which copy is current.
- `scripts/pump/pump_sch.py` reads a hard-coded `/tmp/fypdraw/...` path. It will break on another machine.
- Two `.zip` files are named `part1` to `part3`, and the inbox `.md` files are copies of the extracted root `.md` files.
- No files with unusual extensions (no .exe, .bin, .elf, .zip inside the tree). Every extension is one of the nine listed above.
