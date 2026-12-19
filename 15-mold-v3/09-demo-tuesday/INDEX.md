# 09-demo-tuesday: proof-of-concept demo for Tuesday 2026-12-22

A **demo**, not a result and not validated. It flags "looks unlike the healthy photos I was trained on", not "mold".
The detector is the frozen `07-proof-of-concept/code` (imported, not modified). Demo-only choices are listed below.

| file | what |
|---|---|
| `DEMO-SCRIPT.md` | 5-minute flow, what to say, what Marven and Ameer must do and by when |
| `CAMERA-LOCK-CHECKLIST.md` | mount, light, exposure / white balance, background |
| `capture.py` | collect photos: `--webcam N`, `--url http://<local>/...`, or `--folder DIR` |
| `build_bank.py` | bank from the first 70 % of the healthy photos, threshold from the last 30 % |
| `live_demo.py` | page on 127.0.0.1:8765 with heat overlay and alarm; `--replay` needs no camera |
| `demo_lib.py`, `sources.py` | shared code |
| `tests/test_demo.py` | tests |
| `data/` | photos, bank, replay output (git-ignored) |

## Commands (run from this folder)
```bash
PY=/home/marven/Documents/Final-FYP/15-mold-v3/.venv/bin/python
$PY -I -B capture.py --webcam 0 --count 60          # healthy scene only -> data/healthy
$PY -I -B build_bank.py                             # -> data/bank.pt
$PY -I -B live_demo.py --webcam 0                   # open http://127.0.0.1:8765
$PY -I -B live_demo.py --replay                     # fallback, public VAL photos
$PY -I -B live_demo.py --replay --once              # report + overlays in data/replay/D-ZEN
$PY -I -B -m pytest -q -p no:cacheprovider tests
```
Watched folder (phone photos copied by USB cable, set the phone to JPEG, not HEIC):
`capture.py --folder data/incoming --count 60`, then `live_demo.py --folder data/incoming`.
Only files that appear after start are taken (`--include-existing` takes the rest too).
Before a new training session, move the old `data/healthy` aside: `build_bank.py` uses every image in it.

## ESP32-CAM
The camera firmware in `00-inbox-raw/extracted/Fyp-balamand/camerascode/` (read only, never run here) has **no web server
and no `/capture` URL**. It answers `CAPTURE` over the serial link to the camera controller, VGA JPEG.
So `--url` does not work with it. The only route is Ameer running their own serial saving script on their side and this
demo watching that folder: `--folder <photos> --prefix CAM1` (one camera per bank). Untested here, and the firmware
does not lock exposure or white balance. Not recommended for Tuesday.

## Demo-only choices (not part of the pre-registered protocol)
- Threshold: the 07 rule on the held-out healthy photos (with under 20 of them, their maximum), times a margin of 1.05
  (`--margin`). Replay uses no margin.
- Alarm after 3 consecutive photos above threshold, cleared after 3 below (`--persist`).
- Heat colour from 0.85 x threshold, full red at 1.3 x threshold. The image score is the maximum patch distance.
- Brightness warning when the photo's mean brightness leaves the healthy range. It warns, it does not block.

## Limits
- Held-out photos from the same short session are much alike, so the threshold may be tight for a later session.
- Needs the laptop GPU. The HTTP source accepts only private / loopback addresses; the page binds 127.0.0.1 only.
- Not tried: a real webcam, a real phone transfer, any ESP32-CAM. The webcam path was run with GStreamer's synthetic
  test source; the folder path was run end to end with public VAL / TRAIN photos.
