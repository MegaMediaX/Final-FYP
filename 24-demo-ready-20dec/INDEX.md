# Demo-ready snapshot, 20 December 2026 (demo 22 December)

A copy of the working folder used on 20 December. Ameer's files in `23-firmware/` are unchanged.

| Folder | What |
|---|---|
| `firmware/final/` | Final board programs as used on 20 December; `firmware/upload.sh` uploads them |
| `demo/` | Mold-check demo: `demo.sh`, `compare_banks.py`, `SAY-THIS.md` |
| `checklist/` | Test-day checklist |
| `iot/` | Status, server update steps, `secrets.h` helper, board simulation |

## Firmware: difference from `23-firmware/final/`
Only `camera_board_final.ino` differs:
- **Camera 1 moved to GPIO18 (RX) and GPIO19 (TX)** from GPIO16/17, where there was no signal. Wire it this way for this file; the `23-firmware` copy still expects 16/17.
- Prints each camera's reply line (for example `CAMERA_FAIL`).
- `setRxFIFOFull(32)` on both camera ports (tried for short photos; no effect).

`sensor_board_final.ino`, `iot_link.h` and `README.md` are identical.

## State on 20 December (not proven beyond this)
- The CO2 sensor gave no reading; the site shows a CO2 sensor error.
- Cameras are intermittent (camera 2 is dim and dropped out).
- **No fuse is fitted.**
- Detector accuracy on our box has not been measured.

## Not included
- `secrets.h` (only the example), photos, detector banks, data, the report and the slides.
- Scripts expect the original laptop layout: `demo.sh` and `upload.sh` use paths beside them and under this repository.
  `demo.sh chamber-photos` needs `save_photos.py`, found here in `23-firmware/camera-board/`.
- `iot/SERVER-UPDATE.md` refers to a release bundle that is not committed. `iot/IOT-STATUS.md` is the newer note.
