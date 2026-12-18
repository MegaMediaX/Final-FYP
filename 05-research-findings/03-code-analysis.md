# 03 Code analysis: firmware and scripts vs handoff docs

Method: static read only (Read/Grep/cat). Nothing was compiled, run, imported or uploaded. No board or serial port touched.
Code root: `/home/marven/Documents/Final-FYP/00-inbox-raw/extracted/Fyp-balamand/` (below `R/`).
Docs: `/home/marven/Documents/Final-FYP/00-inbox-raw/{status,software,hardware,plan}.md` (below `status:NN` etc.).
All line numbers are file line numbers of the file named.

## 1. File inventory

| File (under R/) | Purpose | Board | State |
|---|---|---|---|
| sensorcode/automatic_control_code/automatic_control_code.ino (520 lines) | All sensors + closed-loop relay control + serial manual commands | Sensor ESP32 (NodeMCU-32S) | Complete for steps 1-6 logic; no Wi-Fi. Current build. |
| sensorcode/all_sensors_code/all_sensors_code.ino (358) | Same sensor modules, prints `ALL,...` every 5 s, no relays | Sensor ESP32 | Complete test build, superseded by automatic_control for running |
| sensorcode/{dht22,humidity,temperature,soil_moisture,co2}_sensor_code/*.ino | One sensor each, stand-alone | Sensor ESP32 | Bench tests (modules later copied into the two sketches above). dht22 and humidity are near-duplicates |
| sensorcode/sensor_test_ds18b20, sensor_test_soil | Very early single-sensor tests (GPIO33; GPIO26/34) | Sensor ESP32 | Test, superseded (soil one handles 1 probe only) |
| camerascode/camerascode_camera/camerascode_camera.ino (109) | ESP32-CAM firmware: CAPTURE and PING over UART0, `CAM_ID` set per board | ESP32-CAM x2 | Complete for capture; never run against a controller on hardware (software.md:67) |
| camerascode/camerascode_controller/camerascode_controller.ino (116) | Camera board: on USB `c`, asks CAM1 (Serial2 16/17) and CAM2 (Serial1 25/26) for CAPTURE, streams `IMG <cam> <len>` + JPEG to laptop | Camera ESP32 (NodeMCU-32S) | Complete for capture only. No DS3231 use (header line 7), no scheduling, no Wi-Fi |
| camerascode/live_view.py, save_photos.py, live_view.html | Laptop: poll controller with `c`, write latest_CAMn.jpg / timestamped JPEGs, browser refresh page | Laptop | Complete small tools, untested with current firmware (software.md:69). Need pyserial. |
| Claude_Wiring_Test/Claude_Wiring_Test_Camera_ESP32 (193) | PASS/FAIL: DS3231 at 0x68 on 21/22, then PING/PONG on both UART links (or loopback) | Camera ESP32 | Test, valid for the camera board pins |
| Claude_Wiring_Test/Claude_Wiring_Test_ESP32CAM (126) | PASS/FAIL: PSRAM, camera init, one JPEG; answers PING only | ESP32-CAM | Test; PING-only (see section 3) |
| Claude_Wiring_Test/Claude_Wiring_Test_Sensor_ESP32 (167) | PASS/FAIL for 2x DHT11 (27, 32), DS18B20 (33), soil (34 only), CO2 PWM (36) | Sensor ESP32 | Stale test of the 4 Dec pin record; does not match the tested build (section 4) |
| Claude_Wiring_Test/Claude_Wiring_Test_Sensor_PinCheck (58) | Raw pin level sampler, same stale pins (27, 32, 33, 36, 34) | Sensor ESP32 | Stale test |
| archive_superseded/Claude_Main_UART_Monitor (50) | Receive-only monitor of both camera UARTs, no commands sent | Camera ESP32 | Superseded diagnostic; reconstructed (header lines 1-11) |
| archive_superseded/Claude_Capture_Test/* | Byte-identical copy of camerascode/ sketches and scripts (diff differs only in title comment line 1) | -- | Superseded duplicate of camerascode/ |
| scripts/pump/pump_sch.py (54) | ReportLab schematic builder; line 2 reads and `exec`s `/tmp/fypdraw/ctrl/sch.py`, which is not in the project | Laptop | Not runnable from the project as shipped (missing dependency). Document generator only |
| scripts/pump/pump_report.py (138) | python-docx pump report builder | Laptop | Document generator only |

## 2. automatic_control_code.ino in detail

### 2.1 GPIO and relay map (file lines)
- DS18B20 bus GPIO33 (49). DHT22 GPIO27, type DHT22 (125-126). Soil AO GPIO34 and GPIO35, shared probe VCC GPIO26 (174-176). MH-Z14A UART2 RX=GPIO16, TX=GPIO17, 9600 baud (251-253).
- Relays (333-336): IN1 humidifier GPIO18, IN2 fans GPIO19, IN3 pump GPIO23, IN4 cooler GPIO25.
- Polarity `RELAY_ACTIVE_LOW=false` (337): HIGH = relay ON. The comment asserts OFF when "LOW or floating"; that is a claim about the opto board, not something the code can enforce.
- Matches hardware.md:147-150 and status.md:47 exactly. Fans on one channel for both fans (hardware.md:170, status.md:34) matches line 19 of the header.

### 2.2 Thresholds and lockouts (341-355)
| Item | Code | software.md:100-106 |
|---|---|---|
| Fans ON | CO2 > 1000 or RH > 95 (417-418) | same |
| Fans OFF | CO2 < 800 (code: held ON while >= 800) and RH < 90 | same |
| Fan and humidifier min switch interval | 30 s (354) | same |
| Humidifier | ON RH < 85, OFF RH >= 90 (425-426) | same |
| Cooler | ON T > 24.0, OFF T <= 21.0, min 3 min on / 3 min off (347-353, 394-399) | same |
| Pump | 5 s pulse (350) when soil < 60 % (349), 10 min lockout (351), checked at 435-436 | same |
| Control tick | 1 s (355); sensors every 5 s, soil every 60 s (179) | not documented |
All documented thresholds match the code. CO2 is ignored for 3 min warm-up (256, 415); RH can still drive the fans during warm-up.
Cooler control temperature is the DHT22 air temperature, with the DS18B20 average only as fallback (429). software.md does not say this; the DS18B20 probes are not used when the DHT22 is healthy, and there is no cross-check between them.

### 2.3 Boot behaviour
- Relay pins are set to OFF level and made outputs first thing in `setup()` (372-378, 479). Relays off at boot: YES (matches plan.md:246 item "relays off at boot" as already done in code, though not hardware-verified).
- `manualMode = false` (359). AUTO is the default at boot: YES (software.md:94 correct; status.md:30 corroborates).
- Interval timers are pre-aged (380-381) so there is NO start-up delay: the humidifier, fans and cooler can switch on at the first control tick (first control tick at about 1 s of `millis()`; the cooler itself starts at about 2 s of `millis()`, because no valid temperature exists at the first tick: corrected from "about 1 s", see 08-control-sim/docs/findings.md R4).
- Pump: `pumpEverRun` false at boot (366, 436), so the first valid soil reading (taken about 150 ms after boot, 216-225) triggers a 5 s pulse in AUTO if soil < 60 %. The lockout is RAM only and resets on every reboot (brown-out, USB reconnect, upload). With probes in air (status.md sample shows soil1=11, soil2=0) the pump pulses after every reset and every 10 min.

### 2.4 Sensor ERR behaviour (what actually happens)
- Humidifier: OFF immediately (forced) if DHT22 invalid (424).
- Cooler: OFF immediately (forced) only if BOTH DHT22 and DS18B20 are invalid (430). If only DHT22 fails it runs on the DS18B20 average.
- Fans: forced OFF immediately only if BOTH CO2 and RH are invalid (421). If one is valid, the other being lost is ignored and the fan follows the valid one; the 30 s hold still applies.
- Pump: a new pulse needs `soilSensorOk` (435), so no pulse on ERR. A pulse already running is not cancelled (it ends by timer, 409).
- So "Any sensor ERR switches its device off" (software.md:106; header line 30) is only partly true. CO2 ERR alone does not switch the fans off; DHT22 ERR alone does not switch the cooler off.
- MANUAL mode bypasses all ERR handling (410) and all min-time rules (every manual command passes `force=true`, 451-456).

### 2.5 Serial command set (441-465, 115200 baud, line-terminated, case-insensitive via `toupper`, buffer 7 chars)
| Command | Code behaviour |
|---|---|
| `A` | `manualMode=false`, prints `MODE,AUTO` (449). The only way back to AUTO |
| `F1` / `F0` | fans on / off, forced (451-452) |
| `H1` / `H0` | humidifier on / off, forced (453-454) |
| `C1` / `C0` | cooler on / off, forced, ignores 3 min rule (455-456) |
| `P` | one pump pulse of 5 s if not already running (457) |
| `P<n>` | pulse of n s, n in 1..30 (459-461) |
| `P0` | pump off now (458); does not clear the lockout timestamp |
| anything else | prints `CMD,unknown=<text>` (462) |
Not in the code: any "manual only" command, any status/query command, any Wi-Fi/network command.

### 2.6 H0 / H1 ambiguity (software.md:92, 94)
`H0` means humidifier OFF (454). It is NOT a manual-mode command. It only acts as one by side effect: line 450 sets `manualMode = true` for every command except `A`, before the command is parsed. That includes unknown strings and stray characters (450 runs before the `else` at 462). Consequences:
- `H0` sends the board to MANUAL with fans, cooler and pump left in whatever state they had. It turns only the humidifier off. If the cooler or fans were ON they stay ON with no automatic control and no ERR protection until `A`.
- status.md:30 ("send `H0` to go to manual") works in practice but is misleading; the safe "go quiet" sequence is `F0`, `H0`, `C0`, `P0` (the last one already ends the pump). Any noise line on the USB serial also silently drops the board out of AUTO.
- software.md:92 and 94 should say: no dedicated manual command exists; any command enters manual mode; `A` returns to automatic.

### 2.7 Wi-Fi
None. A grep for wifi, WiFi.h, http, mqtt, ssid, password, token, api key across all .ino/.py/.html files returned zero hits. Wi-Fi reporting (plan.md step 7, hardware.md:133 role "Wi-Fi") is entirely unwritten.

## 3. Camera protocol

| File | Sends | Answers | Lines |
|---|---|---|---|
| camerascode_camera.ino (and archive copy) | -- | `CAPTURE` -> `CAPTURE_OK,<len>\n`+JPEG or `CAPTURE_FAIL`; `PING` -> `PONG <CAM_ID>`; boot line `READY <id> CAMERA_OK/FAIL` | 4-8, 101-108, 93 |
| camerascode_controller.ino (and archive copy) | `CAPTURE` only | -- | 49, 57, 109 |
| Claude_Wiring_Test_ESP32CAM.ino | -- | `PING` -> `PONG` only; boot prints `READY <id>` and PASS/FAIL report lines; no CAPTURE handler | 116-123 (file lines) |
| Claude_Wiring_Test_Camera_ESP32.ino | `PING` only (default mode) | -- | 27, 135, 143 |
| Claude_Main_UART_Monitor.ino | nothing (receive only) | -- | 11 |

Findings:
- status.md:44 and software.md:68 describe a conflict that the camera firmware already resolves: `camerascode_camera.ino` answers BOTH `CAPTURE` and `PING`. The conflicts are in the other pairings: (a) the capture controller sent to a wiring-test ESP32-CAM gets no reply (`ERROR CAMn no reply to CAPTURE`, controller line ~53); (b) the wiring-test controller sent to nothing but PING works with either camera firmware.
- Working pair to flash: `camerascode_camera` on both ESP32-CAMs (CAM1 and CAM2 by editing line 14) + `camerascode_controller` on the camera board. Run `Claude_Wiring_Test_Camera_ESP32` against `camerascode_camera` (its PING is supported) to check links first.
- The 4 Dec "export" in status.md:44 is the `archive_superseded/Claude_Capture_Test` copy, identical in code to `camerascode/`.
- Risks in this link: capture and boot text share UART0 with the ESP32-CAM ROM boot log (the controller flushes input at line ~45 of the controller, but a mid-capture camera reset would corrupt a frame); no framing checksum, a truncated frame is detected only by the 3 s `readBytes` stall; the laptop scripts `ser.read(length)` with the 5 s timeout and skip short frames.
- plan.md:224 says ONE ESP32-CAM on the lid; hardware.md:134 and all camera code are for TWO. Not a code bug, a design inconsistency to settle.

## 4. Mismatches with the docs

| # | Doc claim | What the code shows |
|---|---|---|
| 1 | software.md:77 libraries include RTClib / Adafruit RTClib | No sketch includes any RTC library. DS3231 is read only with raw `Wire` in the wiring test (Camera_ESP32 lines 23-64); controller sketch leaves the RTC out (header line 7) |
| 2 | software.md:70 wiring tests "for sensor board, camera board and both ESP32-CAMs" | The two sensor-board tests target the 4 Dec pin record: 2x DHT11 on GPIO27/32 (Sensor_ESP32 lines 23-32; PinCheck 18-22), CO2 by PWM on GPIO36 (Sensor_ESP32 line 27), soil on GPIO34 only. Tested build is one DHT22 on 27, CO2 on UART 16/17, two soils. Running them would give false FAILs and says nothing about the current wiring |
| 3 | software.md:113 sample `ALL,t1,t2,air=,rh=,soil1,soil2,co2` | Code prints `t1,t2,tavg,airT,rh,soil1,soil2,soil,co2,co2warm` (504-516); `CTRL` line also carries `fanWhy` (518). Doc sample is abbreviated; a laptop parser written to the doc would misparse (`air=` vs `airT=`) |
| 4 | software.md:106 and plan.md:246 "sensor ERR switches the device off" | Partly true (section 2.4) |
| 5 | software.md:94 / status.md:30 "H0 goes to manual" | `H0` is humidifier off; manual is a side effect of any command (section 2.6) |
| 6 | software.md:102 fans "at least 30 s between switches" | True in AUTO; forced commands and the "both sensors lost" path bypass it |
| 7 | hardware.md:133 sensor board role includes Wi-Fi | No Wi-Fi code |
| 8 | status.md:17 / software.md:64 all_sensors header Adafruit DHT | Correct; `DHT.h` also needs Adafruit Unified Sensor (dht22 sketch header line 7) |
| 9 | Baud | 115200 USB and camera UART in all sketches, 9600 for MH-Z14A: consistent with software.md:79 |
| 10 | Pins and thresholds | Match hardware.md:138-150 and software.md:100-105 for automatic_control_code (sections 2.1, 2.2) |
| 11 | plan.md:234 step 4 pass test "10 min lockout works in auto mode" vs status.md:23 "water flowed on a 5 s pulse" | Lockout is coded (436) but status.md records no lockout evidence |
| 12 | software.md:73-79 core 2.0.17, OneWire 2.3.8, DallasTemperature 4.0.6 | Same versions in sketch headers (automatic_control_code lines 5-6) |

## 5. Risks

Safety / robustness (priority order):
1. Pump pulses at every boot in AUTO and has no dry-run protection. No water-level input exists, the lockout does not survive reset, and probes in air read ~0 %. Manual `P<n>` allows up to 30 s (459). Status.md:31 and plan.md:264 acknowledge the dry-run risk but only by procedure. Suggested: persistent or boot-delayed lockout, boot-time AUTO pump hold-off, cap, and a level float on a spare GPIO.
2. Fail-safe is incomplete and bypassed in manual (2.4). A stray serial line (or `H0`) leaves cooler/fans/pump frozen in their last state with no sensor-ERR cutoff. For the 14-16 A Peltier path that is the worst case. No watchdog, no mains-loss input, no automatic return to AUTO after a timeout.
3. Cooler can start at boot with no delay and the cooler min-off timer is pre-aged (381), so a reboot loop can cycle the 30 A relay. Min 3 min applies only in AUTO and not after reset.
4. No fan or humidifier boot soak: humidifier can start at first tick; no interlock between CO2 fan bursts and the humidifier (plan.md:256 known design flaw; code still continuous-hysteresis).
5. Relay polarity: code is active-high (337) and matches the board jumpers per hardware.md:174, but "floating = off" is asserted in a comment, not tested. During ESP32 reset GPIO18/19/23/25 float briefly. Verify on the bench with the 30 A relay disconnected.
6. Single temperature path: DHT22 reading is trusted over the DS18B20 probes with no plausibility check; DHT22 near mist is a known fogging risk (plan.md:261).
7. Blocking delays: none in `loop()`. Only `delay(500)` in `setup()` (481). DS18B20, DHT, soil settle and CO2 are all non-blocking state machines. Soil takes 20 `analogRead`s in one pass (about ms). Camera controller: `delay(1)` polling and up to 5 s waits per camera are blocking but it is a stand-alone board.
8. Input handling: 7-char buffer silently truncates; unknown input still toggles manual mode (450).

Secrets: none found. Grep for wifi/ssid/password/token/api key/http over all .ino, .py and .html returned no matches; no Wi-Fi credentials, tokens or URLs exist in code. (Only code was searched, not the .md/.txt docs.)

Other:
- scripts/pump/pump_sch.py line 2 `exec`s a file from `/tmp`; treat as untrusted if ever run, and it will fail as the file is absent.
- live_view.html is a static page loading `photos/latest_CAMn.jpg` (relative path, no network).

## 6. Code present vs missing for plan.md steps 2-8

| Step | Code present | Missing |
|---|---|---|
| 1 Relay click | Done, F1/F0 H1/H0 C1/C0 P cover it | -- |
| 2 Fans CH2 | `F1`/`F0`, fan control logic (384-388, 414-421) | Hardware wiring, diode, fuse; no test script, serial log only |
| 3 Humidifier CH1 | `H1`/`H0`, logic 424-426 | Hardware; water-level/float input; no mist-aware sensor handling |
| 4 Pump CH3 | Pulse, lockout, manual P, P0 (400-409, 435-438, 457-461) | Boot-pulse guard, dry-run guard, lockout persistence; lockout evidence |
| 5 Cooler CH4 | Logic with min on/off (394-399, 429-432), `C1`/`C0` | Current measurement, thermal interlocks with hot/cold-side fans, over-temperature or stuck-on watchdog, pull-down test logger |
| 6 All auto, long run | Whole loop already in automatic_control_code | Data logging (serial output only; no laptop logger script for sensors), run-length verification, CO2-driven burst rule (plan.md:256 not coded), watchdog |
| 7 Wi-Fi reporting | Nothing | WiFi/STA code, MQTT/HTTP or web server, JSON status, offline-safe behaviour (control already needs no network), credential handling outside source |
| 8 Pull-down test | Nothing specific | Logger and plotting (only the thermal study docs exist in thermal_study/) |
| Camera / mold (plan.md:243-244, 247-248) | Controller and camera sketches, laptop capture scripts | Sensor board to camera board link (none; boards are separate), scheduled capture (controller only reacts to `c`), DS3231 timestamps in sketches, mold detection (grid cells, RGB compare, log), lid-fogging and lens-hole work |
| Fail-safes (plan.md:246) | Relays off at boot; ERR cutoff partly | Mains-loss detect, battery shut-off, Wi-Fi-loss rule (moot until Wi-Fi exists), manual-mode timeout |

## Top findings
1. `H0` is "humidifier off" and only enters manual mode as a side effect of every non-`A` command (automatic_control_code.ino:450, 454); it freezes the other actuators with no fail-safe. Fix the docs and add an explicit mode command.
2. AUTO is default at boot, relays off at boot, but the pump pulses at the first soil read after every reset (436, 366) with no dry-run guard, and "sensor ERR switches device off" is only true when both redundant sensors fail (421, 430).
3. No Wi-Fi code exists at all (step 7 unwritten). Camera protocol: `camerascode_camera` answers both CAPTURE and PING, the real mismatch is the PING-only wiring-test camera sketch vs the CAPTURE-only controller; the two sensor-board wiring tests still test the stale DHT11/GPIO36 pin record.
