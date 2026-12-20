# Status: FYP Agaricus mushroom farm

Last updated: 17 Dec 2026. Owner: Ameer. Partner: megamediax.

## Summary

An automated *Agaricus bisporus* farm in an 80 L clear box, under a $400 cap. It must hold 18-25 °C, 85-90 % RH and CO2 below 1000 ppm, run offline on backup power, and report to the farmer over Wi-Fi.

Two ESP32 boards only: a sensor board (NodeMCU-32S) that runs sensors, relays and Wi-Fi, and a camera board (NodeMCU-32S with two ESP32-CAM and a DS3231). No Arduino Mega.

Tested and working: all sensors, the relay board, the pump, and the cooler's two thermoelectric (TEC) halves in short runs. Not yet done: fuses, fans and humidifier steps, cooler in automatic mode, automatic mode for the whole box, Wi-Fi reporting, and the full pull-down test.

## Done and tested

| Part | State | Evidence |
|---|---|---|
| DS18B20 x2 (GPIO33, shared bus, averaged) | Passed | all_sensors_code. One loose-wire ERR reading on 16 Dec. |
| DHT22 air temperature and RH (GPIO27) | Passed | sensorcode\docs, DHT22 notes |
| Soil moisture x2 (AO on GPIO34 and GPIO35, VCC pulsed on GPIO26) | Passed | Wet 1331 / 1734, dry 4095 |
| MH-Z14A CO2 (UART GPIO16/17, ABC off) | Passed | About 660 ppm indoors on 16 Dec. Zero-calibrate outdoors before install. |
| Relay board, 4 of 8 channels used | Step 1 passed, 11 Dec | Four relays clicked. Board left in manual mode, all off. |
| Pump, relay CH3 (GPIO23) | Step 4 passed, 15 Dec | Water flowed on a 5 s pulse. "pump report" in sensorcode\docs. |
| Cooler TEC half 1 (CH5, GPIO13) | Short runs passed, 16 Dec | About 3 s, 10 s, 30 s, then about 2 min on the 12 V supply. Plate clearly cold, no smell. |
| Cooler TEC half 2 (CH6, GPIO14) | Short runs passed, 16 Dec | About 3 s, 30 s, then about 1.5 min on the 12 V supply. |
| Thermal study | Done, 10 Dec | "cooling system thermal study report" |
| Camera ESP32 and two ESP32-CAM (earlier build) | Photos into RAM, DS3231 advancing | Earlier two-board tests. Not yet tied to the sensor board. 17 Dec: layout changed to two cameras on opposite end walls; controller v2 and mushroom_status.py written, not yet tested. |

## Cooler incident (16 Dec): read before any cooler test

- 18:59: during a TEC test, the common negative wire from the 12 V supply (a thin 0.4 mm jumper) burned. The ESP32 USB dropped. All relays went off after reboot.
- About 19:20: a 10 s test with a thinner, jointed return wire smoked again. The supply was switched off at once. No module or relay was found damaged, and the TEC modules still worked afterwards.
- Cause: judged to be the supply-side return wiring (thin wire, joints, plug-in connectors). Not proven. A short or a damaged module is not ruled out.
- Rule for the final build: each TEC half's return path must be short, 2.5 mm² (or thick battery cable), on screw terminals, with no breadboard, dupont or twisted joints. Check with a meter that the voltage drop from the battery - terminal to the TEC negative is under 0.1 V while running. Above 0.3 V means a bad joint.
- Fuses are NOT fitted yet. No unattended cooler run until they are (see plan.md).
- Do not run TEC tests while someone is using the PC. Serial commands get blocked, and a TEC can stay on longer than planned. One run on 16 Dec ran about 25 s longer than planned for this reason.

## Power (current design)

- Main: 12 V, 20 A mains supply. Set to about 13.5-13.8 V so it takes the load before the batteries.
- Backup: two 12 V, 20 Ah batteries, each through a 30 A Schottky diode (for example MBR3045, or two MBR2045CT in parallel, with heatsink). Their cathodes join the 12 V bus.
- Low-voltage cut-off module, 12 V, cuts near 11.5 V, rated 30 A.
- Charger: PWM charger from mains. The existing SUN CHONGLIC FON-1205B is only 5 A for 12 V batteries, so batteries alone cannot carry the cooler long. Batteries are backup only.
- 5 V: buck converter 12 V to 5 V, set to 5.00 V with no load. The first buck board was faulty and has been replaced. Its left pot is V-ADJ, right pot is I-ADJ (leave fully clockwise).
- The sensor ESP32 is powered by USB during testing. Never connect USB and VIN at the same time.

## In progress and next

1. Buy and fit the fuses and capacitors listed in hardware.md (12 fuses in total, including 30 A battery fuses and 10 A per TEC half).
2. Photo of the 12 V supply label (its rating sets the final fuse and wire sizes).
3. Cooler automatic-mode test (fans first, then TEC half 1, then TEC half 2), with current and voltage-drop checks.
4. Fans (CH2, chamber intake and exhaust): step 2.
5. Humidifier (CH1): step 3.
6. All actuators in automatic mode for a full run.
7. Wi-Fi IoT reporting from the sensor board.
8. Full pull-down test: confirm the cooler holds 18-25 °C in the box.

## Settled decisions (17 Dec)

- **Pump flyback diode: 1N4007**, stripe on the + side. The 1N5819 in the old plan is dropped.
- **Camera command protocol: CAPTURE** (`CAPTURE` / `CAPTURE_OK,<bytes>`), the pair from the 4 Dec export. The PING/PONG sketches in Claude_Wiring_Test are not the protocol to keep.

## Open issues and conflicts

1. **Air sensor.** The 4 Dec pin record lists two DHT11s. The tested build uses one DHT22 on GPIO27. The DHT11 is capped at 80 % RH, so keep the DHT22.
4. **Relay assignments changed.** The 4 Dec record had none. The current assignment is in hardware.md. Older notes that put the cooler on CH4 behind a 30 A relay are superseded.
5. **Camera housings and walls.** Two cameras on opposite end walls (17 Dec). Lens holes in the XPS, the side-wall fogging test, the housings and the photo lighting are not done. The camera board is off in the current build.
6. **Battery runtime** is not measured yet, and the charger-to-supply path has not been checked with meters.

Related: plan.md (remaining steps), hardware.md (pins, relays, fuses, power), software.md (commands and thresholds), handoff.md (how to continue).
