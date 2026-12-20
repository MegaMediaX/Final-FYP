# Plan: remaining steps and pass tests

Last updated: 17 Dec 2026. The order was agreed with Ameer on 11 Dec. Work one step at a time: test, confirm, then move on.

## Settled design (do not reopen without a real flaw)

- Two ESP32 boards only. The sensor board runs sensors, relays and Wi-Fi. The camera board runs two ESP32-CAM and the DS3231.
- Chamber range 18-25 °C, RH 85-90 %, CO2 below 1000 ppm.
- Cooler: 4 Peltier modules on a 200 mm cold plate with fins, split into two halves (A+B on CH5, C+D on CH6), because each relay channel is rated 10 A. Cold-side fans on CH4. Needs 5 cm XPS outside the box (2 cm is the minimum, and only with a fan on the cold side).
- Camera: one ESP32-CAM in a light-tight box on top of the lid, looking down through the clear lid. Mold detection is RGB grid cells on the laptop.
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
2. Camera link: use the CAPTURE protocol (settled 17 Dec), then test Camera 1 and Camera 2 one at a time.
3. Mold detection on the laptop (grid cells, RGB comparison, logging).
4. Power path and battery: check the charger output against the 12 V supply, and measure battery runtime with a meter.
5. Fail-safes: relays off at boot, sensor ERR switches the device off, and a Wi-Fi loss rule.
6. Lid fogging test and a lens-hole check on the foam before printing the final camera box.
7. Final report data and photos for each step.

## Design flaws still to close

From the 4 Dec review:

- Power path: the charger holds the battery near 13.6 V. Use a silicon diode or Schottky as set out above, and check the battery does not feed the load while mains is on.
- Battery: lead-acid should not drop below about 50 %. The low-voltage cut-off module handles this. Mains-loss detection should shut off the heater, pump and LEDs on battery.
- Fans: run them in CO2-driven bursts during pinning. Continuous fans (about 790 air changes per hour) stop the humidifier holding 85 %.
- Atomizer: it needs a floating holder, and mist must reach the outlet with low water.
- Foam on the lid: cut a lens hole. Check how clear the PP lid is.

## Risks to watch

- Cooler current at 12 V is an estimate (14-16 A). Measure it before the fuse is final.
- A short on the battery side can deliver very high current. Fuse before the relays.
- Humidity above 80 % can fog the sensors. Keep the DHT22 out of direct mist.
- The pump can run dry if the water is low. Keep it submerged.
