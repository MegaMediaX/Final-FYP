# IoT phone dashboard with Blynk (18 Dec 2026)

You can watch the mushroom box from your phone over Wi-Fi. Both ESP32s connect to Blynk on their own.
The box keeps working if the Wi-Fi or Blynk goes down. The boards retry every 30 s, and the control
loops never wait for the network.

| File | Board | What it is |
|---|---|---|
| `blynk_sensor_board/blynk_sensor_board.ino` + `secrets.h` | Sensor ESP32 | automatic_control_code (16 Dec; relay map 19 Dec: CH1-CH4, CH6 heat, CH7 cool) + water level (GPIO36) + Blynk |
| `blynk_camera_board/blynk_camera_board.ino` + `secrets.h` | Camera NodeMCU-32S | camerascode_controller v2.1 (CH5 light) + Blynk |
| `laptop/save_photos.py` | Laptop | v3: with `--analyse`, sends the mushroom status back to the camera board (`MSTATUS <status>`), and the board passes it to Blynk |

State (19 Dec): **not run on any board.**

- The sensor sketch **does not compile** (`'Alert' was not declared`, core 2.0.17).
- **Old CH2/CH3 map.** It drives fans on GPIO19 and the pump on GPIO23. The wiring now has the pump on CH2 (GPIO19) and the chamber fans on CH3 (GPIO23), so it would run the pump as the fans.
- When cooling, it switches CH6 (heating) and CH7 (cooling) together. Do not use it with the new TEC wiring.
- The camera sketch compiled earlier (61 % of flash); not rechecked.

## 1. Blynk account and library

1. Make a **new** account at blynk.cloud. Older accounts keep older, smaller free limits.
2. Arduino IDE: Library Manager, search **Blynk**, and install **Blynk by Volodymyr Shymanskyy, 1.4.0**.

Free plan (checked 18 Dec): 5 devices, 100,000 messages a month, 5 event types per template,
100 events per device per day, 1 week of history, push and email (no SMS). Each board sends
its readings every 5 min, plus a message whenever something changes. That comes to roughly
45,000-60,000 messages a month in total.

## 2. Template "Mushroom box" (sensor board)

In Blynk.Console, go to Developer Zone, then My Templates, then New Template. Name: Mushroom box. Hardware: ESP32. Connection: WiFi.

**Datastreams** (Virtual Pin type):

| Pin | Name | Type | Min / max | Units | Widget in the app |
|---|---|---|---|---|---|
| V0 | Temperature | Double, 1 decimal | 0 / 50 | °C | Gauge + Chart |
| V1 | Humidity | Double, 0 decimals | 0 / 100 | % | Gauge + Chart |
| V2 | CO2 | Integer | 0 / 5000 | ppm | Gauge + Chart |
| V3 | Water level | Integer | -1 / 100 | | 100 = water OK, 0 = water LOW (float switch) |
| V4 | Status | String | | | Label |
| V5 | Manual mode | Integer | 0 / 1 | | Switch (0 Auto, 1 Manual) |
| V6 | Fans | Integer | 0 / 1 | | Switch |
| V7 | Humidifier | Integer | 0 / 1 | | Switch |
| V8 | Cooler | Integer | 0 / 1 | | Switch |
| V9 | Pump pulse | Integer | 0 / 1 | | Button, **Push** mode |

**Events.** Use these codes exactly, and turn on Notifications (push + email) for each:

| Event code | When | Wait before alert |
|---|---|---|
| `co2_high` | CO2 above 1500 ppm (not during the 3 min warm-up) | 10 min |
| `temp_out_of_range` | Air temperature below 18 °C or above 26 °C | 15 min |
| `rh_low` | RH below 80 % | 15 min |
| `water_low` | Float switch reads water LOW | 1 min |
| `sensor_error` | DHT22, CO2, water, soil or DS18B20 has no reading | 2 min |

Each alert is sent once. It can fire again only after the condition has cleared. To change a limit,
edit the `ALERT_...` lines at the top of the BLYNK IOT MODULE. Alerts never switch anything.

**Phone controls.** The four switches work only in Manual mode. The same safety rules apply as in automatic mode:
- Fans and humidifier: at least 30 s between switches.
- Cooler: at least 3 min on and 3 min off, and the TECs run only while their fans run.
- Pump: one 5 s pulse, then a 10 min wait.

If a command is refused, the Status label says why, for example "cooler: 3 min minimum on/off".
If you set Manual from the phone and the board loses Blynk for 30 min, it goes back to Auto by itself.
After a reset the board always starts in Auto.

## 3. Template "Mushroom cameras" (camera board)

| Pin | Name | Type | Min / max | Widget |
|---|---|---|---|---|
| V0 | Mushroom status | String | | Label (OK, WARN_BROWNING, ALERT_MOLD ...) |
| V1 | Status level | Integer | 0 / 2 | LED or Gauge: 0 OK, 1 WARN, 2 ALERT |
| V2 | Last photos | String | | Label (DS3231 time, local UTC+2) |
| V3 | Cameras | String | | Label ("CAM1 OK, CAM2 FAIL") |
| V4 | Light | Integer | 0 / 1 | Switch (CH5 LED strips) |
| V5 | Capture now | Integer | 0 / 1 | Button, **Push** mode |
| V6 | Photo interval | Integer | 1 / 1440 | Slider or Numeric input (minutes) |
| V7 | Schedule | Integer | 0 / 1 | Switch (AUTO ON/OFF) |

| Event code | When |
|---|---|
| `cam_warn` | Status gets worse to WARN_BROWNING or WARN_YELLOWING |
| `cam_alert` | Status gets worse to ALERT_MOLD |
| `camera_fault` | A camera did not send a good photo (sent once, re-armed after a good pair) |

The mushroom status still comes from the laptop for now. Run
`save_photos.py COM5 --analyse`, and after each pair it sends the result to the board, which passes it to the phone.
The phone always gets the photo time and the camera faults, but the OK/WARN/ALERT status
arrives only while the laptop runs. Later, the on-camera colour check will send the same
`MSTATUS` line, so nothing changes on the Blynk side.

## 4. Devices and secrets.h

1. In Devices, choose New Device, then From template. Make one device from each template.
2. Open each device's Device Info and copy its 3 "Firmware configuration" lines into that board's `secrets.h`.
3. In each `secrets.h`, fill in `WIFI_SSID` and `WIFI_PASS`. Use a **2.4 GHz** network, because the ESP32 can't join 5 GHz.
   Keep these files on your PC and don't share them.

## 5. Before the first run

- **Water level:** done 18 Dec. It is an ON/OFF float switch, mounted fail-safe (float flipped: closed = water OK).
  Threshold raw 2000, 3-read debounce. Wires soldered/screwed to the pins, not in the breadboard.
- **Sensor board:** check the serial line. `CTRL,...` now ends with `wifi=1,blynk=1` and `ALL,...` has `water=`.
- **Camera board:** the board prints `BLYNK connected`. The laptop commands work as before.
