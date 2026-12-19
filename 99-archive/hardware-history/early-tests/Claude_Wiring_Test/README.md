# FYP wiring test code (Claude_Wiring_Test)

Built from the record `FYP_Components_and_Connection_Pins_as_received.txt` (4 Dec 2026).

## Assumption

The 4 Dec design brief describes one ESP32-CAM above the lid, but the connection record lists two
AI-Thinker ESP32-CAMs (Camera 1 and Camera 2) on UART links. These tests follow the record: two cameras,
DS3231 on the camera ESP32, and the sensor ESP32 for DHT11, DS18B20, soil and MH-Z14A. If the build
is the single-camera brief, flash only one camera and skip its link test.

## Files

| Folder | Flash to | Board in Arduino IDE |
|---|---|---|
| `Claude_Wiring_Test_Sensor_ESP32/` | Sensor ESP32 (NodeMCU-32S) | NodeMCU-32S |
| `Claude_Wiring_Test_Camera_ESP32/` | Camera ESP32 (NodeMCU-32S) | NodeMCU-32S |
| `Claude_Wiring_Test_ESP32CAM/` | Camera 1 and Camera 2 (set `CAM_ID` for each) | AI Thinker ESP32-CAM |

## Libraries

- Sensor test: "DHT sensor library" (Adafruit), "OneWire" (Paul Stoffregen), "DallasTemperature" (Miles Burton).
- Camera controller test and ESP32-CAM test: no extra libraries (core only).
- Core: esp32 by Espressif 2.0.17 (the version recorded on the PC).

## What each test checks

**Sensor ESP32** (one PASS/FAIL line each):
1. DHT11 #1 on GPIO27: readable temperature and humidity.
2. DHT11 #2 on GPIO32: same.
3. DS18B20 bus on GPIO33: finds 2 probes (`EXPECTED_DS18B20`), prints each address, valid temperature.
4. Soil AO on GPIO34: not stuck at 0 or 4095. Move the probe between air and water to confirm it changes.
5. MH-Z14A PWM on GPIO36: PWM cycle about 1 s, CO2 in ppm. Run after about 3 minutes of warm-up.

**Camera ESP32**:
1. DS3231 on SDA=P21, SCL=P22: ACK at 0x68, oscillator running, time advances about 2 s.
2. Camera 1 link on RX=P16, TX=P17 (Serial2): PING should get PONG back.
3. Camera 2 link on RX=P25, TX=P26 (Serial1): same.
   - `LINK_TEST_MODE = LINK_TEST_MODE_LOOPBACK` instead: unplug the cameras, join P17 to P16 and P26 to P25 with
     jumpers, and expect the exact echo. This checks the controller's own UART pins.

**ESP32-CAM** (each camera):
1. PSRAM found.
2. Camera init with the AI-Thinker pin map.
3. One JPEG capture, checked for a size over 1000 bytes and a JPEG header.
4. Answers `PING` with `PONG CAM1` or `PONG CAM2`.

## How to run

1. Flash `Claude_Wiring_Test_ESP32CAM` to Camera 1 with `CAM_ID "CAM1"`, and to Camera 2 with `CAM_ID "CAM2"`.
   Put IO0 to GND and reset to flash, then remove the IO0 jumper and reset to run.
2. Flash `Claude_Wiring_Test_Camera_ESP32` to the camera controller. Open the Serial Monitor at 115200.
3. Read the PASS/FAIL lines. Each FAIL line names the wire to check.
4. Flash `Claude_Wiring_Test_Sensor_ESP32` to the sensor board and do the same.
5. For the loopback check, set `LINK_TEST_MODE` to loopback, power off the cameras, add the two jumpers, and run again.

Remove the EN-to-GND and IO0-to-GND jumpers before normal operation, as the record says.

## Compile

Compile on the PC (the cloud container cannot fetch the ESP32 core):

```
arduino-cli compile --fqbn esp32:esp32:nodemcu-32s "Claude_Wiring_Test_Sensor_ESP32"
arduino-cli compile --fqbn esp32:esp32:nodemcu-32s "Claude_Wiring_Test_Camera_ESP32"
arduino-cli compile --fqbn esp32:esp32:esp32cam "Claude_Wiring_Test_ESP32CAM"
```

Status: these sketches were written but **not compiled or run** in this session, because the cloud
container cannot fetch the ESP32 core or the libraries. They need a compile and a hardware run on the PC.
