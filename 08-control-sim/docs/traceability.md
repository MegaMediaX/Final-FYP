# Traceability: model rule to .ino line

Status of every row: written by the model author. Independent second read of the .ino is DONE (Opus, 2026-12-17): see `opus-fidelity-check.md`. It found no logic mismatch and corrected the R4 timing to about 2 s of millis(). Still a read of the source text, not hardware.

| Rule | .ino lines | Model | Test |
|------|-----------|-------|------|
| Relay pins 18/19/23/25, HIGH = ON | 333-338, 368-370 | `firmware.RELAY_*`, `_relay_write` | all pin tests |
| Boot: relays OFF, 500 ms delay, sensor begin | 372-377, 478-490 | `Firmware._ctrl_begin`, `_setup` | `test_cooler_starts_about_one_to_two_seconds_after_boot` |
| Fan/humidifier min switch 30 s pre-aged | 380 | `_ctrl_begin` | threshold tests |
| Cooler min OFF pre-aged (wrapped) | 381-382 | `_ctrl_begin` | `test_pre_aged_timer_is_a_wrapped_uint32` |
| Fan rule, hysteresis, both-lost force | 415-421 | `ctrl_update` | `test_fan_*`, `test_both_fan_inputs_lost...` |
| Humidifier rule | 424-426 | `ctrl_update` | `test_humidifier_hysteresis` |
| Cooler rule, DHT then DS fallback, force | 429-432 | `ctrl_update` | `test_cooler_thresholds`, S5 |
| Cooler min ON / OFF | 394-398 | `set_cool` | `test_cooler_waits_min_on_time_before_stopping` |
| Pump trigger, lockout, ever-run flag | 366, 400-404, 435-437 | `start_pump`, `ctrl_update` | R2 tests |
| Pump end timed in MANUAL | 409 | `ctrl_update` | `test_manual_mode_still_times_the_pump_pulse` |
| MANUAL skips control | 410 | `ctrl_update` | R1 tests |
| Control tick 1 s | 355, 411-412 | `ctrl_update` | boot timing tests |
| Parser buffer 7 chars, toupper, CR/LF | 442-447 | `serial_commands` | `test_overlong_*` |
| `A` returns to AUTO | 449 | `_dispatch` | `test_lowercase_a_and_crlf_return_to_auto` |
| Any other line sets MANUAL | 450 | `_dispatch` | R1 tests |
| F/H/C/P/P0/P<n> commands | 451-461 | `_dispatch` | `test_manual_commands.py` |
| Unknown command message, no MODE line | 462 | `_dispatch` | `test_stray_x_line_...` |
| DS18B20 cadence, validity, rescan | 47-121 | `sensors.Ds18b20` | `test_sensor_modules.py` |
| DHT22 cadence, 3-fail ERR, range | 123-170 | `sensors.Dht22` | `test_dht_*` |
| Soil cadence, first read, fault, mapping | 172-247 | `sensors.Soil` | `test_soil_*` |
| CO2 cadence, warm-up, 3-fail ERR | 249-329 | `sensors.Co2` | `test_co2_*` |
| ALL / CTRL summary every 5 s | 471, 474-520 | `Firmware._summary` | `test_summary_*` |
