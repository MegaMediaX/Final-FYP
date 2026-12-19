# Software (updated 19 Dec 2026, evening)

> **Update, 19 Dec night:** the sketches now use the new CH2/CH3 pins (pump GPIO19, fans GPIO23), with safety, soil-probe, temperature-probe and camera fixes. Everything compiles; **nothing has been uploaded or tested on hardware**. Older notes below about the old map in the code no longer apply to the source. Boards still run the old firmware. `automatic_control_code` is now blocked from compiling; manual mode is unchanged and still skips the safety cut-offs.

> **Relay map mismatch (19 Dec evening).** The hardware now has the pump on CH2 (GPIO19) and the chamber fans on CH3 (GPIO23) (`hardware.md`). `heat_cool_control_code`, `fan_control_code`, both Blynk sketches and `20-iot/sketch/fyp_iot_client` still drive fans on GPIO19 and the pump on GPIO23 (checked in the code). Uploading any of them would run the pump when the fans should run. Only `relay_sequence_test` (new, compiles, **never uploaded or run**) uses the new map. The code has not been changed yet.

Core esp32 2.0.17. FQBN `esp32:esp32:nodemcu-32s` and `esp32:esp32:esp32cam`. Libraries: OneWire 2.3.8, DallasTemperature 4.0.6, DHT, RTClib, Blynk 1.4.0. The port is COM5 at 115200.

## Code files

| File (under `claude_output/`) | What | State |
|---|---|---|
| `sensorcode/heat_cool_control_code/` | **Newest main sensor-board code** (19 Dec): automatic_control_code + heat/cool module | Logic checked in a PC simulation. **Compiles (core 2.0.17, 19 Dec); never run on hardware.** Old CH2/CH3 map. Not uploaded |
| `iot/blynk_sensor_board/` | 18 Dec main code + float (threshold 2000, 3-read debounce, closed = OK) + Blynk V0-V9 and 5 alerts | Compiled 18 Dec. **Outdated:** no heater, no fan bursts. Not uploaded |
| `iot/blynk_camera_board/` | Controller v2.1 + Blynk V0-V7, `MSTATUS` | Compiled. Not uploaded |
| `iot/laptop/save_photos.py` | v3, `--analyse` sends the status to the board | Not run |
| `sensorcode/fan_control_code/` | CO2 > 1000 → 30 s ON / 120 s pause until < 800. T > 26 or RH > 95 → continuous | Standalone |
| `sensorcode/humidifier_control_code/` | 85/90 % RH, 95 % hard OFF, 30 s min on/off, 15 min max-on + 5 min rest, fault after 3 trips (`HR` clears) | Standalone |
| `sensorcode/water_level_calibration/` | Read-only float test + `water_level_calibration_result.md` | Reference |
| (PC) 19 Dec sensor-only test sketch | Reads every sensor every 3 s, all relays LOW | Was on the board earlier on 19 Dec |
| (PC) `relay_channel_test` | Older single-channel relay test | **On the sensor board now (19 Dec evening)** |
| `sensorcode/relay_sequence_test/` | Steps through the relays with the **new** map | Compiles. Never uploaded or run |
| `camerascode/camerascode_controller/` | v2.1: schedule (DS3231, `INT`), CH5 light (GPIO27) 2 s before capture. Tested 19 Dec: PING CAM1/CAM2 OK, RTC OK, schedule OFF, photos captured with the light on | On the camera board |
| `camerascode/camerascode_camera/` | v2: AWB/AEC/AGC locked, AEC_VALUE 120 | On both cameras |
| `camerascode/mushroom_status.py` + `.json` | 16 x 12 grid, `--white-cal`, wb_gains per camera, mold_v_min 0.45, green/blue_s_min 0.30 | Works on white paper. The PC copy in `Desktop\claude_output\camerascode_v2\laptop\` is the one in use |
| `scripts/<part>/` | python-docx report builders + reportlab schematics | Rebuild the reports from these |
| `original_handoff_17dec/sensorcode/*` | Older single-sensor sketches, the 16 Dec automatic_control_code, wiring tests | Reference |

## Control (heat_cool_control_code)
- **Fans:** ON at CO2 > 1000 or RH > 95. OFF at CO2 < 800 and RH < 90. At least 30 s between switches.
- **Humidifier:** ON below 85 % RH, OFF at 90 % or above.
- **Cooling (CH4 fans + CH7):** ON above 25.0 °C, OFF at 18.0 °C or below. Minimum 3 min on and 3 min off.
- **Heating (CH4 fans + CH6):** ON below 18.0 °C, OFF at 20.0 °C or above. Runs at most 5 min, then rests 3 min.
- **Cooling and heating together:** never both ON, and a **10 min wait** before changing mode.
- **Control temperature:** the DS18B20 average (`tavg`), with the DHT22 as backup.
- **Alerts:** above 27 °C the heater goes OFF and `ALERT,HIGH_TEMP` prints. Below 16 °C for 10 min, `ALERT,LOW_TEMP` prints.
- **Pump:** 5 s pulse when soil < 60 %, then a 10 min lockout.
- **Fail-safe:** a sensor error switches its device OFF. The board boots in AUTO.

**Serial commands:**
- `F1/F0` fans, `H1/H0` humidifier, `P` / `P<n>` / `P0` pump
- `C1/C0` cooling, `HT1/HT0` heating, `CF1/CF0` cooler fans
- `CA1/CA0` and `CB1/CB0` TEC halves (they need the fans on and are interlocked)
- `A` returns to auto

**Camera board:** `CAP`, `CAP1`, `CAP2`, `PING1`, `PING2`, `AUTO ON/OFF`, `INT <min>`, `LIGHT ON/OFF`, `TIME`, `STATUS`.

**Output line format:** `ALL,t1=..,t2=..,tavg=..,airT=..,rh=..,soil1=..,soil2=..,soil=..,co2=..,co2warm=..` and `CTRL,mode=AUTO,fan=..,hum=..,cool=..,heat=..,cfan=..,tec1=..,tec2=..,pump=..,tmode=..,tctl=..`

## Known gaps to fix before the automatic run
1. **No water-low interlock** in any main sketch. The float only drives the Blynk alert, so the pump and humidifier could run dry.
2. **heat_cool_control_code has none of these:** the float module, the fan bursts, the humidifier max-on, Blynk.
3. **The Blynk sketch has to be rebuilt** on top of the merged code (step 5 of `plan.md`).
4. **Old relay map** in every control sketch (see the note at the top).
5. **Manual mode drops the heater safety** (`heat_cool_control_code`, `ctrlUpdate` returns early in manual): no 5 min heater limit, no over-temperature cut-off, no sensor-failure shut-off while in manual. `manualMode` is set before the command is checked, so a mistyped command also leaves auto.
6. **No water-low interlock and no daily cap on the pump** in `heat_cool_control_code` (no float input at all).
7. **Blynk sensor sketch:** in cooling it switches both TEC relays (GPIO13 and GPIO14) on, which on the new wiring is cooling and heating at once. It has no heating mode. A compile error (`'Alert' was not declared`, from the struct used in an auto-generated prototype) was reported by the 19 Dec review; not re-checked here.
8. **`20-iot/sketch/fyp_iot_client`:** old CH2/CH3 map and it never drives GPIO13/14 (no heating or cooling).
9. **Laptop scripts:** `mushroom_status.analyse_pair` gives a pair status from one camera if the other photo is missing, so OK can be reported with a camera down; colour cannot tell white mould from white caps. `save_photos.py` reads each photo with a 5 s serial timeout, so photos above about 55 KB at 115200 baud would be dropped (today's photos were about 17 KB).
10. **`07-mold-detection/06-integration/frame_reader.py`:** its header pattern expects `IMG CAM1 <len>` at the end of the line, so it rejects the board's current line `IMG CAM1 17297 20261219_191529` (with time stamp).

## Blynk (see `claude_output/iot/README.md`)
- **Free plan:** 5 devices, 100k messages a month, 5 events per template, 1 week of history.
- **Sensor template "Mushroom box":**
  - V0-V9: temperature, RH, CO2, water, status, manual, fans, humidifier, cooler, pump.
  - Events: `co2_high` (> 1500 ppm, 10 min), `temp_out_of_range` (< 18 or > 26 °C, 15 min), `rh_low` (< 80 %, 15 min), `water_low` (1 min), `sensor_error` (2 min).
- **Camera template:** V0-V7, with events `cam_warn`, `cam_alert` and `camera_fault`.
- **Manual mode:** phone switches work only in Manual, with the same timers. The board returns to Auto after 30 min without Blynk.
- **Secrets:** tokens and Wi-Fi details go in each `secrets.h` on the PC, never in chat.
- **IoT report:** not written. It needs Blynk running: screenshots, the serial log with `wifi=1 blynk=1`, alert tests, and message usage.
