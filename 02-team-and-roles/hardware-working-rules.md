# CLAUDE.md: FYP mushroom chamber (Claude Code)

> Copy of Ameer's local `CLAUDE.md` (his working rules for hardware sessions). Paths refer to his `FYP-mushroom` folder; the map to this repository is at the top of `HANDOFF-HARDWARE.md`.

Read this first in every session. Then read `HANDOFF.md`, followed by `docs/status.md`, `docs/plan.md`, `docs/hardware.md`, `docs/software.md` and `docs/decisions.md`. These files are the source of truth. `original_handoff_17dec/` and `docs/history/` are history only.

## Project

This is a University of Balamand FYP: an automated *Agaricus bisporus* (white button mushroom) chamber in an 80 L clear plastic box, under a $400 cap.

- **Targets:** 18-25 °C, 85-90 % RH, CO2 below 1000 ppm, battery backup, Wi-Fi reporting (Blynk).
- **Purpose:** the chamber runs the whole growing cycle by itself. At the start, the farmer only fills the 15 L water tank and loads colonised compost. After that, the farmer steps in only in an emergency (contamination, or a risk of it).
- **Hardware:** two ESP32 boards (NodeMCU-32S), no Mega, no Raspberry Pi and no laptop in the final system.
  - Sensor board: sensors, relays, Wi-Fi.
  - Camera board: 2 ESP32-CAMs, a DS3231 clock and the LED photo light.

## Working rules (from the user)

- **Tone:** professional and concise. Use short, plain replies.
- **Hardware steps:** one step at a time. Test it, confirm with the user, then move on.
- **Before acting:** ask before any upload to a board, any install, and before switching any relay or load.
- **Serial Monitor:** during any board test, always show it in a **visible window on the user's screen** (the Arduino IDE Serial Monitor, or a PowerShell window started with `Start-Process` running `arduino-cli monitor -p COM5 -c baudrate=115200`). Read the same output from a log file yourself. Close it before an upload, because COM5 is busy otherwise. You may close the IDE's serial monitor yourself when the port is busy.
- **Show your work:** the user wants to see every step on screen.
- **Power before uploads:** switch the 12 V supply OFF before any upload to the sensor board, because the relay pins float during an upload.
- **Safety parts:** work out each part's supply voltage and propose safety parts yourself (fuses, flyback diodes, caps).
- **Reports:** every part gets one final report, `<part> report.docx` + `.pdf`. Each report must have:
  - how it works, and how the ESP32 reads or switches the part
  - a wiring diagram (PDF + PNG)
  - the code
  - Serial Monitor output and tests
  - the problems faced
- **One copy only:** keep a single final copy of each report. Edit in place, with no duplicates and no "(original)" copies.
- **Report placement:** put each build fact only in the report it belongs to. General build facts go in the **physical design report**. Apply new build facts straight to the right reports without asking.
- **Never mention in reports:**
  - a cold-side cooler fan (the cooler has 4 hot-side fans only)
  - the related-projects comparison (`claude_output/research/`): it is for the user's own knowledge, until they ask for a literature review
- **Later:** the user will ask for one whole-project report and give its purpose and design text.

## PC and tools

- **PC:** DESKTOP-TDL1P2V, Windows. Both ESP32 boards show up as **COM5** (CH340, 115200), so check which board is plugged in before any upload.
- **Arduino:** core `esp32:esp32` **2.0.17**. FQBN `esp32:esp32:nodemcu-32s` for both NodeMCUs, and `esp32:esp32:esp32cam` for the cameras.
  - Libraries: OneWire 2.3.8, DallasTemperature 4.0.6, DHT sensor library (Adafruit), RTClib, Blynk 1.4.0.
  - arduino-cli: the Arduino IDE's bundled copy, or `C:\ArduinoCLI`.
  - Example: `arduino-cli compile --fqbn esp32:esp32:nodemcu-32s <sketch_dir>` then `arduino-cli upload -p COM5 --fqbn esp32:esp32:nodemcu-32s <sketch_dir>`.
- **Python:** Python 3.12 (user scope) with python-docx, Pillow and PyMuPDF. Word 16 exports the PDFs. The report builders in `claude_output/scripts/<part>/` use python-docx, and the schematics use reportlab (`pip install reportlab` if it's missing). Thonny's Python has Pillow 11.3 for the camera laptop scripts.
- **Old working folder:** `Desktop\claude_output`. During the copy it was mirrored into `pc_desktop_claude_output/`. It holds the PC-only, updated reports (pump, relay, DHT22, DS18B20, soil, CO2, thermal study) and `camerascode_v2\` (the laptop camera scripts and calibration JSON actually in use).
- **Flashing an ESP32-CAM:**
  1. Wire camera U0T → NodeMCU TX0 and U0R → RX0 (straight, not crossed).
  2. Connect camera IO0 → GND and NodeMCU EN → GND.
  3. Switch the 5 V on and press camera RESET.
  4. When done, take IO0 and EN off GND and restore the GPIO wires.

  "No answer" has always meant wiring, IO0, a missing GND, or the supply being off.

## Hard safety rules

- **Cooler wiring:** TEC returns must be short and 2.5 mm² or thicker, on screw terminals. A thin common negative burned on 16 Dec.
- **Fuses:** none fitted yet. No unattended cooler or heater run until they are.
- **Heater:** CH5 (cool) and CH6 (heat, reversed) must never be ON together. The heater is limited by code only, because the TS1 thermostat is not fitted, so never leave heating unattended for long.
- **ESP32 power:** never connect both USB and VIN.
- **Ground:** one common GND for everything. The relay looping on 19 Dec was a missing ESP32 GND.
- **Float switch:** wire it straight to the pins, not through breadboard holes.
