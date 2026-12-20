# Test day checklist

Paths are inside `/home/marven/Documents/FYP-ready-tomorrow`. Plug in **one board at a time**.

## Before anything
- [ ] 12 V supply OFF. Water in the tank. Stay next to the box for the whole test.
- [ ] There are **no fuses and no thermal cut-out**. Unplug the 12 V if anything gets hot or smells.
- [ ] Allow USB access once (after plugging in): `sudo setfacl -m u:marven:rw /dev/ttyUSB0`

## 1. Relay wiring test (sensor board)
- [ ] 12 V OFF, then `firmware/upload.sh relay`
- [ ] Power on, open the serial monitor at 115200, type `G`. One relay at a time.
- [ ] CH2 must run the **pump** and CH3 the **chamber fans** (they were swapped on 19 Dec and not re-checked).
      Pump tube in water before CH2. If they are the other way round, stop and tell Claude.

## 2. Main control code (sensor board, final program)
- [ ] 12 V OFF and the pump unplugged (5 V loads can still switch), then `firmware/upload.sh sensor`
- [ ] Banner says `FYP sensor board, final`; no relay clicks at boot; LCD and serial monitor show readings.
- [ ] Type `F1`: only CH3 clicks. Then `F0`, then `A`.
- [ ] **The float switch check is off in this code: the pump and humidifier can run dry. Keep the tank full.**
- [ ] It starts switching equipment automatically. `A` = automatic. Any manual command turns safety cut-offs off.
      Manual off commands: `F0 H0 C0 HT0 CF0 P0`.

## 3. Camera board
- [ ] `firmware/upload.sh camera`
- [ ] Serial monitor 115200: `PING1`, `PING2`, `CAP`, `LIGHT ON`, `LIGHT OFF`. Close the monitor afterwards.
- [ ] No Wi-Fi in this upload. For the app, copy `secrets.h.example` to `secrets.h` in
      `firmware/final/camera_board_final/`, fill it in yourself (never paste it in chat), upload again.
      **The online app server is older than this program and must be updated first**, or it rejects the readings.
- The two ESP32-CAMs keep the firmware they already have.

## 4. Mold-check demo
- [ ] No camera needed: `demo/demo.sh replay`, open http://127.0.0.1:8765
- [ ] Chamber camera: `demo/demo.sh chamber-photos /dev/ttyUSB0`, leave at least 45 minutes with a healthy or
      stand-in scene (30+ photos). Stop it, `demo/demo.sh chamber-run`, then run `chamber-photos` again in a second window.
- [ ] Or laptop/USB webcam: `demo/demo.sh webcam 0`
- [ ] No real mold. Use a cotton tuft or sticker as the "change". Say "looks different", not "detects mold".

## Still open
- Done 20 Dec: both boards flashed with the final programs; board-to-board link works; both temperature probes,
  DHT22 and two soil probes read; humidifier switched off near 90 %; both cameras photographed the bed.
- [ ] CO2 sensor gave no reading.
- [ ] Camera board clock reported missing.
- [ ] Sensor board went silent several times (cause unknown).
- [ ] LCD did not light.
- [ ] Confirm by eye that the LED strips light.
- [ ] Camera 2 is dim and dropped out once or twice.
- [ ] Full 12 V load test. No fuse fitted.
- [ ] App upload not live yet (server update pending).
