# 23-firmware/final: final code for the two NodeMCU-32S boards

State on 19 December 2026. Both sketches compile (esp32 core 2.0.17, board `esp32:esp32:nodemcu-32s`). **Neither has been uploaded or run on the boards.** See "Not tested on hardware" at the end.

The ESP32-CAM firmware is not part of this folder and stays as it is.

## What each sketch does

### sensor_board_final/

The hardware team's `heat_cool_control_code` with one addition: it sends the readings to the camera board.

- Reads the two DS18B20 probes, the DHT22, both soil probes and the CO2 sensor, and drives the LCD.
- Runs all control: humidifier (CH1), pump (CH2), chamber fans (CH3), cooler hot-side fans (CH4), heating (CH6), cooling (CH7).
- Manual mode and the USB commands (F1/F0, H1/H0, C, HT, CF1/CF0, CA, CB, P, P<n>, P0, A; the full list is at the top of the sketch) are the same as in `heat_cool_control_code`. The control code was copied without changes.
- Every 5 s it sends one `$FYP` line on GPIO4. This is transmit only. The board has no Wi-Fi and no receive pin on the link, so nothing from the internet can switch a relay.
- The water level is read by the board and reported on the serial monitor; it is not shown on the LCD and does not stop the pump or humidifier.

Differences from `heat_cool_control_code`: the header text, the boot banner, the reset reason added to the link line, an uptime that does not wrap after 49 days, the water bit, and a larger transmit buffer for the link.

### camera_board_final/

The hardware team's `camerascode_controller` plus the upload from the Mushroom Chamber app client (`20-iot/sketch/fyp_iot_client`).

- Takes photos from the two ESP32-CAMs on a schedule and sends them to the laptop over USB, as before. Light on GPIO27 (CH5).
- Receives the `$FYP` lines on GPIO32 and uploads the readings to the Chamber app server every 5 s (signed, over HTTPS).
- The server's reply is thrown away. The board always reports `"remote": false`, so the server refuses commands and sends no set points.
- Serial1 is shared. It listens to the sensor board, and switches to Camera 2 only for a photo or `PING2`.
- Uploads pause during a photo set and start again at the next line from the sensor board (or after 7 s).
- Without `secrets.h` the upload code is left out. The board then works as a plain camera controller and `NET?` shows `wifi=OFF`.

Files: `camera_board_final.ino`, `iot_link.h` (link receiver and upload), `secrets.h.example`.

## Link wiring

| Sensor board | Camera board | Note |
|---|---|---|
| GPIO4 (TX) | GPIO32 (RX) | One wire, 3.3 V logic, 9600 baud |
| GND | GND | Must be joined |

No wire goes back from the camera board to the sensor board. Do not connect the 3.3 V or 5 V pins of the two boards together.

The line format, for reference:

```
$FYP,<seq>,<up>,<t1>,<t2>,<tavg>,<airT>,<rh>,<soil1>,<soil2>,<soil>,<co2>,<warm>,<flags>,<why>,<rst>*XX
```

An empty field means no valid reading. `XX` is the XOR of all characters between `$` and `*`, as two hex digits. `flags` bits: 1 manual, 2 fan, 4 humidifier, 8 cooling, 16 heating, 32 pump, 64 pump blocked, 128 water OK. The camera board also accepts the older line without `<rst>`, so the boards can be flashed one at a time.

## secrets.h (camera board only)

1. Copy `camera_board_final/secrets.h.example` to `camera_board_final/secrets.h`.
2. Fill in:
   - `WIFI_SSID`, `WIFI_PASS`: a 2.4 GHz network.
   - `SERVER_URL`: the server address, no trailing slash.
   - `DEVICE_ID`, `DEVICE_KEY`: from `admin.py add-device` on the server (see `20-iot/DEPLOY.md`).
   - `SERVER_CA`: the root certificate of the server's chain, needed for an `https://` address. A wrong certificate means no connection. The code never skips the check.
3. `secrets.h` is git-ignored. This repository is public: never commit it, zip it or paste it in a chat.

## Before the first upload: update the server

The camera board sends `control.heat`, `control.water_ok` and the `WATER_LOW` alert. Only the newer server files accept them. A server that still runs the older code answers 400 and stores nothing.

Deploy the current `20-iot/server` and `21-farmer-ui/web` first (`20-iot/DEPLOY.md`). Those changes are not committed yet on this computer.

## Upload order

1. **Sensor board first.** Switch the 12 V supply OFF before plugging in USB, and keep it off during the upload and the first boot. With 12 V off, a wrong pin cannot run the fans or the Peltier modules. The 5 V loads (pump, humidifier) can still switch, so keep the pump out of the water tank line or unplugged for this step.
2. Upload `sensor_board_final`. Open the serial monitor at 115200 and do the sensor-board checks below.
3. Upload `camera_board_final` to the camera board. Do its checks.
4. Switch the 12 V supply on only after both boards pass.

The old sensor sketch and the new camera sketch work together, and so do the new sensor sketch and the old camera sketch, so either board can be flashed alone.

## First-run checks

Sensor board (12 V off):

- The banner reads `FYP sensor board, final`, followed by a `RESET_REASON` line.
- No relay clicks at boot.
- The `ALL,` and `CTRL,` lines appear and the readings look right. The CO2 value is not valid during warm-up.
- The LCD changes screen every 15 s.
- Type `F1` and check that only the CH3 relay clicks, then `F0`. Type `A` to go back to automatic. Manual mode has no time limit and no safety cut-offs: always finish with `A`.

Camera board:

- The banner reads `FYP CAMERA BOARD FINAL READY`.
- `PING1` and `PING2` answer `PONG CAM1` and `PONG CAM2`.
- `NET?` : `link_lines` rises by one every 5 s, `bad` stays at 0 or near it, and `last_line_s` stays below about 6.
- With `secrets.h`: `NET?` shows `wifi=OK last_http=200` within about a minute. 401 means a wrong device id or key. 400 means the server is not updated. A negative number means no connection (Wi-Fi, address or certificate).
- `CAP` gives two photos on the laptop. Send `NET?` again afterwards: `link_lines` must still be rising.
- In the app, the readings are fresh and no STALE alarm appears after a photo.

## Not tested on hardware

Nothing in this folder has run on a board. The points most likely to need work:

- Serial1 switching between the sensor link (GPIO32, 9600) and Camera 2 (GPIO25/26, 115200) has never run.
- The HTTPS connection to the real server with the real root certificate has never been made. The board has no clock set for certificate dates.
- Free memory during a photo with Wi-Fi on is not measured. An upload that is already running when a photo starts is not stopped.
- Wi-Fi library error messages could in theory reach the USB port during a photo and corrupt it. No case was found, but it was not ruled out.
- Fans, cooling and heating on automatic are still untested (see `../README.md`).
- The uptime and reset reason shown in the app belong to the sensor board, not the camera board.
- When the sensor board is off or the wire is loose, the camera board keeps uploading the last values with a STALE alarm. The board still shows as online.
- In the app's Control tab (accounts or token mode), the saved set points show as not in use by the box. This is correct: the box uses the values in the sensor sketch only.

Checked on the computer only: both sketches compile, with and without `secrets.h`; `20-iot/tools/test_camera_link.py` posts the camera board's message format to a local test server and prints PASS; the checksums of three sample lines were recomputed.
