# FYP mushroom chamber: handoff (19 Dec 2026)

> **Update, 19 Dec night:** the sketches now use the new CH2/CH3 pins (pump GPIO19, fans GPIO23), with safety, soil-probe, temperature-probe and camera fixes. Everything compiles; **nothing has been uploaded or tested on hardware**. Older notes below about the old map in the code no longer apply to the source. Boards still run the old firmware. `automatic_control_code` is now blocked from compiling; manual mode is unchanged and still skips the safety cut-offs.

> **Where these files are in this repository.** This handoff was written for Ameer's local `FYP-mushroom` folder. In Final-FYP:
>
> | Handoff path | Repository path |
> |---|---|
> | `CLAUDE.md` | `02-team-and-roles/hardware-working-rules.md` |
> | `docs/status.md` | `03-status-and-progress/status-2026-12-19-hardware.md` |
> | `docs/plan.md` | `04-remaining-work/hardware-plan-2026-12-19.md` |
> | `docs/hardware.md`, `software.md`, `decisions.md` | `01-project-overview/` |
> | `claude_output/sensorcode/`, `camerascode/`, `iot/` (code) | `23-firmware/sensor-board/`, `camera-board/`, `blynk-iot/` |
> | all reports, diagrams, photos, datasheets; `claude_output/scripts/` | `06-deliverables/hardware-reports/` (scripts in `scripts/`) |
> | `docs/history/`, `original_handoff_17dec/`, early tests | `99-archive/hardware-history/` |
> | `pc_desktop_claude_output/` | spread into the folders above (newest copy of each file kept) |
>
> Not in the repository: `uploads/` (chat photos), raw serial logs, `claude_output/research/`.

This is a University of Balamand FYP: an automated *Agaricus bisporus* chamber in an 80 L clear box, under a $400 cap. It holds 18-25 °C, 85-90 % RH and CO2 below 1000 ppm, and has battery backup and Blynk Wi-Fi reporting. The goal is a fully autonomous growing cycle.

This folder is the complete project, handed to Claude Code on the PC. It replaces the 17 Dec handoff set and the first 19 Dec `HANDOFF.md`.

## Read in this order
1. `CLAUDE.md`: rules, tools and safety (Claude Code loads it automatically).
2. `docs/status.md`: what works now, board state, problems faced today.
3. `docs/plan.md`: next steps in order.
4. `docs/hardware.md`: build, pins, relay wiring, power, fuses, caps.
5. `docs/software.md`: code files, thresholds, commands, known code gaps, Blynk.
6. `docs/decisions.md`: settled decisions and the short history.

## Where things stand
- **Sensors:** all checked inside the box on 19 Dec and pass, except the float, which reads 0 and still needs its lift test.
- **Relay board:** the looping was fixed (missing ESP32 GND). A 2 s blip at power-up remains.
- **Actuators:** each passed a manual test on 17 Dec. The pump still needs its 12 V re-test.
- **Peltier:** CH7 cools and CH6 (reversed) heats (CH5 is now the LED light; relay map changed on the evening of 19 Dec, see `01-project-overview/hardware.md`). The code compiles but has never run on hardware, and it still uses the old relay map.
- **Not fitted yet:** fuses, capacitors, battery backup, the TS1 thermostat, the XPS foam.
- **Software gaps:**
  - The main code needs a water-low interlock plus the fan bursts and the humidifier safety logic merged in.
  - The Blynk code is outdated and not uploaded.
  - The Blynk account doesn't exist yet.
- **Sensor board:** runs the 19 Dec sensor-only test sketch, with all relays held OFF.

## Folder map
| Path | Contents |
|---|---|
| `CLAUDE.md`, `HANDOFF.md`, `docs/` | The handoff (updated `.md` files) |
| `docs/history/` | Older `.md` files kept for reference: the 17 Dec handoff set, design brief, reviews, the 4-17 Dec `chat_history.md`, READMEs |
| `claude_output/sensorcode/` | Sensor-board code (heat_cool, fan, humidifier, water level) and `docs/` with the reports: cooler, fans, humidifier, water level, water tank, physical design. Also photos and diagrams |
| `claude_output/camerascode/` | Camera controller and firmware, laptop colour check, camera report and diagram |
| `claude_output/iot/` | Blynk code for both boards, `secrets.h` placeholders, README with the Blynk setup |
| `claude_output/scripts/` | Python builders for every report, schematic and graph |
| `claude_output/research/` | Related-projects comparison (knowledge only, not for reports) |
| `claude_output/handoff_updates/` | Superseded 17 Dec edits |
| `original_handoff_17dec/` | The handoff zip from 17 Dec: older code, the older reports as they were, thermal study, datasheets, wiring tests, archive |
| `uploads/` | Photos sent in the chat |
| `pc_desktop_claude_output/` | Copy of the PC's `Desktop\claude_output`, made during the setup. It has the **updated** pump, relay, DHT22, DS18B20, soil, CO2 and thermal-study reports, plus `camerascode_v2\` (the laptop scripts and calibration in use) |

## Reports
- **This folder:** cooler, fans, humidifier, water level, water tank, physical design and camera.
- **PC only:** pump, relay, DHT22 (humidity sensor), DS18B20 (temperature), soil moisture, CO2 and thermal study (updated 18-19 Dec). Their copy is in `pc_desktop_claude_output/sensorcode/docs/` and `thermal_study/`.
- **Not written yet:** IoT report, battery/power report, whole-project report.
- **Due:** the relay-looping fix (ESP32 GND) goes in the relay report's "problems faced" section.

## Starter prompt for Claude Code
Open a terminal in `Documents\FYP-mushroom`, run `claude`, then paste:

```
Read CLAUDE.md, HANDOFF.md and the docs/ files. Tell me in five lines what you understand and propose the next step from docs/plan.md. Do not touch the boards yet.
```
