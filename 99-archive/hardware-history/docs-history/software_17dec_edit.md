# Software: code, commands and thresholds

Last updated: 17 Dec 2026.

## Code files

| Path | What it does | State |
|---|---|---|
| `sensorcode/all_sensors_code/all_sensors_code.ino` | Reads all sensors and prints one `ALL,...` line every 5 s | Passed. Earlier build. |
| `sensorcode/automatic_control_code/automatic_control_code.ino` | all_sensors_code plus the control module (relays, thresholds, pump pulse, cooler sequence, manual serial commands) | Uploaded 11 Dec. Updated 15 Dec (pump pulse) and 16 Dec (cooler, CH4 to CH6). Running on the sensor board. |
| `sensorcode/dht22_sensor_code`, `co2_sensor_code`, `temperature_sensor_code`, `humidity_sensor_code`, `soil_moisture_sensor_code`, `sensor_test_*` | One sensor each | Bench tests used to pass each sensor. |
| `camerascode/camerascode_camera/camerascode_camera.ino` | ESP32-CAM capture firmware | Photo into RAM demonstrated. Controller-triggered capture pending. |
| `camerascode/camerascode_controller/camerascode_controller.ino` | Camera board v2 (17 Dec): photo pair on a DS3231 schedule, interval set with `INT <min>` and kept in flash, JPEG check and one retry, commands CAP, CAP1, CAP2, PING1, PING2, AUTO ON/OFF, TIME, STATUS | CAPTURE protocol unchanged. Not compiled or tested on hardware. |
| `camerascode/mushroom_status.py` + `mushroom_status.json` | Laptop: colour classes per pixel, grid-cell labels, pair status (OK, NO_MUSHROOMS, WARN_BROWNING, WARN_YELLOWING, ALERT_MOLD), CSV log, annotated photo | Checked on synthetic images only. Thresholds to calibrate from real photos. Needs Pillow. |
| `camerascode/live_view.py`, `save_photos.py`, `live_view.html` | Laptop scripts. save_photos.py v2 (17 Dec) listens for scheduled pairs, saves them by date, `--interval`, `--cam 1`, `--analyse` | Untested on hardware |
| `Claude_Wiring_Test/` | Test sketches for sensor board, camera board and both ESP32-CAMs, with PASS/FAIL lines | Compiled on the PC against esp32 2.0.17. Not yet run on hardware. |
| `scripts/pump/` | Python that builds the pump report and schematic | Used to generate documents |
| `archive_superseded/` | Old two-board capture and UART sketches | Do not use for the current build |

## Board and library setup

- Core: esp32:esp32 version 2.0.17.
- Sensor and camera boards: `esp32:esp32:nodemcu-32s`. ESP32-CAM: `esp32:esp32:esp32cam`.
- Libraries: OneWire 2.3.8, DallasTemperature 4.0.6, DHT sensor library, RTClib.
- Build tool: the Arduino IDE's bundled arduino-cli. Close the IDE's Serial Monitor before uploading, or the port is busy.
- Port: CH340 at 115200 baud (COM5 on the build PC). Check which board is connected before any upload.
- Do not compile or upload unless Ameer asks.

## Serial commands (sensor board)

| Command | Action |
|---|---|
| `F1` / `F0` | Chamber fans on / off (CH2) |
| `H1` / `H0` | Humidifier on / off (CH1). `H0` is also used as the manual-mode command in the 15-16 Dec tests. Check the command table in the sketch before relying on it for anything else. |
| `C1` / `C0` | Cooler on / off, full sequence |
| `CF1` / `CF0` | Cooler hot-side fans (CH4) on / off |
| `CA1` / `CA0` | TEC half 1 (CH5) on / off. Only with the fans on. |
| `CB1` / `CB0` | TEC half 2 (CH6) on / off. Only with the fans on. |
| `P` | One pump pulse (5 s as tested) |
| `P<n>` | Pump pulse of n seconds (1-30) |
| `P0` | Stop pump |
| `A` | Automatic mode |

The board starts in automatic mode. Send the manual-mode command first if you do not want relays to switch on by themselves.

Cooler sequence (automatic, as written): fans on, TEC half 1 on for 10 s, then TEC half 2 for 2 s. Both TEC halves go off first, then the fans run on for 60 s. A TEC relay is on only while the fans are on. The status line shows `cfan`, `tec1` and `tec2`.

## Control thresholds

These are the current targets for the 18-25 °C range. The code is the source of truth. Check it before changing any value.

| Item | ON when | OFF when | Other rule |
|---|---|---|---|
| Chamber fans | CO2 above 1000 ppm, or RH above 95 % | CO2 below 800 ppm and RH below 90 % | At least 30 s between switches |
| Humidifier | RH below 85 % | RH 90 % or more | At least 30 s between switches |
| Cooler | Temperature above 24 °C | Temperature 21 °C or below | Minimum 3 min on and 3 min off |
| Pump | Soil below 60 % | After a 5 s pulse | 10 min lockout between pulses. A 10 s pulse is proposed, not yet tested. |
| Any sensor ERR | (device off) | | A sensor error switches its device off |

Fan and humidifier rules in the fruiting stage will change to CO2-driven bursts (see plan.md, design flaws).

## Sample output (16 Dec)

```
ALL,t1=14.0,t2=13.8,air=14.9,rh=66,soil1=11,soil2=0,co2=660
CTRL,mode=AUTO,fan=0,hum=1,cool=0,pump=0
```

`t1=ERR` means probe 1 gave no reading. Check the GPIO33 wire and the pull-up.

## Still to do in software

- Steps 2 to 8 of plan.md: fans, humidifier, cooler in automatic mode, full automatic run, Wi-Fi reporting, pull-down test.
- Camera controller v2 and laptop scripts: test Camera 1 alone, then Camera 2, then both on the schedule.
- Calibrate mushroom_status.json from real photos of the box.
- Fail-safes at boot and on mains loss.
