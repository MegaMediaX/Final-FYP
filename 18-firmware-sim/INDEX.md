# 18-firmware-sim: compile + simulation of every board's firmware

Start with `REPORT.md`, which gives the verdict per board, the ranked bugs, the cross-check with 08/09 and the commands.

| Path | What |
|---|---|
| `REPORT.md` | Full report |
| `src/` | Read-only copies of all 18 received sketches (originals in 00-inbox-raw untouched) |
| `compile_all.sh`, `env.sh`, `env2017.sh` | Compile every sketch with arduino-cli inside `tools/` (core 4.0.0 / 2.0.17) |
| `logs/compile-core-2.0.17/`, `logs/compile-core-4.0.0/`, `logs/compile-patched-2.0.17/` | Per-sketch compiler output, `summary.psv` (result, warnings, flash, RAM), `versions.txt` |
| `sim/mock/` | Host mock of the Arduino-ESP32 API (virtual clock, coroutines per board, byte-timed UARTs, pins, DHT/DS18B20/camera mocks) |
| `sim/sensor_board_sim.cpp` | Sensor board: 13 scenarios + safety checks. Output `logs/sim-<scenario>-{checks.txt,pins.csv,serial.log}` |
| `sim/camera_link_sim.cpp` | Controller + 2 ESP32-CAM link simulation. Output `logs/link-<scenario>.log` |
| `qemu_boot.sh`, `logs/qemu/` | Boot of compiled images in Espressif QEMU (UART0 logs) |
| `diffs/` | Minimal fixes (01 unknown command, 02 camera config). Applied only to `patched/` copies |
| `patched/` | Patched copies: fix-unknown-cmd, fix-camera-config, proposals-all (09 all-fixes.diff) |
| `logs/p09/`, `logs/fix1/` | Simulation runs of the patched copies |
| `tools/` (13 GB, git-ignored), `build/` (1.2 GB, git-ignored) | arduino-cli 1.3.1, esp32 cores, libraries, QEMU; build outputs. Safe to delete; re-create with the commands in REPORT.md section 7 |
