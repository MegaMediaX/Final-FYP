# Plan: next steps in order (updated 19 Dec 2026, evening)

> **Update, 19 Dec night:** the sketches now use the new CH2/CH3 pins (pump GPIO19, fans GPIO23), with safety, soil-probe, temperature-probe and camera fixes. Everything compiles; **nothing has been uploaded or tested on hardware**. Older notes below about the old map in the code no longer apply to the source. Boards still run the old firmware. `automatic_control_code` is now blocked from compiling; manual mode is unchanged and still skips the safety cut-offs.

## Step 0 (added 19 Dec evening): safety first, before any step below
1. **Do not upload** `heat_cool_control_code`, `fan_control_code`, the Blynk sketches or `20-iot` code: they still use the old CH2/CH3 map and would run the pump as the fans.
2. **Fit fuses** (list in `01-project-overview/hardware.md`), and decide on a thermal cut-out for the heater (TS1 or similar). None is fitted.
3. **Confirm the pump supply** (5 V on the new map vs 12 V in the 18 Dec decision) and that IN2/IN3 are still on GPIO19/23, with a meter, power off.
4. **Run `relay_sequence_test`** (new map; compiles, never run) attended, 12 V loads checked one by one.
5. **Fix the main code:** new relay map; keep the heater limit, over-temperature and sensor-failure cut-offs active in manual mode; ignore unknown commands without leaving auto; water-low interlock and a daily cap for the pump; add a watchdog. Fix the Blynk sketch so cooling never switches the heating relay. Details: `01-project-overview/software.md`, known gaps 4-10.
6. **Reports** (`06-deliverables/hardware-reports/`): remove claims that fuses are fitted, add the ESP32 GND looping fix to the relay report, remove the cold-side fan mention from the thermal study, use the new channel map.

The numbered steps below are the 16:15 plan. Channel names in them follow the new map (CH7 cools, CH6 heats).

1. **Float switch in the box:** lift it 5 s and watch the Serial Monitor. Confirm it's flipped to NO, so that closed = water OK (4095) and open = water LOW (0). Check its two wires go straight to 3V3 and SVP, with 560 Ω from SVP to GND. Mount it about 3 mm above its bottom stop (the dead zone).
2. **Fuses and capacitors**, fitted with the power off (list in `hardware.md`). Check each one with a meter.
3. **Relay power-up blip:** fix it with the same 5 V for the relay board and the ESP32, or a 10 kΩ pull-down per IN, before the TECs are connected.
4. **CH6 polarity swap** for heating, then connect the TEC halves with short, thick returns. A separate thick 12 V feed for CH6/CH7 is better than the daisy chain.
5. **Main sensor-board code:** start from `heat_cool_control_code` (the newest). Then:
   - add the water-low interlock (pump and humidifier OFF when water is LOW)
   - add the fan CO2 bursts from `fan_control_code`
   - add the humidifier max-on / rest / fault logic from `humidifier_control_code`
   - add the float module from the Blynk sketch

   It now compiles (core 2.0.17) but has never run on hardware. Update the relay map first (step 0). Then upload with the 12 V OFF.
6. **Tests with the Serial Monitor visible:**
   - pump at 12 V
   - `C1`/`C0` cooling and `HT1`/`HT0` heating, measuring the current (estimated 14-16 A) and checking the TEC return drop is under 0.1 V
   - humidifier closed-box RH rise
7. **Battery backup wiring** (`hardware.md`), then measure the runtime.
8. **Cameras:**
   - mount both, and plug the 2nd LED strip back in toward Camera 2
   - put a white card in each view and recalibrate both in place
   - set the Camera 2 rotation (probably 0)
   - run the schedule test: `INT 2`, 3 rounds
9. **Full closed-box automatic run,** then the pull-down / hold test (18-25 °C). Put the graphs in the reports.
10. **Blynk:**
    - **User:** make a new blynk.cloud account and the two templates (`claude_output/iot/README.md` sections 2-3). Say which Wi-Fi the box will use (a 2.4 GHz network with no login page) and the phone type.
    - **Claude:** update the Blynk sensor sketch from step 5, fill `secrets.h` on the PC, upload, test each alert and switch, then write the IoT report.
11. **Photos still needed for the reports:**
    - humidifier on CH1 and misting in the closed box
    - float wiring, and the float mounted
    - pump with the sprinkler tube
    - cooler power wiring and the roof with 4 fans
    - cameras mounted
    - underside of the base (double-H) and the open electric box
    - the two DS18B20 probes
12. **Later:**
    - on-camera colour check (OK/WARN/ALERT to the board, no laptop)
    - TinyML (Edge Impulse) trained on photos from real growing
    - the whole-project report (the user gives the purpose and design text)

## Before any unattended run
All fuses fitted. TEC returns thick and short. CH6/CH7 interlock tested. The heater never runs unattended while TS1 is not fitted.
