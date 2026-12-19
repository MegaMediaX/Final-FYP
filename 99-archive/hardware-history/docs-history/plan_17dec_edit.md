# Plan: remaining steps and pass tests

Last updated: 17 Dec 2026. The order was agreed with Ameer on 11 Dec. Work one step at a time: test, confirm, then move on.

## Settled design (do not reopen without a real flaw)

- Two ESP32 boards only. The sensor board runs sensors, relays and Wi-Fi. The camera board runs two ESP32-CAM and the DS3231.
- Chamber range 18-25 °C, RH 85-90 %, CO2 below 1000 ppm.
- Cooler: 4 Peltier modules on a 200 mm cold plate with fins, split into two halves (A+B on CH5, C+D on CH6), because each relay channel is rated 10 A. Cold-side fans on CH4. Needs 5 cm XPS outside the box (2 cm is the minimum, and only with a fan on the cold side).
- Camera (changed 17 Dec by the team): two ESP32-CAM on opposite end walls of the box, outside the chamber air, each in a light-tight housing looking in through the clear wall. Both take a photo on a schedule (interval set by command, kept on the camera board). Mushroom status is judged from colour on the laptop (RGB grid cells, mushroom_status.py). Replaces the single top-view camera.
- Relay board: 8-channel, 5 V, active high. Six channels used.
- Power: 12 V main supply plus two 12 V batteries as backup through Schottky diodes, low-voltage cut-off, buck to 5 V.

## Step plan

| Step | Item | State | Pass test |
|---|---|---|---|
| 0 | Fuses and capacitors fitted | Not started | Every fuse in hardware.md is in place. Voltage drop checked on each TEC return. |
| 1 | Relay board click test | Passed 11 Dec | All relays click on command |
| 2 | Fans (CH2, intake and exhaust) | Next | Both fans run on command in manual mode. Fuse and flyback fitted. |
| 3 | Humidifier (CH1) | Not started | Misting starts when relay closes and stops when it opens. Water level and float checked. |
| 4 | Pump (CH3) | Passed 15 Dec | Water flowed on a 5 s pulse. 10 min lockout works in automatic mode. |
| 5 | Cooler (CH4 fans, CH5 and CH6 TEC halves) | Short manual runs passed 16 Dec | Automatic cooler sequence runs on command. Each half holds about 2 min then 30 s at full load without warmth. Current and voltage-drop checked. Fuses fitted first. |
| 6 | All actuators in automatic mode | Not started | Automatic mode holds 18-25 °C, 85-90 % RH and CO2 below 1000 ppm for a full run. |
| 7 | Wi-Fi IoT reporting | Not started | Readings and relay states reach the farmer's device over Wi-Fi. Loss of Wi-Fi does not stop control. |
| 8 | Full pull-down test | Not started | The cooler holds 18-25 °C in the box. Results recorded in the thermal report. |

## Before any unattended run

1. All fuses in hardware.md fitted, and each one sized below its wire rating.
2. TEC return wires short, thick and on screw terminals. Voltage drop under 0.1 V.
3. Measure cooler current at 12 V (expected 14-16 A per the thermal study) and record it.
4. No one using the PC during a relay test.

## Remaining work before the final demo

1. Confirm the 12 V supply label photo and rating.
2. Camera link: CAPTURE protocol (settled 17 Dec). Controller v2 written 17 Dec (schedule, INT command). Test Camera 1 alone, then Camera 2, then both on the schedule.
3. Mushroom status on the laptop: mushroom_status.py written 17 Dec (classes: healthy, browning, yellowing, green mold, blue mold). Calibrate thresholds from real photos with a white card in each view.
4. Power path and battery: check the charger output against the 12 V supply, and measure battery runtime with a meter.
5. Fail-safes: relays off at boot, sensor ERR switches the device off, and a Wi-Fi loss rule.
6. Side-wall fogging test at both camera positions, and lens holes in the 5 cm XPS at both end walls, before printing the camera housings. Fixed lighting for the photos (white card in view now; lighting source still to decide).
7. Final report data and photos for each step.

## Design flaws still to close

From the 4 Dec review:

- Power path: the charger holds the battery near 13.6 V. Use a silicon diode or Schottky as set out above, and check the battery does not feed the load while mains is on.
- Battery: lead-acid should not drop below about 50 %. The low-voltage cut-off module handles this. Mains-loss detection should shut off the heater, pump and LEDs on battery.
- Fans: run them in CO2-driven bursts during pinning. Continuous fans (about 790 air changes per hour) stop the humidifier holding 85 %.
- Atomizer: it needs a floating holder, and mist must reach the outlet with low water.
- Foam on the end walls: cut a lens hole at each camera. Check how clear the PP wall is and whether it fogs at 85-90 % RH.

## Risks to watch

- Cooler current at 12 V is an estimate (14-16 A). Measure it before the fuse is final.
- A short on the battery side can deliver very high current. Fuse before the relays.
- Humidity above 80 % can fog the sensors. Keep the DHT22 out of direct mist.
- The pump can run dry if the water is low. Keep it submerged.
