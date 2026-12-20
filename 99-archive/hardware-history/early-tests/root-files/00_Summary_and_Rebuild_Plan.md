# FYP: summary and rebuild plan (4 Dec 2026)

## Files in this folder
| File | What it is |
|---|---|
| `00_Summary_and_Rebuild_Plan.md` | This file: a short summary and the staged rebuild plan |
| `Ameer_Design_Brief_2026-12-04.md` | Your design brief as you pasted it. It is the source of truth |
| `Claude_Design_Review.md` | Flaws found in the brief, notes on the camera box, the pin-record check and open items |
| `Claude_REVIEW.md` | Review of the old handover export (Desktop\Claude project files) |
| `FYP_Components_and_Connection_Pins_as_received.txt` | Your as-built pin record, unchanged |
| `Claude_Main_UART_Monitor\Claude_Main_UART_Monitor.ino` | Old monitor sketch with its compile error fixed. Old wired design only |

## What the project is
A fully automated *Agaricus bisporus* (button mushroom) farm in an 80 L clear box, for a graded course project. Harvesting is manual; everything else is automated. The hard budget cap is $400, and it must run offline through unreliable power for one 17-day cycle.
- One ESP32 runs every sensor and relay: heating, misting, watering and ventilation.
- One ESP32-CAM, in a 3D-printed box on the lid, sends photos to a laptop.
- The laptop detects mold by comparing RGB grid cells over time.

## Where the old work stopped
The old two-board wired build got two things working:
- Each camera captured a photo into RAM.
- Camera messages reached the controller.

Never tested: commands to the cameras, any sensor reading, saving a photo, and any relay. Its pin record conflicts with the brief in several places (see `Claude_Design_Review.md`, section 4).

## Decisions waiting on you
1. **Architecture:** the brief's one ESP32 with a WiFi camera (recommended), or the wired two-board build.
2. **Whether you accept the brief flaws in the review:** power path, battery runtime, pinning fans, atomizer float, lens hole in the foam.
3. **Your project deadline.** It decides whether cooling is needed.

## Rebuild plan (one stage at a time, with a test at the end of each)
1. **Parts:** finalize the BOM from supplier replies and reuse the parts you own (see the review).
2. **Controller sensors:** DHT22 x2, DS18B20, soil x2 (pulsed), MH-Z14A over UART with ABC off, DS3231, float switch and button. Test each sensor alone, then all of them together, sampled once per minute.
3. **Camera:** fixed white balance and exposure, WiFi upload to the laptop, a lid fog test and a framing check.
4. **Mold detection on the laptop:** grid cells and sub-cells, RGB comparison, growth rate per cell, baseline reset at casing, and logging.
5. **Control logic:** two threshold sets (case run vs pinning/fruiting), CO2-driven fan bursts, and heater, mist and water rules.
6. **Power and fail-safes:** mains-loss detection and load shedding, sensor-failure handling, and the relays set off at boot.
7. **Integration:** a full test run, then the report data.

No code has been written and nothing has been flashed. Your original files are unchanged.
