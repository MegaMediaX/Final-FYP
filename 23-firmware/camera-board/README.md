# camerascode: two-camera mushroom status (version 2, 17 Dec 2026)

Two ESP32-CAMs, one on each of two opposite walls facing each other, take a photo pair on a schedule. Walls: the two short end walls (465 mm), unless the water bay is kept at one end, in which case the two long walls. The camera board (NodeMCU-32S + DS3231) runs the schedule and streams the JPEGs to the laptop over USB. The laptop saves each pair and judges mushroom status from colour.

| File | Runs on | State |
|---|---|---|
| `camerascode_camera/camerascode_camera.ino` | Each ESP32-CAM (`CAM_ID` "CAM1" or "CAM2"). Board: AI Thinker ESP32-CAM, Flash Frequency 40 MHz | v2: colour lock (fixed white balance and exposure, from the design brief). On both cameras. Protocol unchanged. |
| `camerascode_camera_cam2/camerascode_camera_cam2.ino` | Camera 2 | Same sketch with `CAM_ID` "CAM2" (only difference). Camera 2 is upside down; `save_photos.py` rotates its photos 180 degrees |
| `camerascode_controller/camerascode_controller.ino` | Camera board, NodeMCU-32S. Needs RTClib. | v2.1. On the board, schedule off. PING, clock and photos with light checked 19 Dec |
| `save_photos.py` | Laptop (Thonny). Needs pyserial. | v2. Waits as long as bytes keep arriving; reopens the port after a serial error |
| `mushroom_status.py` + `mushroom_status.json` | Laptop. Needs Pillow. | v1. Tried on white paper; real mushrooms not tested |
| `live_view.py` + `live_view.html` | Laptop, slow live view for aiming the cameras | Sends `c` + newline, otherwise unchanged |

## Camera board commands (USB, 115200)

| Command | Action |
|---|---|
| `c` or `CAP` | Photo from Camera 1, then Camera 2 |
| `CAP1` / `CAP2` | One camera only (one-camera tests) |
| `PING1` / `PING2` | Link check, expects `PONG CAM1` / `PONG CAM2`. A camera that is not working gives `ERROR CAMx no PONG` |
| `LIGHT ON` / `LIGHT OFF` | Manual light test (relay board CH5, IN5 on GPIO27) |
| `INT <min>` | Photo interval in minutes, 1-1440, kept in flash. Default 60. Shots fall on clock boundaries (60 = every full hour). |
| `INT?` / `STATUS` | Interval, clock and next shot time |
| `AUTO ON` / `AUTO OFF` | Run or pause the schedule (kept in flash) |
| `TIME YYYY-MM-DD HH:MM:SS` | Set the DS3231 |

Without a working DS3231 the schedule falls back to the board timer and file names start with `NORTC_`.

## Laptop

```
%Run save_photos.py COM5 --set-time --interval 60 --analyse     set clock and interval, then save and judge every pair
%Run save_photos.py COM5 --cam 1 --once                         Camera 1 only, one photo
%Run mushroom_status.py --latest photos                          judge the newest saved pair again
%Run mushroom_status.py --calibrate photos/<day>/CAM1_<stamp>.jpg  per-cell colour values for tuning
```

Photos go to `photos/<YYYY-MM-DD>/CAM1_<stamp>.jpg` and `CAM2_<stamp>.jpg`. The status goes to `status_log.csv` in the same folder, and an annotated copy `<name>_status.jpg` shows the grid labels.

## Status classes

| Cell label | Colour rule (starting values, calibrate) | Meaning for Agaricus |
|---|---|---|
| HEALTHY | Low saturation (S <= 0.22), bright (V >= 0.60) | White or cream caps and stems |
| BROWNING | Hue 0-40 deg (or 345-360), S >= 0.22, V >= 0.30, and >= 30 % of the mushroom pixels in the cell | Bruising, ageing, water spotting, brown blotch |
| YELLOWING | Hue 40-70 deg, S >= 0.25, V >= 0.50, and >= 20 % of the mushroom pixels | Early bacterial blotch or yellow mold |
| MOLD_GREEN | Hue 70-165 deg, S >= 0.18, >= 8 % of the cell | Green mold (Trichoderma) |
| MOLD_BLUE | Hue 165-250 deg, S >= 0.15, >= 8 % of the cell | Blue-green mold (Penicillium) |
| MOLD_PINK | Hue 330-15 deg, S 0.12-0.40, V >= 0.55, >= 8 % of the cell | Cobweb (Cladobotryum), older colonies |
| OFF_WHITE | Mushroom cell whiteness L* < 80 (BROWNING if < 69) | Below wholesale whiteness: harvest now |
| CASING | Dark (V <= 0.25) or dark brown, no mushroom pixels | Casing soil, ignored |

Photo status, worst first: ALERT_MOLD (2 or more mold cells), WARN_YELLOWING (any yellowing cell), WARN_BROWNING (browning cells >= 25 % of the mushroom cells), HARVEST_SOON (off-white cells >= 25 %), NO_MUSHROOMS, OK. Each status prints a suggested action; the sources are in the camera report, section 8. The pair status is the worse of the two photos. A frame that is too dark or burnt out is ERROR (not judged). With a camera missing or ERROR, the pair shows the other camera's warning, or else ERROR, never OK. A brown-only cell counts as a cap only if L* >= `brown_cap_lstar_min` (40, not yet calibrated against casing).

Colour settings: `LOCK_COLOUR`, `WB_PRESET`, `AEC_VALUE` and `AGC_GAIN` at the top of the camera sketch; tune them from the first photos. Imaging light: two 12 V LED strips through CH5 of the 8-channel relay board (IN5 on GPIO27, active HIGH, common GND); `LIGHT_ENABLED` and `LIGHT_ACTIVE_LOW 0` in the controller (v2.1).

Limits: white molds (cobweb, Cladobotryum) and white mycelium look like healthy caps by colour; colour cannot catch them. Results depend on fixed lighting and a dry wall at the camera.

## Before the first real run

1. Fix a small white card inside the box in each camera's view and set `white_ref` for each camera in `mushroom_status.json`.
2. Take the first pair, then set `roi` so the grid covers only the bed.
3. Run `--calibrate` on photos of healthy caps, casing and any spots, and adjust the thresholds.
