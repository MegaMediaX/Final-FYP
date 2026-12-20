# Handoff for Ameer (hardware / firmware owner)

From Marven's software helpers. Date: 2026-12-19. **Nothing here touched your repo, your boards or your firmware.** Everything below is files on Marven's laptop and in the private `Final-FYP` repo. The firmware is yours; every item is a recommendation.

## 0. Please read first: firmware safety bugs (added 2026-12-19)

All 18 sketches compile. In simulation on a laptop, your `automatic_control_code.ino` showed 3 high-severity problems
(details and repro in `18-firmware-sim/REPORT.md`; not verified on your hardware):

1. Any serial line other than `A` switches to manual mode before it is checked, so a typo or noise stops all automatic control.
2. Manual mode skips every fail-safe and has no time-out (the cooler stayed on with both temperature sensors lost).
3. A soil probe pulled out reads as dry, so the pump pulses every 10 minutes indefinitely.

**Please do not leave the box running unattended until these are fixed.** A minimal diff for the first one is in
`18-firmware-sim/diffs/`; it is untested on a board. Also new since the list below: a web app with demo data
(`20-iot/`, `21-farmer-ui/`, https://oradion.tech/chamber/), a new ESP32 client sketch (compiles, never run), and a
mold demo (`15-mold-v3/09-demo-tuesday/`). Nothing connects to your boards today.

## 1. What was built, and where

All paths are inside `Final-FYP/`. Test counts were run on the Nitro laptop.

| Package | What it is | Tests |
|---|---|---|
| `07-mold-detection/03-code/molddet2/` (v2.2) | Laptop-side mold detector: compares photos over time on an 8x6 grid, growth rate as the main signal, watering/fog/lighting gates, white anomaly = WATCH only. Chapter draft: `07-mold-detection/05-reports/mold-detection-report.md`. | 338 pass (304 detector + 34 photo-check) |
| `07-mold-detection/03-code/molddet2/photocheck.py` | One photo in -> NORMAL / SUSPECT / CANNOT_JUDGE, suspect regions drawn on the picture, never a hard alarm. Report: `05-reports/photo-check-report.md`. | included above |
| `07-mold-detection/06-integration/` | Reads the camera board's serial stream, saves photos, feeds the detector, and a browser viewer. | 48 pass |
| `15-mold-v3/` | Public-data mold studies: supervised v3 (overall NOT PASSED) and the healthy-only proof of concept. Start at `15-mold-v3/INDEX.md`; reports in `04-reports/`. | see reports |
| `08-control-sim/` | Python model of your `automatic_control_code.ino` used to find unusual-situation behaviour. | 85 pass |
| `09-firmware-review/` | 12 fix proposals (`proposals/NN-*.md` + `.diff`), `all-fixes.diff`, doc corrections, and a patched Python model. Start with `09-firmware-review/README.md`. | 200 pass (model only) |
| `10-data-logging/` | Parses serial logs and runs 21 pass/fail checks for the plan steps. | 102 pass |
| `11-wifi-design/` | Design for a read-only status page + JSON (`GET /`, `GET /status`), farm Wi-Fi with a WPA2 AP fallback, plus a mock server on localhost. Spec: `11-wifi-design/spec.md`. | 127 pass |

An Opus review was done on the firmware proposals and the Wi-Fi design (`09-firmware-review/opus-review.md`, `11-wifi-design/opus-review.md`) and its findings are already folded in.

## 2. Honest limits

- **No real chamber data, and none is planned.** Marven decided (2026-12-18) that the mold work is a proof of concept on public data only; no chamber or box photo will be used. All mold results are on synthetic images or public photos (some with AI-made labels). They show the software runs and what a healthy-only detector can do on public data, not that it detects mold: v2.2 failed to discriminate on public real photos. Nothing says the detector works in your box, and it is not validated for it.
- **Thresholds are guesses** for any real camera, light and box, and will stay so. Only five values were tuned (on synthetic data).
- **Nothing was compiled, uploaded or run on any board.** The 12 diffs apply cleanly as text to a copy of your file; they are untested. The camera firmware was never run either.
- **Single-photo check is weak.** On held-out public mold photos it flagged mold in only 2 of 57 green-mold photos (recall 3.5%, AI labels, other cameras). On 75 healthy Agaricus photos from a farm (M18K) it raised 0 false suspects, but those photos are not from your camera. On the held-out HF set the flag rate was higher on no-mold photos (10%, 4/40) than on green-mold photos (3.5%, 2/57), so the check does not discriminate. The old single-photo green rule fired on 65% of healthy photos, so it is not usable by itself. Treat photo-check as a prototype.
- **Cobweb / white mold is watch-only.** Colour and shape alone cannot tell it from healthy white mycelium at this camera resolution.
- **Time-lapse results are synthetic:** 0 false alarms in 41 simulated camera-weeks, green/teal mold found 18/18 (median 4 h). The detector is paused during watering, about 40% of healthy frames in watered runs.
- Millimetre areas rest on a guessed lens scale; timestamps use the laptop's receive time; the JPEG assumptions (libjpeg q80) are not verified.

## 3. What we need from you (checklist)

- [ ] **Camera: locking white balance and exposure** is a recommendation for your own use of the camera (auto settings change colours between photos); the mold part of the FYP does not depend on it. You own the camera firmware.
- [ ] **Firmware fixes: read `09-firmware-review/README.md`**, then on a COPY of your file apply one proposal at a time, compile, bench-check it (each note says how), keep your current file as the fallback. There are 12 diffs (`01`..`12`); `all-fixes.diff` is a reading convenience, not a ready bundle. Bench checks that run the pump need it submerged with the outlet in a container; cooler checks need the hot-side fan on. Priority order is in the README table.
- [ ] **Before enabling Wi-Fi:** apply proposals 02, 04 and 09 first (see `11-wifi-design/spec.md`).
- [x] **Real chamber photos: not needed.** The mold part is now a public-data proof of concept (`15-mold-v3/04-reports/POC-REPORT.md`); we are not asking you for chamber photos, and the mold results must not be quoted as chamber results.
- [ ] **Log casing and watering events** with times (`events.csv`) only if you run the box for your own checks; the FYP mold results do not need them.
- [ ] **Repo access:** Marven needs your `Fyp-balamand` repo URL or username. We would push to a separate branch only, never main, never merge.
- [ ] **Open decisions, as recommendations for you and Marven:** whether resets less than 3 min apart should stay silent (no cooling) and less than 10 min apart no watering (README note); log the reset reason at boot; CO2 bench check of the first 3 min (proposal 09); one probe out of the soil is still wrong (note 08); `save_photos.py` writes ERROR text into the JPEG when the camera stalls (the new reader handles it); the camera protocol choice (`CAPTURE` is the one carrying image bytes); `software.md` is older than your firmware.

### From the independent examiner review (`12-academic-review/review.md`)

An independent reviewer marked the project as **major revisions**. Its main point: the software is well tested, but there is almost no evidence from the physical box. The parts that need you:

- [ ] **Bench evidence for the control box is the biggest gap** (hardware, your decision; not related to mold). Run plan steps 2-6 and 8 with serial logging on, and give Marven the raw logs. Minimum: one multi-hour AUTO run (T / RH / CO2 in band) and one pull-down curve. `10-data-logging` turns a capture into a pass/fail table (`python -m fyplog --replay capture.txt --out out/`). Photos from the ESP32-CAM are no longer needed for the mold results.
- [ ] **Compile check of the diffs.** Only with your OK: a compile-only check on a copy (no board), then the bench check in each proposal note. A Python model that shares the reader's mistakes is not proof.
- [x] **Three camera facts** (real CAM1 JPEG, calibration grid photo, static-scene capture) were meant to remove guesses from the v2.2 detector. They are no longer requested: v2.2 stays an unvalidated prototype on assumed values.
- [ ] **Design decision record.** The 4 Dec brief (1 ESP32, PTC heater, no Peltier) and the current build (2 boards, Peltier) are not reconciled anywhere. Please write one page: which design, when, why. Also pick one camera protocol and name who did which part (the examiner asks).
- [ ] **Say which parts are yours.** Marven's report will carry an AI-use and contribution statement; tell him what you designed, wired, wrote and tested.

Mold detection is described honestly as "v2.2: designed and verified on synthetic data, not validated, weak on public real photos; v3 supervised: in-domain near-perfect, cross-domain FAIL, overall NOT PASSED; healthy-only proof of concept: meets its gates on one controlled Agaricus cabin data set with about 20 healthy photos (approach chosen after the v3 results were seen), fails on bags, inconclusive or high false alarms elsewhere". No real chamber was or will be tested. Do not quote its numbers as real-world or chamber accuracy.

## 4. What Marven will do

- Spot-check the AI-made labels of the public mold-photo test split by hand.
- (Done: the Mendeley set was downloaded and used in the public-data proof of concept.)
- Decide whether the README for you says an AI helper wrote it, and what gets pushed where.

## 5. How to run each package's tests on a laptop

Python 3.10+ with `pytest`. Each package has its own virtual environment; create it once, then run from that folder.

```bash
# Mold detector + photo-check
cd Final-FYP/07-mold-detection/03-code
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests -q            # 338 pass

# Integration (serial stream reader, viewer data); needs pillow, pytest
cd Final-FYP/07-mold-detection/06-integration
python -m pytest -q                            # 48 pass

# Control simulator
cd Final-FYP/08-control-sim
python -m pytest -q                            # 85 pass

# Firmware proposals (Python model of your code, not the firmware)
cd Final-FYP/09-firmware-review/model-patched
python -I -m pytest -q                         # 200 pass

# Data logging
cd Final-FYP/10-data-logging
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                  # 102 pass

# Wi-Fi mock (needs pytest and jsonschema)
cd Final-FYP/11-wifi-design
python -m pytest -q                            # 127 pass
```

If a folder's `INDEX.md` gives a different command, follow that one. None of these tests touches a board or the network beyond localhost.

## Where to look first

1. `09-firmware-review/README.md` (your firmware, ranked).
2. `11-wifi-design/spec.md` (Wi-Fi design and open questions).
3. `07-mold-detection/INDEX.md` (detector, results, limits).
4. `INDEX.md` (everything else).

## Update 2026-12-20 (mold part)
On 2026-12-20 the two chamber cameras worked and photos of the real bed now exist. Two of them were scored informally against the public-photo bank: about 19.7 and 17.6, against a threshold of 8.9. This is the expected domain shift (the bank has never seen this camera, light or bed). It is **not** a disease result, a false-alarm rate or a test of the system. Nothing in the mold part needs a test on your box, and no further photos are required from you for it.
Where this file says no chamber photo will be used, read it as: none is used in any mold result.
