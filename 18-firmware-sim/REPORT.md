# 18-firmware-sim: compile and simulation report

Date: 19 Dec 2026. Scope: every `.ino` in the received `Fyp-balamand` package (18 sketches for 4 board roles). The originals were never edited. All work was done on read-only copies in `src/`.
Nothing was uploaded or flashed. No serial or USB port was opened, no hardware was touched, sudo was not used and nothing was committed.

Labels used: **compiled**, **host-simulated** (real sketch C++ run on the PC against a mock ESP32 API), **emulated** (compiled image booted in Espressif QEMU), **not verified**.

## 1. Verdict per board

| Board (role) | Current sketch | Compiled 2.0.17 / 4.0.0 | Host-simulated | Emulated (QEMU) | Verdict |
|---|---|---|---|---|---|
| Sensor ESP32, NodeMCU-32S (sensing + relays) | `sensorcode/automatic_control_code` | OK / OK, 0 sketch warnings | 13 scenarios, 99 checks: 94 pass, 5 fail (4 bugs below) | Boots, prints banner, `DS18B20 probes found: 0`, then QEMU stops in `analogRead` because QEMU has no ADC model (section 5) | **Builds. Normal automatic control works in simulation. 3 safety bugs to fix before running unattended (B1-B3).** |
| Camera ESP32, NodeMCU-32S (controller) | `camerascode/camerascode_controller` | OK / OK, 0 warnings | 5 link scenarios with 2 cameras | Boots to `FYP CAPTURE CONTROLLER READY...` | **Builds. Protocol works in simulation (JPEGs arrive intact, missing camera times out cleanly).** |
| ESP32-CAM x2 (AI-Thinker) | `camerascode/camerascode_camera` | OK / OK, 0 warnings | Same 5 link scenarios | Boots. No camera in QEMU, so it prints `READY CAM1 CAMERA_FAIL` after 2 `E (...) camera:` lines | **Builds. Fix B4 (struct not initialised). Note B5 (IDF log lines share the link).** |
| Bench / wiring-test sketches (12 files) | `sensorcode/*_code`, `sensor_test_*`, `Claude_Wiring_Test/*`, `archive_superseded/*` | All OK / OK | Not simulated (one-sensor bench sketches) | Not run | **Compiled only.** `archive_superseded` is old: do not use it. |

All 18 sketches compile on **esp32 core 2.0.17** (the core the project names) and on **4.0.0** (latest). Flash use is 20-24 % on the NodeMCU-32S and 11-12 % on the ESP32-CAM. RAM use is 6-10 %. Every warning comes from the core or a library (OneWire `#undef` tokens, IDF `gpio_types.h`). None comes from the project's code. Full tables: `logs/compile-core-2.0.17/summary.psv` and `logs/compile-core-4.0.0/summary.psv`. Per-sketch logs are in the same folders.

Board choice: the FQBN was picked by `#include "esp_camera.h"` (→ `esp32:esp32:esp32cam`, else `esp32:esp32:nodemcu-32s`). This matches the comment in every sketch. Two headers say "NodeMCU-32S or ESP32 Dev Module". Those two compile for `nodemcu-32s` and nothing in them depends on the board variant, so I did not build them twice.

## 2. Bugs found, ranked (original code, host-simulated unless stated)

| # | Severity | Where | What happens | Repro |
|---|---|---|---|---|
| B1 | HIGH | `automatic_control_code.ino:449-462` | Any line that is not `A` sets `manualMode = true` **before** the command is checked. A typo, noise, or out-of-range `P99` therefore stops all automatic control. The board prints `CMD,unknown=XYZ` and then reports `mode=MANUAL`. Simulated: a typo at 5 min, then 2 h in a 32 °C room. The cooler never runs again. | `build/sensor_sim unknown_cmd` → `logs/sim-unknown_cmd-checks.txt` |
| B2 | HIGH | `:410` (`if (manualMode) return;`) | MANUAL mode skips every fail-safe and has no time-out. After `C1` with both DHT22 and DS18B20 lost, the cooler stays ON for the whole hour simulated (3600 s). The same applies to fans and the humidifier. Only the pump is still timed. | `build/sensor_sim manual` |
| B3 | HIGH (water) | `:233-240`, `:435-437` | A soil probe pulled out of the casing reads raw 4095. That passes the fault check (`>= 50`) and maps to 0 %, so the pump pulses every 10 min for ever: **36 pulses (180 s of pumping) in 6 h**. A broken AO wire (raw ~0) is handled correctly (ERR, pump off). | `build/sensor_sim soil_dry_probe` |
| B4 | MEDIUM | `camerascode_camera.ino:37` | `camera_config_t config;` is not zero-initialised. Fields the sketch never sets (`grab_mode`, `sccb_i2c_port`, and on the newer core more) hold stack garbage. The host run showed random `grab_mode` values (for example 915048011). Effect on the real driver: **not verified**. It can cause an intermittent init failure or the wrong grab mode. Fix: `diffs/02-camera-config-zero-init.diff`. | `build/link_sim normal` → `logs/link-normal.log` line 3 |
| B5 | LOW-MED | camera link | The ESP32-CAM's UART0 is both the controller link and the IDF log output. In QEMU the camera printed `E (1380) camera: Detected camera not supported.` on that line. The sketch comment says "keep this sketch free of other Serial prints", but driver error logs still go there. The controller tolerates text lines between frames (it prints them as `CAM1 says:`), but a log line during a JPEG stream would corrupt that image. **Emulated.** Mitigation: `esp_log_level_set("*", ESP_LOG_NONE)` at the top of `setup()` in the camera sketch. | `logs/qemu/cam-4.0.0.uart0.log` |
| B6 | MEDIUM (known) | `:84`, `:372-381`, `:435` | After every reset the pump pulses at the first soil read (1.0 s of millis), and the cooler may switch ON 2.0 s after boot, skipping its 3 min OFF time. A reset loop would therefore cycle the pump and the Peltier relay. | `build/sensor_sim pump_reset`; `logs/sim-hot-pins.csv` first line `2.00006,25,-1,1` |

What passed (original code, host-simulated, ambient 27 °C, 6 h closed loop with a toy plant):
- At boot all 4 relay GPIOs are written LOW before `pinMode(OUTPUT)`.
- The pump never runs longer than 30 s. Auto pulses are 5 s.
- Cooler minimum ON and OFF of 180 s holds in AUTO. Fans and humidifier keep at least 30 s between switches.
- Temperature is held at or below 25 °C (hot room 34 °C) and the cooler never runs in a cold room.
- At RH 70 % the humidifier is ON. At RH 97 % the humidifier is OFF and the fans are ON.
- DHT22 lost: humidifier OFF within 20 s and the cooler moves to the DS18B20 backup. DHT22 and DS18B20 both lost: cooler forced OFF within 2 s.
- CO2 faults (no reply, bad checksum, noise bytes) give `co2=ERR` and no crash. The MH-Z14A was simulated byte by byte at 9600 baud, so the real checksum and parser ran.
- The fans ignore CO2 for exactly the 3-min warm-up (first fan ON at 180 s).
- A `millis()` wrap 10 min after boot: pump lockout and cooler timers still hold.
- Commands `P0`, `P30`, lower-case `a` and over-long input behave as documented.
- An ASan/UBSan build of the simulation found no memory or undefined-behaviour errors in the sketch. It reported only leaks in my own test harness.

Camera link (3 boards, real code, 115200-baud byte-timed wires, controller RX buffer 256 + 128 FIFO):
- 20 KB and 60 KB JPEGs arrive at the laptop intact (checked byte by byte against the test pattern), with 0 bytes dropped.
- If CAM2 is missing: `ERROR CAM2 no reply to CAPTURE` after 5 s, and CAM1 still works.
- If a frame grab fails: `ERROR CAMn camera capture failed`.
- If `c` is sent before a camera is ready, the controller prints its `READY` line as `CAM1 says:` and the capture still works.
- Caveat: the link only has no margin to lose because the USB side and the camera side both run at 115200. Any slower laptop read is **not verified**.

## 3. Minimal fixes (applied to COPIES only)

| Diff | Copy | Compiled (2.0.17) | Host-simulated |
|---|---|---|---|
| `diffs/01-unknown-command-keeps-mode.diff` (B1) | `patched/fix-unknown-cmd/` | OK, 280341 B flash (21 %), no sketch warnings | `unknown_cmd` now passes; `normal` passes; `manual` still fails B2 (design issue, see 09 proposal 01) |
| `diffs/02-camera-config-zero-init.diff` (B4) | `patched/fix-camera-config/` | OK, 349261 B (11 %) | not simulated separately (the mock driver ignores the extra fields) |
| 09-firmware-review `all-fixes.diff` | `patched/proposals-all/` | OK, 281105 B (21 %), 0 warnings | All 13 scenarios run (`logs/p09/`). B1 is fixed: unknown lines are ignored and `M` is needed first. B2 is fixed: MANUAL times out (back to AUTO after about 30 min in the run). B3 is fixed: 0 failures in `soil_dry_probe`. B6 is changed as proposed: no pump pulse at boot, and `C1` is refused during the min-OFF time. My checks marked these intended changes as "fail" (they expect the old behaviour): `warmup` (proposal lets a preheat CO2 reading start the fans at 2 s), `pump_reset`, and some `manual`/`unknown_cmd` text checks. These are not regressions. |

## 4. Cross-check with 08-control-sim and 09-firmware-review

| Claim (08 findings / 09 README) | This run | Agree? |
|---|---|---|
| R1: any non-`A` line enters MANUAL | Reproduced on the real C++ (B1) | Yes |
| R2: pump pulses at first soil read after reset | Pulse at 1.0 s of millis | Yes |
| R3: ERR cutoff only when both redundant sensors fail | DHT lost → cooler on DS backup; both lost → OFF in < 2 s | Yes |
| R4: cooler starts about 2.0 s (millis) after boot | First cooler HIGH at 2.00006 s | Yes, exactly |
| 09 #3: probe out of soil makes the pump water every 10 min | 36 pulses / 6 h | Yes |
| 09: "diffs are UNCOMPILED" | They now compile on 2.0.17 (see summary) and run in the host simulation | Now verified (compiled + host-simulated) |
| software.md: "DallasTemperature 4.0.6" | Library Manager installed 4.1.0. Compiles fine. Version difference only | Minor |
| software.md: controller "reads DS3231" / RTClib needed | The current controller sketch does not use the RTC or RTClib (only the wiring test talks to 0x68 over raw Wire) | **Disagree**: the docs overstate this |
| Not in 08/09 | B4 (uninitialised camera config) and B5 (IDF logs on the camera link) | New |

## 5. What the simulations do NOT show (be honest)

- **Plant model is a toy.** The time constants for temperature, RH, CO2 and soil are invented, only to close the loop. Duty cycles and end values are not predictions for the real 80 L chamber. The 08 thermal study is the reference for sizing.
- **QEMU** (Espressif `esp-develop-9.2.2-20261109`, official GitHub release) runs the real binary: bootloader, IDF, FreeRTOS and the Arduino `setup()`. It does not model:
  - the ADC: the sensor sketch hangs in `adc_oneshot_read` and the interrupt WDT resets it. This is a QEMU limit, not a firmware bug.
  - 1-Wire (0 probes found), the DHT timing, the camera sensor (`CAMERA_FAIL`), relays and loads, the UART peer devices, brown-outs, and the Wi-Fi radio (`-nic none`).
- **Host mock limits:** ESP32 UART behaviour is approximated (RX ring 256 + 128 FIFO, blocking TX at 128 bytes). The DHT and DallasTemperature libraries are replaced by value mocks, so bit-level timing is not tested. Interrupts and dual-core effects are not modelled.
- **Hardware questions stay not verified:** relay board state during reset and boot (GPIO high-Z and the opto input), Peltier inrush, pump head, the real JPEG sizes, and any CH340 or laptop throughput limits.

## 6. Feasibility of the firmware side

- **Fits easily.** Both boards use less than a quarter of flash and less than 10 % of RAM, so there is room for Wi-Fi reporting (WP Wi-Fi design).
- **Control logic is sound in AUTO.** Hysteresis, minimum times, sensor fallback and the CO2 warm-up all behave as documented.
- **Before unattended running**, fix B1, B2 and B3. The 09 `all-fixes.diff` already does this and now compiles and simulates. Also fix B4 and B5 on the camera.
- **Camera path works as a protocol.** Throughput at 115200 baud is about 11 kB/s, so one 60 KB VGA frame takes about 5-6 s per camera. That is acceptable for periodic mold photos.

## 7. Exact commands

```bash
cd /home/marven/Documents/Final-FYP/18-firmware-sim
# toolchain (all inside tools/, nothing global): env.sh = core 4.0.0, env2017.sh = core 2.0.17
. ./env.sh       # sets ARDUINO_DIRECTORIES_{DATA,DOWNLOADS,USER} to tools/...
arduino-cli core update-index && arduino-cli core install esp32:esp32            # 4.0.0
(. ./env2017.sh; arduino-cli core install esp32:esp32@2.0.17)
arduino-cli lib install "DHT sensor library" OneWire DallasTemperature "Adafruit Unified Sensor"
# compile every sketch (per-sketch logs + summary.psv)
./compile_all.sh env2017.sh core-2.0.17 src
./compile_all.sh env.sh core-4.0.0 src
./compile_all.sh env2017.sh patched-2.0.17 patched
# host simulation (real sketch #included unmodified)
g++ -std=gnu++17 -O2 -w -Isim/mock -DSKETCH='"'$PWD/src/sensorcode/automatic_control_code/automatic_control_code.ino'"' \
    sim/sensor_board_sim.cpp sim/mock/sim_core.cpp -o build/sensor_sim
for s in normal hot cold dry_humid dht_fail co2_fail warmup manual unknown_cmd rollover soil_dry_probe soil_disconnected pump_reset; do build/sensor_sim $s; done
S=$PWD/src/camerascode
g++ -std=gnu++17 -O2 -w -Isim/mock -DCAM_SKETCH='"'$S/camerascode_camera/camerascode_camera.ino'"' \
    -DCTRL_SKETCH='"'$S/camerascode_controller/camerascode_controller.ino'"' sim/camera_link_sim.cpp sim/mock/sim_core.cpp -o build/link_sim
for s in normal large cam2_absent fb_fail early_c; do build/link_sim $s; done
# QEMU boot of compiled images (copy padded to 4 MB, UART0 -> logs/qemu/)
./qemu_boot.sh build/core-4.0.0/automatic_control_code/automatic_control_code.ino.merged.bin auto-4.0.0 25
./qemu_boot.sh build/core-4.0.0/camerascode_controller/camerascode_controller.ino.merged.bin ctrl-4.0.0 20
./qemu_boot.sh build/core-4.0.0/camerascode_camera/camerascode_camera.ino.merged.bin cam-4.0.0 25
```

Versions: arduino-cli 1.3.1 (08ff7e2b); esp32 core 2.0.17 and 4.0.0 (Espressif index); DHT sensor library 1.4.7; OneWire 2.3.8; DallasTemperature 4.1.0; Adafruit Unified Sensor 1.2.0; QEMU esp_develop_9.2.2_20261109; host g++ (system).
