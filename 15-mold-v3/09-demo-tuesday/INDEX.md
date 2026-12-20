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
| `second_opinion.py` | Claude Opus verdict on a flagged photo (needs an API key; off without one) |
| `page.html` | the demo page: detector on the left, second opinion on the right |
| `demo_lib.py`, `sources.py` | shared code |
| `tests/` | tests (no real API call) |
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

## Second opinion (Claude Opus)
When the alarm turns on, the photo that raised it is sent once, with 8 labelled reference photos, to the Anthropic API
(`claude-opus-5-5`). The page shows MOLD / NOT MOLD / UNSURE and a short reason. **Not validated, not tested, and not
part of the pre-registered protocol**: it was never run on a real call while being built.

**Key** (on the computer that runs the demo, outside the repository):
```bash
mkdir -p ~/.config/fyp-demo && install -m 600 /dev/null ~/.config/fyp-demo/anthropic_key && nano ~/.config/fyp-demo/anthropic_key
```
Paste the key as the only line and save. (The environment variable `ANTHROPIC_API_KEY`, if set, is used instead.)
The key is never printed, logged or served by the page.

```bash
$PY -I -B second_opinion.py --status                # ON or OFF, costs nothing
$PY -I -B second_opinion.py data/healthy/NAME.jpg   # one real, paid check
$PY -I -B second_opinion.py --sheet                 # the reference photos -> data/references.jpg
```
- Sent: the flagged photo (downscaled, EXIF removed, without the heat map) and the reference photos (TRAIN only, from
  D-ZEN and D-MEND, both CC BY 4.0). Nothing is sent without a key, or with `live_demo.py --no-second-opinion`.
- Cost, estimated from the image sizes and list price ($4 / $20 per million tokens), not measured: about $0.05 to
  $0.08 for a check, about $0.02 to $0.04 for another within 5 minutes. The page shows the figure from each reply.
- At most 20 paid checks per run (`--max-checks`). A replayed photo reuses its saved answer.
- Server-side fallback is on (`fallbacks="default"`): if the model declines, another Claude model may answer, and the
  page names the model that did.
- Needs internet. If the call fails, the page says why and the detector carries on.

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
- Needs the laptop GPU (and internet for the second opinion). The HTTP source accepts only private / loopback addresses; the page binds 127.0.0.1 only.
- Not tried: a real webcam, a real phone transfer, any ESP32-CAM. The webcam path was run with GStreamer's synthetic
  test source; the folder path was run end to end with public VAL / TRAIN photos.

- 2026-12-20: On 2026-12-20 the two chamber cameras worked and photos of the real bed now exist. Two of them were scored informally against the public-photo bank: about 19.7 and 17.6, against a threshold of 8.9. This is the expected domain shift (the bank has never seen this camera, light or bed). It is **not** a disease result, a false-alarm rate or a test of the system. So on the real bed use a bank built from healthy photos of that bed (`build_bank.py`), not the public-photo bank.

## Check now (`http://127.0.0.1:8765/flow`, button on the live page)

Takes the newest photo and shows each step: photo, detector, VPS (planned), Opus, email.

| detector | Opus | screen |
|---|---|---|
| healthy | not asked | green |
| flagged | off or no answer | red, human check needed |
| flagged | mold | red, get immediate support; email written to `data/outbox/`, **not sent** |
| flagged | not mold or unsure | amber, possible infection, human check needed |

Not running: the ESP32-CAM feed, the VPS step, and mail. A second opinion costs money per press (counts toward `--max-checks`).
Files: `flow.py`, `flow.html`, `tests/test_flow.py`.
- 2026-12-20 (later): replay (both data sets) and the watched-folder flow rechecked, 34 tests passed. `FYP-ready-tomorrow/demo/demo.sh` now has `chamber-train CAM1|CAM2` and `chamber-run CAM1|CAM2`, banks in `demo/banks/`, pages on 8766/8767 (8765 is taken by another program on the laptop). Only **rehearsal** banks exist (22 and 21 near-identical photos, below the 30 minimum). Script: `FYP-ready-tomorrow/demo/SAY-THIS.md`. No protocol change, nothing rescored.
