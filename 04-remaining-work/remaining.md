# Remaining work (from plan.md, plus issues the helpers found)
Plan steps: 2 fans (next) -> 3 humidifier -> 5 cooler -> 6 all actuators auto -> 7 Wi-Fi reporting -> 8 full pull-down test. Then: 12 V supply label photo, camera link, laptop mold detection, power path + battery runtime, fail-safes, lid fog/lens-hole test, final report data.
## Conflicts to resolve (found by helpers)
1. Design: 4 Dec brief vs 10-16 Dec files (no record of the decision).
2. Camera protocol: camera firmware answers CAPTURE and PING; wiring-test camera sketch is PING-only, controller is CAPTURE-only. Wiring-test sensor sketches still use stale DHT11/GPIO36 pins.
3. Soil probe: resistive+LM393 (reports) vs capacitive (hardware.md).
4. Pump diode 1N4007 vs 1N5819; pump pulse 2 s (schematic) vs 5 s; buck 5.1 V (schematic) vs 5.00 V (status).
## Code risks to raise with Ameer (do not fix without his OK)
- Pump fires after any reset; add dry-run / water-level guard.
- Mistyped serial command silently goes to manual mode and freezes fans/cooler/pump.
- Single-sensor ERR does not switch outputs off.
## Missing evidence
No tests/reports for fans, humidifier, cooler, auto mode, or the 16 Dec rerun.
