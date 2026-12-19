# Status (updated 19 Dec 2026, 16:15 UTC; evening update below)

> **Latest (19 Dec, late):** `heat_cool_control_code` is uploaded to the sensor board and running, with a 16x2 I2C LCD (15 s per screen). Probes, DHT22, CO2 and both soil probes read; the humidifier switched on automatically. The float check is **switched off** (float not working), so the pump and humidifier can run dry. Fans, cooling and heating are not yet tested on automatic. The camera fixes are not uploaded. This replaces older "nothing uploaded" notes.

> **Update, 19 Dec night:** the sketches now use the new CH2/CH3 pins (pump GPIO19, fans GPIO23), with safety, soil-probe, temperature-probe and camera fixes. Everything compiles; **nothing has been uploaded or tested on hardware**. Older notes below about the old map in the code no longer apply to the source. Boards still run the old firmware. `automatic_control_code` is now blocked from compiling; manual mode is unchanged and still skips the safety cut-offs.

## Evening update (19 Dec)

- **Relay map changed:** pump CH2 (GPIO19), chamber fans CH3 (GPIO23), LED strips CH5 (camera GPIO27), TEC C+D heating CH6, TEC A+B cooling CH7, CH8 unused. 12 V enters COM5. Full table: `01-project-overview/hardware.md`. Diagram redrawn (Rev D). It is assumed, not confirmed, that IN2/IN3 stayed on GPIO19/23.
- **Code lags the wiring:** `heat_cool_control_code` and the fan, Blynk and `20-iot` sketches still put the fans on GPIO19 and the pump on GPIO23. Do not upload them. `relay_sequence_test` uses the new map; it compiles but was never uploaded or run. Code: `23-firmware/`.
- **Sensor board (port COM5):** now holds the older `relay_channel_test` sketch, not the sensor-only sketch.
- **Camera board test passed:** PING CAM1 and CAM2 OK, RTC OK, schedule OFF, photos taken with the CH5 light on (light confirmed working in the photos).
- **Open problems:** listed in `01-project-overview/software.md` (known gaps 4-10) and in step 0 of the plan. None are fixed. No fuses, watchdog or thermal cut-out are fitted. The bare box (no foam) is not expected to hold 18 °C in a warm room (thermal study estimate, not measured).
- **Port:** the boards show up as COM5 on this PC. Ameer's `docs/status.md` says COM7; that is not what is seen.

The sections below are the 16:15 state. Where they name channels, read the new map above.

## Summary

Every sensor passed its check inside the finished box on 19 Dec, except the float switch, which reads 0 and is untested in the box. The actuators were each tested on their own on 17 Dec. The heater and cooler (Peltier) logic is written but untested on hardware. The whole system has not yet run in automatic mode. Fuses and capacitors are **not fitted**. The Blynk code is written but not uploaded, and it needs updating first.

## Board state now

- **Sensor board (COM5):** runs a **sensor-only test sketch** uploaded 19 Dec. It holds every relay pin LOW (OFF) and prints all sensors every 3 s. That sketch is on the PC, next to its log, in the folder used by the 19 Dec check under `Desktop\claude_output`. The main control code must be uploaded again before any automatic run.
- **Camera board:** runs controller v2.1 (schedule, `INT`, light on GPIO27, now CH5). The schedule is OFF (AUTO OFF, saved in flash).
- **Both ESP32-CAMs:** run firmware v2 (colour lock, AEC 120).
- **Sensor-only test sketch path:** `pc_desktop_claude_output\sensorcode\sensor_only_check\sensor_only_check.ino` (copy of `Desktop\claude_output\sensorcode\sensor_only_check\`).

## By part

| Part | Pin / channel | State |
|---|---|---|
| DHT22 | GPIO27 | **Pass in box 19 Dec** (21.9 °C, 41 % RH) |
| DS18B20 x2 | GPIO33, 4.7 kΩ to 3V3 | **Pass in box 19 Dec** (20.6 / 21.2 °C). Readings of 12-18 °C before the GND fix were noise |
| MH-Z14A CO2 | UART 16/17, 5 V from buck | **Pass in box 19 Dec** (500 ppm during warm-up, then about 900-1100). Needs the 12 V supply on, because it takes 5 V from the buck |
| Soil probe 1 | AO GPIO34 | **Pass 19 Dec** (4095 in air, about 2,500 / 56 % half in water) |
| Soil probe 2 | AO GPIO35 | **Pass 19 Dec after reseating its wire** (about 2,745 / 57 % half in water). The user considered moving it to GPIO32, then stopped. It stays on 35 |
| Float switch | GPIO36 (SVP), 560 Ω to GND | Passed on the bench 18 Dec (4095 / 0). **In the box 19 Dec it reads 0 and the lift test is not done.** The re-test after the float flip is also open |
| Relay board | CH1-CH7 | Works. **Looping on 19 Dec fixed** (missing ESP32 GND). It still blips about 2 s at power-up (see the problems below) |
| Humidifier | CH1, 5 V | Manual pass 17 Dec. Closed-box RH run open |
| Chamber fans | CH3 (was CH2), 12 V | Manual pass 17 Dec (CO2 910 → 797 ppm in 60 s). Wire nets fitted on intake and exhaust |
| Pump | CH2 (was CH3); 5 V on the new map, 12 V per the 18 Dec decision: check | Passed at 5 V on 15 Dec. **12 V re-test open** (check every sprinkler hole) |
| Cooler hot-side fans x4 | CH4, 12 V | Wired, and they ran during the 19 Dec power-up blip |
| TEC half 1 (A+B), cooling | CH7 (was CH5) | Short runs passed 16 Dec. Automatic test open |
| TEC half 2 (C+D), **heating (reversed)** | CH6 | Polarity to be swapped (NO6 → C/D black, C/D red → bus −). Not tested. TEC halves were not connected during the 19 Dec check |
| LED photo strips x2 | CH5 (was CH7), from camera GPIO27 | Pass 17 Dec; working in the 19 Dec evening photos |
| Cameras 1 and 2 | camera board 16/17 and 25/26 | Pass, reflashed, calibrated on white paper 18 Dec. Not yet mounted |
| Colour check | `mushroom_status.py` | Works on white paper. Real mushrooms not tested |
| Blynk IoT | Wi-Fi | Code written 18 Dec, **outdated** (no heater, no float flip, no fan bursts). Not uploaded. The user still has to create the Blynk account |
| Battery backup | parallel pack | Not wired yet |
| Water tank | 15 L acrylic | Built. Fill test held |
| Thermostat TS1 | (CH6 line) | **Removed: not fitted.** The user decides later |
| XPS foam | | **Not fitted for now.** Reports describe the bare box, with foam only "if added" |

## Problems faced (19 Dec)

1. **Relays looping on and off with the supply on:** the ESP32 held all pins LOW, but the relays chattered and the pump and fans cycled. The DS18B20 also read false low temperatures. The cause was the **ESP32 GND not joined** to the common ground. The user fixed it. This belongs in the relay report's "problems faced" section.
2. **2 s blip at power-up:** the pump and cooler fans run about 2 s when the 12 V/5 V comes up, then stop. The loads are on NO (correct). The relay board's input stage settles late. Possible fixes (not done): power the relay board and the ESP32 from the same 5 V, or add a 10 kΩ pull-down from each IN to GND. Fix this before the TEC halves are connected.
3. **Soil probe 2 read 0-120:** a loose wire on GPIO35, fixed by reseating it.
4. **Float reads 0 in the box:** open circuit, or the float sits in its open position. Lift test pending.
