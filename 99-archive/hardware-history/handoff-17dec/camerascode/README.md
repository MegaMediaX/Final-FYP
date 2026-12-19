# camerascode - FYP two-camera system

Working code for the camera part of the FYP, tested on 7 December 2026.

| File | Flash to / run on |
|---|---|
| `camerascode_camera/camerascode_camera.ino` | Each ESP32-CAM. Set `CAM_ID` to "CAM1" or "CAM2" first. Board: AI Thinker ESP32-CAM, Flash Frequency 40 MHz. |
| `camerascode_controller/camerascode_controller.ino` | NodeMCU-32S camera controller. Board: NodeMCU-32S, COM5. |
| `save_photos.py` | Laptop, in Thonny: `%Run save_photos.py COM5 --out photos --interval 600` (or `--once`). |
| `live_view.py` + `live_view.html` | Laptop: `%Run live_view.py COM5`, then open `live_view.html` in a browser. |
| `docs/camerascode_datasheet.docx` / `.pdf` | Components, pins, connection list, flashing steps, test results. |
| `docs/camerascode_wiring_schematic.pdf` / `.png` | Proteus-style wiring schematic (A3). |

Change the photo timing with `--interval` (seconds) and the folder with `--out`, or edit the defaults at the bottom of `save_photos.py`.

Core: esp32 by Espressif 2.0.17. No extra Arduino libraries are needed. Python: Thonny's built-in Python (includes pyserial).

Note: the camera program here discards the first frames to remove the green tint on the first photo after power-up. The cameras currently run the earlier version; flash this one to both cameras to apply it.
