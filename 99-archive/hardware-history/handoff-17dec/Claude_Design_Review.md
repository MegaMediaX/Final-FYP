# Claude design review: mushroom farm FYP (4 Dec 2026)

Source of truth: Ameer's design brief, pasted 4 Dec 2026. Nothing has been built, flashed or changed. These are proposals only.

## 1. Understanding
- 17-day *Agaricus bisporus* cycle on pre-colonized compost, in an 80 L clear PP box (680 x 465 x 360 mm).
- $400 cap, judged partly on budget and energy efficiency. Must work offline, with unreliable mains.
- One ESP32 owns every sensor and relay and keeps running without the laptop.
- One ESP32-CAM, in a 3D-printed box on top of the lid, sends JPEGs over local WiFi to the laptop.
- The laptop runs the mold check: RGB grid cells (no grayscale, no CNN) and growth rate per cell, with the baseline reset at casing.

## 2. Real flaws in the brief, with fixes (numbers are estimates)
1. **Power path.** The charger holds the battery at about 13.6 V. After a Schottky that is still about 13.2 V or more, which beats the 12 V SMPS. So the battery carries the load while mains is on, and the 1.25-2 A charger cannot keep up with the 6 A heater.
   **Fix:** set the SMPS to about 13.2 V (check its adjust range) and use a silicon diode (about 0.9 V drop) in the battery path. Confirm with a meter that there is about 0 A in the battery diode while mains is on.
2. **Battery runtime.** Lead-acid should stop at about 50% depth of discharge, which leaves about 42 Wh usable. That is about 2.8 h at 15 W, or about 1.2 h with the heater at 30% duty.
   **Fix:** add a voltage divider from the SMPS side to an ADC pin so the ESP32 can detect a mains cut. On battery, turn off the heater, pump and LEDs. The compost plus 10 L of water (about 115 kJ/K) loses only about 0.7 C per hour with 10 mm foam.
3. **Fans "continuous" during pinning.** One 80 mm fan gives about 790 air changes per hour in 80 L. Replacing that outside air's moisture needs hundreds of g/h, while a 5 V disc gives tens of g/h, so RH would drop below 85% and abort the pins.
   **Fix:** drive the fans from CO2 (below 1000 ppm) in short bursts in every stage.
4. **Atomizer depth.** The disc needs 2-5 cm of water above it, but the bay starts at 300 mm.
   **Fix:** mount the disc in a floating holder (about $1). Test that mist still reaches the panel outlet at 330-350 mm when the water level is low.
5. **Foam over the lid.** The camera looks through the lid.
   **Fix:** cut a lens-sized hole in the foam and the blackout. Check how clear the PP lid actually is, and fit a small acrylic window if it is hazy.
6. **Minor items.**
   - Mount the PTC on standoffs away from the PP walls, because its plateau can be hotter than PP tolerates.
   - Use a slow-blow fuse on the heater, because of the cold inrush.
   - Remove the coin-cell charging diode on ZS-042 type DS3231 boards when using a CR2032.
   - Store the casing start time in NVS so the day counter survives resets.

## 3. Camera box on the lid
- It is consistent with the brief, because the camera stays outside the chamber air.
- Press the lens against the lid with a matte black ring that seals to the lid. This blocks reflections of the LED strips off the lid underside and stops room light leaking in.
- The box insulates and slightly warms that patch of lid, which helps against fog. Still run the fog test first.
- The distance from the lens to the casing is fixed. Check the wide-angle lens's field of view against it, so the whole bed is in frame.
- Make the box light-tight, with no plain vents. Print it in PETG if it sits near the heater; PLA is fine otherwise.

## 4. As-built pin record compared with the brief
The pin record (FYP_Components_and_Connection_Pins.txt) still describes the old build: two NodeMCUs, two cameras on wired UART, and no WiFi. The architecture choice is pending with Ameer.

| Item in the record | Conflict | Proposed fix |
|---|---|---|
| DHT11 x2 on P27 / P32 | They cap at 80% RH, but 95% is required | DHT22 x2 on the same pins, with the same library |
| DS3231 on the camera board | The board counting days has no clock | Move it to the controller, P21 SDA / P22 SCL. Confirm a coin cell is fitted |
| MH-Z14A PWM on P36 | ABC cannot be turned off over PWM | Use UART: TXD/RXD to UART2 (P16/P17 on the controller) |
| One soil probe on 3V3 (P34) | The brief has two probes, pulsed | Second probe on P35 (ADC1). Power both from one GPIO |
| S-100-5 (5 V 20 A) | Loads need 12 V, and 5 V must run from the battery | 12 V 20 A SMPS plus XL4016. The S-100-5 has no role |
| HW-131 feeding CO2 | It has no role in the brief's design | CO2 power comes from the 5 V buck rail |
| Peltier assembly | Rejected in the brief | Leave it out |
| "USB humidifier" | The brief uses a 5 V disc in the reservoir | Identify the device first |
| SHX-150 pump | None. It is submersible, up to 12 V, 60-300 cm head | Use it and save $5 |
| 2x 8-channel relay boards | None, if the board has a JD-VCC jumper | Use one and keep the other as a spare |
| DS18B20 x2 | None | Second probe watches a second spot in the casing |
| 2x ESP32-CAM | None | Use one, keep the other as a spare. The NodeMCU bridge method can program it |

**Still to buy:** DHT22 x2, PTC heater, 2x 80 mm fans, float switch, override button, LED strips and diffuser, 12 V SMPS, 7 Ah battery, charger, diode, fuses, XL4016.

## 5. Open items (from the brief, updated)
1. Project deadline. It decides whether cooling is needed; December probably means no.
2. Compost supplier.
3. Supplier stock and prices, then rebuild the BOM.
4. Wide-angle ESP32-CAM, lid fog test and lid clarity.
5. Laptop power during cuts.
6. Status output if the laptop is off.
7. Headroom on the 5 V rail.
8. Not yet designed: grid detection algorithm, GPIO map, two-mode control logic, fail-safes, test checklist.
9. Rebuild the outdated BOM (HTML and XLSX).
10. Architecture choice: the brief's one-ESP32 + WiFi design, or the wired two-board build.
