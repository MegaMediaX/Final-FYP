# Handoff: read this first

For the partner (megamediax). Owner: Ameer. Repo: Fyp-balamand (private). Last updated 17 Dec 2026.

## What you are getting

A mushroom farm build in progress. Sensors, relay board and pump are tested. The cooler's two halves have passed short runs, but the cooler has NOT yet been run with fuses, and it had a wiring incident on 16 Dec (see status.md). Fans, humidifier, automatic mode, Wi-Fi and the full pull-down test are still to do.

Read in this order:

1. `status.md`: what works, the cooler incident, what is open, what is next.
2. `plan.md`: the remaining steps, each with a pass test.
3. `hardware.md`: pins, relays, fuses, capacitors, power.
4. `software.md`: code files, serial commands, thresholds.
5. Then the per-part packages in `sensorcode/docs/` (report, schematic, photo, graph).

## Folder map

| Path | What is inside |
|---|---|
| `status.md`, `plan.md`, `hardware.md`, `software.md`, `handoff.md` | The five handoff files |
| `00_Summary_and_Rebuild_Plan.md`, `Ameer_Design_Brief_2026-12-04.md` | Design brief and summary (4 Dec) |
| `Claude_Design_Review.md`, `Claude_REVIEW.md` | Review of brief flaws and the old handover |
| `FYP_Components_and_Connection_Pins_as_received.txt` | 4 Dec pin record. Partly superseded, see hardware.md |
| `sensorcode/` | Current sensor board code, reports, schematics, test graphs and photos |
| `camerascode/` | Camera code, live view script, datasheets and camera wiring |
| `thermal_study/` | Chamber heat study and cooler sizing report |
| `scripts/pump/` | Scripts that generate the pump report and schematic |
| `Claude_Wiring_Test/` | Wiring test sketches (7 Dec) for sensor, camera and ESP32-CAM |
| `archive_superseded/` | Old two-board capture and UART sketches. Do not use for the current build |
| `chat_history.md` | Condensed project chat and thread history (4 to 17 Dec). Partial: the middle of the sensor thread (7 to 16 Dec) is not captured. See its coverage section. |

## Safety before anything is powered

- Switch the 12 V supply off before any wiring change.
- Fuses are not fitted yet. Do not run the cooler unattended until they are (hardware.md has the list).
- TEC return wires must be short and thick (2.5 mm² or battery cable), on screw terminals, with no breadboard, dupont or twisted joints. Voltage drop under 0.1 V.
- Use one power source at a time for the sensor board: USB or VIN, never both.
- Common ground: the buck, relay board, pump, sensor board and cooler return share one ground through thick wire.
- Do not run TEC tests while someone is typing on the PC. Commands get blocked and a TEC can stay on.
- Mains work is not part of this repo. Leave it to someone qualified.

## Working rules (from Ameer)

- Professional, concise tone. This is a senior engineering project.
- One hardware step at a time: test, confirm with Ameer, then move on.
- Ask before any diagram or image, before any installs, and before any Arduino action (compile, upload, Serial Monitor changes).
- Keep the chamber at 18-25 °C.
- Work out each part's supply voltage and propose safety parts (fuses, flyback diodes, level shifters) yourself.
- Each tested part gets a package in `sensorcode\docs` (on Ameer's PC, `Desktop\claude_output\sensorcode`): code, a schematic wiring diagram (PDF and PNG), a report (PDF and DOCX) with wiring, code version, tested values and trials, photos and graphs. Edit existing reports in place, no duplicates.
- Never modify Ameer's original files. Put outputs in the export folder.

## PC and board details

- PC: DESKTOP-TDL1P2V, Windows. Export folder: `Desktop\claude_output`. Sensor and camera code kept separate: `sensorcode\` and `camerascode\`.
- Sensor and camera boards show as COM5 (CH340, 115200 baud). Ask which board is plugged in before any upload.
- Upload uses the Arduino IDE's bundled arduino-cli. Close the IDE and Serial Monitor on COM5 first.
- Libraries: OneWire, DallasTemperature, DHT sensor library, RTClib.
- The cloud container cannot compile the ESP32 core. Compile on the PC.

## How to continue (starter prompt for a new Claude project)

Create a new Claude project for the partner, add this handoff folder (or the zip) to its files, then paste this as the first message:

```
I am continuing an FYP project: an automated Agaricus mushroom farm in an 80 L clear box, $400 cap, University of Balamand. Targets: 18-25 °C, 85-90 % RH, CO2 below 1000 ppm, offline backup power, Wi-Fi reporting.

Read the handoff files first, in this order: status.md, plan.md, hardware.md, software.md, handoff.md. Treat them as the source of truth. chat_history.md is the condensed record of the earlier chat and threads (dates and speakers); use it for background and for why decisions were made, but the status and design files win where they differ. Do not reopen settled design decisions unless there is a real flaw, and say why.

Working rules: professional and concise. One hardware step at a time: test, confirm with me, then move on. Ask before making any diagram or image, before any install, and before any Arduino compile or upload. Work out each part's supply voltage and propose safety parts yourself. Each tested part needs a package: code, schematic wiring diagram (PDF and PNG), report (PDF and DOCX), photos and graphs.

Current state: sensors, relay board and pump are tested. The cooler's two TEC halves passed short runs but have NOT been run with fuses. Fuses and capacitors are still to be fitted. Next: fuses, then cooler automatic test, fans, humidifier, automatic mode, Wi-Fi, pull-down test.

Settled: pump flyback diode is 1N4007, and the camera protocol is CAPTURE. Do not reopen these without a real flaw.

Start by reading status.md, then tell me in five lines what you understand, and the next step you propose. Do not run anything on the boards yet.
```

## What is not decided

- Whether the cooler is required for the project deadline. The 10 Dec study uses 35 °C outside as its design case.

## Contact

Ameer is the owner. Send questions through the project thread.
