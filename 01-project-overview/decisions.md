# Decisions and history (17-19 Dec 2026)

Settled decisions. Don't reopen them without a real flaw, and say why if you do.

| Date | Decision |
|---|---|
| 17 Dec | Pump flyback diode 1N4007. Camera protocol CAPTURE. DHT22, not DHT11. |
| 17 Dec | Humidifier and fans were bench-tested without fuses or caps (short, attended runs). Fuses and caps go in before the final build. |
| 17 Dec | Two ESP32-CAMs on opposite walls take scheduled photo pairs, and status is judged by colour. The cameras run off the shared 12→5 V buck. |
| 17 Dec | The photo light is 2 LED backlight strips in parallel on CH7 (camera GPIO27). They switch on 2 s before each photo. The mushrooms themselves need no light. |
| 17 Dec | Colour actions (Penn State, Teagasc, UC Davis, UCD): dull or off-white → harvest. Brown → discard. Yellow spots → blotch, discard. Dark green → Trichoderma. Blue-green → Penicillium. Pink fluff → cobweb. Open gills → harvest now. White mould can't be detected by colour. |
| 18 Dec | Camera AEC set to 120 on both cameras. Shadows are excluded from the mould check (mold_v_min 0.45). Final calibration happens in the box. |
| 18 Dec | No Mega, Raspberry Pi or laptop in the final system. IoT (Blynk) first, ML later. |
| 18 Dec | The float is a reed on/off switch, not resistive. It's flipped to NO for fail-safe: closed = water OK. It has a 3 mm dead zone. |
| 18 Dec | Battery pack in parallel with diode-OR backup. The PSU sits inside the electric box. |
| 18 Dec | The pump moved to 12 V. The cooler keeps 4 hot-side fans and no cold-side fan (never mention this in reports). |
| 18 Dec | The water tank must hold 15 L, and the stress analysis is reported at 15 L. |
| 18 Dec | The CO2 sensor uses 4 of its 7 wires over UART (more accurate than analog or PWM). |
| 18 Dec | Report rules: each fact goes only in its own report, general facts go in the physical design report, and there is one copy of each report. Apply new build facts without asking. |
| **19 Dec** | **The Peltier now heats as well as cools** (this replaces the 18 Dec "no heating" decision). CH5 cools from 25 to 18 °C. CH6 is reversed and heats from 18 to 20 °C, with a 10 min wait between modes. Heating is capped at 5 min on / 3 min rest and cut off above 27 °C. Code: heat_cool_control_code. Cooler report sections 9-10, diagram Rev E. |
| 19 Dec | TS1 thermostat removed, not fitted (the user decides later). XPS foam not fitted for now. Reports describe the bare box. |
| 19 Dec | Wire nets fitted on the intake and exhaust fans (fans report). |
| 19 Dec | 12 V relay chain runs COM7 → COM3 with the loads on NO. |
| 19 Dec (evening) | **New relay map** (replaces the COM7 row above and the CH5/CH7 channels in the Peltier and 17 Dec light rows): CH1 humidifier 5 V, CH2 pump 5 V, CH3 chamber fans 12 V, CH4 cooler fans, CH5 LED strips (camera GPIO27), CH6 TEC C+D heating, CH7 TEC A+B cooling, CH8 unused. 12 V into COM5, then COM6 → COM7 → COM4 → COM3. Relay diagram Rev D. Control code not yet updated. |
| 19 Dec | Project purpose: a fully autonomous Agaricus cycle. The farmer only fills the tank and loads colonised compost, and steps in only in an emergency. |
| 19 Dec | Always show the Serial Monitor in a visible window on the user's PC during tests. |
| 19 Dec | The related-projects comparison (`claude_output/research/`) is for the user's own knowledge. Keep it out of all reports for now. |

## Short history

- **4-17 Dec:**
  - Design brief, sensor tests, relay test, pump test (15 Dec).
  - Cooler short runs and the burned-return incident (16 Dec).
  - Details are in `original_handoff_17dec/chat_history.md`.
- **17 Dec:**
  - Humidifier and fan code and reports; manual tests passed.
  - Float first tried as resistive (failed, breadboard).
  - Camera redesign to two cameras: controller v2/v2.1, cameras reflashed, LED light added, white-object tests.
- **18 Dec:**
  - Camera AEC fix and white calibration.
  - Blynk code for both boards.
  - Float solved (reed switch, breadboard fault).
  - Battery backup design, sensor placement, cooler report.
  - Water tank report and stress analysis, physical design report.
  - The 7 older PC reports updated on the PC; pump on 12 V; 4 hot-side fans.
- **19 Dec:**
  - First consolidated handoff written.
  - Peltier heat/cool code, report and diagram; heat-limit study; thermostat and foam removed from the current build.
  - Related-projects comparison (for knowledge only).
  - Wire nets on the fans.
  - Sensor check inside the box (all pass except the float); relay looping fixed (missing ESP32 GND); soil probe 2 reseated.
  - The user is moving to Claude Code on the PC.
