# Final year project: mushroom chamber

A small chamber for growing mushrooms: two ESP32 boards control climate (cooler, fans, humidifier, pump) and ESP32-CAMs
watch the crop. Around the hardware are a laptop mold check, a web app for the farmer and the project documents.

This repository holds the software, studies and documents. **State on 19 December 2026.**

## Read this first: what is and is not proven

- **No mold result comes from a real chamber, and none is planned.** The mold work is a proof of concept on public
  photo data sets.
- **The board firmware has 3 high-severity safety bugs** found in simulation (`18-firmware-sim/REPORT.md`): a typo on
  the serial line stops all automatic control, manual mode has no fail-safe or time-out, and a pulled soil probe makes
  the pump run again and again. **Do not leave the real boards running unattended.**
- Nothing was flashed or run on a board by this work. Board behaviour comes from compiling and simulation.

## Mold detection results

| study | result |
|---|---|
| Colour-rule photo check (v2.2) | fails on real public photos |
| Supervised model (v3) | near-perfect inside one data set, fails on another: **overall NOT PASSED** |
| Healthy-only proof of concept, D-ZEN (one Agaricus cabin) | **PASS**: AUC 0.999, recall 650/652, false alarms 6/167 |
| same, D-MEND (growing bags) | **FAIL**: AUC 0.782, recall 24/128 |
| same, D-HF | inconclusive (very few test photos) |
| same, D-M18K (healthy time lapse) | 35 of 45 healthy photos alarmed |

The one pass is on a controlled cabin where lighting or session shortcuts are possible, and the approach was chosen
after the v3 results were seen. Do not quote it as chamber accuracy. Details: `15-mold-v3/04-reports/`.

The AI second opinion (Claude Opus) and the farmer e-mail are **built but never run for real**: no API key, no mail
settings. Both are outside the tested results.

## The chamber app

Live at <https://oradion.tech/chamber/> with no sign-in, showing **made-up demo data** (no board has reported).

- Presentation: `/chamber/present.html`. How the mold check works: `/chamber/ai.html`.
- "Check now": `/chamber/check.html`. It needs a program on a laptop holding a camera key; without it the page reports
  no camera. See `20-iot/CHECK-NOW.md`.

Run it on your own computer (Python 3, no packages), from `20-iot/`:

```bash
python3 server/server.py --static ../21-farmer-ui/web --open --demo
```

Then open <http://127.0.0.1:8770/?lang=en> (or `?lang=ar`).

## The mold demo on a laptop

Needs the Python environment in `15-mold-v3/.venv` and the downloaded public data (neither is in the repository; see
`15-mold-v3/09-demo-tuesday/INDEX.md` and `15-mold-v3/01-data/DATASETS.md`). From `15-mold-v3/09-demo-tuesday/`:

```bash
../.venv/bin/python -I live_demo.py --replay
```

Then open <http://127.0.0.1:8765>. Replay shows stored public photos, not a camera. Script: `DEMO-SCRIPT.md`.

## Folder map

`INDEX.md` is the full map. The main folders:

| folder | contents |
|---|---|
| `07-mold-detection/` | first detector (v2.2), integration with the camera serial stream |
| `08` to `11` | control simulator, firmware fix proposals, log checks, Wi-Fi design |
| `15-mold-v3/` | public-data studies, live demo, second opinion |
| `16-thesis/`, `17-defence/` | thesis (still has TO FILL gaps) and defence pack |
| `18-firmware-sim/` | compile and simulation of every board sketch |
| `19-ml-video/` | explainer video about the machine learning (`out/ml-explainer.mp4`) |
| `20-iot/`, `21-farmer-ui/` | server, simulated board, web app |
| `22-presentation-redesign/` | app redesign and examiner presentation |

For the hardware owner: `HANDOFF-AMEER.md`.
