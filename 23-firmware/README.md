# 23-firmware: board code (hardware owner: Ameer)

> **Latest (19 Dec, late):** `heat_cool_control_code` is uploaded to the sensor board and running, with a 16x2 I2C LCD (15 s per screen). Probes, DHT22, CO2 and both soil probes read; the humidifier switched on automatically. The float check is **switched off** (float not working), so the pump and humidifier can run dry. Fans, cooling and heating are not yet tested on automatic. The camera fixes are not uploaded. This replaces older "nothing uploaded" notes.

> **Update, 19 Dec night:** the sketches now use the new CH2/CH3 pins (pump GPIO19, fans GPIO23), with safety, soil-probe, temperature-probe and camera fixes. Everything compiles; **nothing has been uploaded or tested on hardware**. Older notes below about the old map in the code no longer apply to the source. Boards still run the old firmware. `automatic_control_code` is now blocked from compiling; manual mode is unchanged and still skips the safety cut-offs.

State on 19 December 2026. Code for the real boards. Not every sketch here has run on them. Board status: `03-status-and-progress/status-2026-12-19-hardware.md`.

Toolchain: Arduino core `esp32:esp32` 2.0.17. FQBN `esp32:esp32:nodemcu-32s` for both NodeMCU-32S boards, `esp32:esp32:esp32cam` for the cameras. Libraries: OneWire 2.3.8, DallasTemperature 4.0.6, DHT sensor library (Adafruit), RTClib, Blynk 1.4.0.

## Relay map (19 December, newest)

| Relay | Load | ESP32 pin |
|---|---|---|
| CH1 | Humidifier, 5 V | GPIO18 |
| CH2 | **Pump**, 5 V | GPIO19 |
| CH3 | **Chamber fans**, 12 V | GPIO23 |
| CH4 | Cooler hot-side fans, 12 V | GPIO25 |
| CH5 | LED strips, 12 V | GPIO27 on the **camera** board (IN5) |
| CH6 | TEC C+D, reversed polarity: heating | GPIO14 |
| CH7 | TEC A+B: cooling | GPIO13 |
| CH8 | Not used | |

CH2 and CH3 swapped loads on 19 December. We assume IN2 and IN3 stayed on GPIO19 and GPIO23 (not confirmed). Check the wiring before a test.

## WARNING: old CH2/CH3 map

These still treat GPIO19 as the fans and GPIO23 as the pump. **On the new wiring they run the pump when they mean to run the fans.** Do not upload or use them until the pins are changed:

- `heat_cool_control_code`, `fan_control_code`, `automatic_control_code`
- `relay_channel_test` (key `2` runs the pump for up to 10 s)
- `blynk-iot/blynk_sensor_board`
- `tests/fans_test/fans_manual_test_1min.ps1` (`F1` runs the pump for 60 s)

The control logic was not changed. Old test results for "CH2 fans" were taken before the swap.

## sensor-board/ (NodeMCU-32S: sensors, relays, Wi-Fi)

| Sketch | What it is | State |
|---|---|---|
| `relay_sequence_test/` | One relay at a time, 45 s gaps, starts on `G`. **New map** | Compiles; not uploaded or run |
| `relay_channel_test/` | Manual one-channel test, keys `1`-`7`. Old map | **On the board now** |
| `heat_cool_control_code/` | **Newest main control code**: cooling (CH7) and heating (CH6), never together. Old CH2/CH3 map | Compiles (core 2.0.17); never run on hardware |
| `fan_control_code/` | Chamber fans with CO2 bursts. Old CH2/CH3 map | Manual test passed 17 Dec (old wiring). To merge into the main code |
| `humidifier_control_code/` | Humidifier (CH1) max-on / rest / fault logic | Manual test passed 17 Dec. To merge into the main code |
| `water_level_calibration/` | Float switch (GPIO36) check, with its result notes | Bench pass 18 Dec; in-box lift test open |
| `sensor_only_check/` | All sensors every 3 s, every relay held OFF | Used for the 19 Dec in-box check |
| `automatic_control_code/` | Older main code (16 Dec), the one `18-firmware-sim/` simulated. Old map | Superseded by `heat_cool_control_code` |
| `all_sensors_code/`, `dht22_sensor_code/`, `humidity_sensor_code/`, `temperature_sensor_code/`, `soil_moisture_sensor_code/`, `sensor_test_soil/`, `co2_sensor_code/` | Single-part tests from 10 Dec | Passed; kept as each report's code |
| `tests/` | Manual 1-minute test scripts for the fans and humidifier, and the report test sections | Run 17 Dec |

Open safety problems (not fixed):

- Manual mode skips the heater time limit, the over-temperature cut-off and the sensor-failure shutoff. A mistyped command also enters manual mode.
- No fuses, watchdog or thermal cut-out are fitted.
- The pump has no water-low stop and no daily limit.

Still to do: change the CH2/CH3 pins, fix the points above, and merge the fan bursts, humidifier logic and float switch into the main code.

## camera-board/ (NodeMCU-32S controller, 2 x ESP32-CAM, DS3231, LED strips on CH5)

- `camerascode_controller/`: controller v2.1 (schedule, `INT`, light). On the board, schedule OFF. On 19 Dec both cameras answered `PING`, the clock was OK and photos were taken with the light.
- `camerascode_camera/`: ESP32-CAM firmware v2 (colour lock, AEC 120). On camera 1. `camerascode_camera_cam2/` is the same sketch with `CAM_ID` set to `CAM2`, for camera 2. Camera 2 is mounted upside down; `save_photos.py` turns its photos 180 degrees (the firmware does not flip them).
- `mushroom_status.py` + `mushroom_status.json`: laptop colour check and its calibration. Tried on white paper; real mushrooms not tested. It can report OK with a camera missing, and cannot tell white mould from white caps.
- `save_photos.py`, `live_view.py`, `live_view.html`: laptop photo saving and live view. The 5 s timeout in `save_photos.py` can drop large photos.
- `calibration-photos/`: white-paper and light tests from 17-18 Dec, with `status_log.csv`.

## blynk-iot/ (Wi-Fi reporting)

Blynk sketches for both boards and a laptop photo saver. **Outdated, not uploaded, do not use the sensor sketch:** it does not compile (`'Alert' was not declared`, checked 19 Dec), it has the old CH2/CH3 map, and when cooling it switches CH6 (heating) and CH7 (cooling) together. It also has no float flip and no fan bursts. There is no Blynk account yet. `secrets.h` holds placeholders only: **never commit real Wi-Fi or Blynk values to this public repo.** Setup steps are in `blynk-iot/README.md`.

Before any upload to the sensor board: switch the 12 V supply OFF (the relay pins float during an upload).
