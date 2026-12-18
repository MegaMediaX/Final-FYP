# WP1 findings: review risks reproduced in the behaviour model

Source read (text only, never built or run): `00-inbox-raw/extracted/Fyp-balamand/sensorcode/automatic_control_code/automatic_control_code.ino` (520 lines).
Model: `src/control_sim/`. Tests: `tests/`. All results below come from the model, not from a board. They show what the code text says should happen. Hardware effects (relay inrush, GPIO float during reset, jitter) are out of scope.

Verdict table

| # | Risk | Result | Named tests |
|---|------|--------|-------------|
| R1 | Any line that is not exactly `A` enters MANUAL (incl. `H0`, noise) | CONFIRMED | `tests/test_risk_manual_mode.py` |
| R2 | Pump pulses at the first soil read after every reset | CONFIRMED | `tests/test_risk_pump_reset.py` |
| R3 | ERR cutoff only when both redundant sensors fail | CONFIRMED (header claim on line 30 is too broad) | `tests/test_risk_err_cutoff.py` |
| R4 | Cooler starts about 2 s after boot (millis()) | CONFIRMED. The model gives 2.0 s of millis() (not "after power-on": boot/bootloader time is not counted), 1.5 s after `setup()` finishes its `delay(500)`; the min-OFF timer is skipped either way. The original headline "about 1 s" was wrong (see opus-fidelity-check.md, R4) | `tests/test_risk_cooler_boot.py` |

Not confirmed: none of the four. One nuance in R4 (exact time, see below).

## R1. Any non-"A" line silently enters MANUAL

Evidence
- Line 449: only the exact string `A` leaves MANUAL. Line 450: `manualMode = true;` runs for every other non-empty line, before the command is even looked up.
- Line 462: for an unknown line the code prints `CMD,unknown=...` and does `continue`. `manualMode` is already true. The `MODE,MANUAL` message (line 463) is never printed, so the operator is not told the mode changed.
- Line 410: `if (manualMode) return;` skips fans, humidifier, cooler and pump rules, including the ERR cutoffs on lines 421, 424, 430 and the min-time logic. Only the pump pulse end (line 409) still runs.
- Lines 442 and 445: the buffer is `char buf[8]`. Characters beyond 7 are dropped silently. A line is terminated by `\n` or `\r` only. Noise without a line end stays in the buffer and is glued in front of the next command, so a following `A` becomes e.g. `\x01\x02A` and is rejected.
- Tests: `test_h0_humidifier_off_enters_manual_mode_and_freezes_the_cooler`, `test_same_sensor_loss_in_auto_switches_the_cooler_off`, `test_stray_x_line_enters_manual_but_reports_only_unknown_command`, `test_line_noise_enters_manual_mode`, `test_noise_without_line_end_corrupts_the_next_a_command`, `test_only_exact_a_returns_to_auto`, `test_overlong_line_is_truncated_to_seven_characters`, `test_nul_byte_truncates_the_command_so_a_followed_by_junk_is_auto`, `test_manual_mode_freezes_humidifier_rule_while_humidity_is_low`.
- Extra detail found while modelling: `H0` means "humidifier off", but the code also freezes everything else. A NUL byte inside a line ends the C string, so `A\0junk` counts as `A`. An 8-character line such as `P0000100` is cut to `P000010` and is accepted as a 10 s pump pulse instead of being rejected.

Plain-language impact
- One stray character on the serial line (a bumped cable, a terminal that sends a prompt, a typo) puts the whole chamber into manual mode. Fans, humidifier, cooler and pump stay exactly as they were and stop reacting to the sensors. Nothing on the line says so except the `CTRL,mode=MANUAL` line every 5 s.
- Worst case shown in S1: the cooler is on, the operator types `H0` to switch the humidifier off, then both temperature sensors fail. In AUTO the cooler would be cut off within about 20 s. In MANUAL it keeps running for as long as the board is up (5 min simulated, no change). Fans and cooler left on in MANUAL can over-dry or over-cool the substrate, and a closed fan/cooler state can let CO2 or heat build up.
- The only way back is a clean `A` line. There is no timeout.

## R2. Pump pulses at the first soil read after every reset

Evidence
- Line 366: `pumpEverRun` is a plain RAM variable, `false` after every reset. Lines 435-437: the 10 min lockout is only checked when `pumpEverRun` is true. Line 402 sets it only when a pulse starts.
- Line 196 and 216: `soilFirstRead` is true after boot, so the first soil reading comes about 0.15 s after sensors start (no 60 s wait). The first control tick after that starts the pump (model: first pulse at 1.0 s after power-on with dry soil).
- Lockout without reset is correct (`test_without_reset_lockout_gives_one_pulse_every_ten_minutes`: 3 pulses in 25 min).
- With resets 30 s apart: 4 pulses in about 100 s (`test_pump_pulses_again_after_every_reset_ignoring_the_lockout`).
- Counter-checks: wet soil gives no pulse after reset, soil exactly 60 % gives no pulse.
- Tests: `test_pump_pulses_at_first_soil_read_after_boot`, `test_pump_pulse_lasts_five_seconds`, `test_pump_pulses_again_after_every_reset_ignoring_the_lockout`, `test_reset_while_pump_is_on_cuts_the_pulse_and_restarts_it`.

Plain-language impact
- Each power cycle, brown-out or watchdog reset gives the casing one extra 5 s of water whenever the soil reads below 60 %. The soil read is a one-time reading right after boot, before water from the last pulse has soaked in. A board that resets repeatedly (loose supply, relay noise on the 5 V rail) waters every time, with no 10 min spacing. There is no float switch or other limit, so this can over-water the casing.

## R3. ERR cutoff only when both redundant sensors fail

Evidence
- Header line 30: "A device whose sensor has no valid reading is switched OFF (fail-safe)".
- Fans, line 421: forced OFF only when `!co2Valid && !rhValid`. With one input lost the fan follows the other input and also respects the 30 s min-switch time.
- Cooler, line 429-430: DHT22 first, DS18B20 average as backup. Forced OFF only when both are lost (NaN). The force bypasses the 3 min min-ON.
- Humidifier, line 424 and pump, line 435 depend on a single sensor each and do cut off on loss (humidifier forced OFF; pump simply never starts).
- Also: `co2Valid` includes `!co2WarmingUp` (line 415), so during the first 3 minutes after every boot the fans ignore CO2 by design.
- Tests: `test_co2_err_alone_fans_keep_following_rh` (S4), `test_dht_err_alone_cooler_runs_on_ds18b20` (S5), `test_both_fan_inputs_lost_forces_fans_off_before_the_30s_min_time`, `test_both_temperature_sources_lost_forces_cooler_off_despite_min_on_time`, `test_co2_lost_while_co2_high_fans_stop_with_co2_still_high`, `test_humidifier_cuts_off_when_its_only_sensor_fails`, `test_one_ds_probe_lost_average_uses_the_other`.

Plain-language impact
- The cooler and fans do not switch off on a single sensor loss. For the cooler this is a good design (backup sensor), but the header comment and any report text that says "ERR switches the device off" overstate it.
- The part to watch: if only the CO2 sensor fails while CO2 is high, the fans run on humidity alone and stop as soon as the humidity is normal. The CO2 can stay high and nobody sees an alarm except `co2=ERR` in the summary line. The same silent fallback applies when the DHT22 drives both humidity and the primary temperature.
- In MANUAL none of these cutoffs apply (R1).

## R4. Cooler starts about 2 s (of millis()) after boot

Evidence
- Line 382: `coolChanged = now - COOLER_MIN_OFF_MS` makes the 3 min "off for at least" timer look expired at boot (uint32 wrap-around, `test_pre_aged_timer_is_a_wrapped_uint32`). Header line 28 promises min 3 min OFF.
- Line 84: the first DS18B20 reading starts at once and completes 800 ms later. The DHT22 first read comes 2 s after `dhtBegin` (line 143, 149). Until then line 429 uses the DS18B20 average.
- Model timing: `setup()` has `delay(500)` (line 481), the first control tick is at 1.0 s, the first valid temperature is at 1.3 s, so the cooler turns on at the next tick, at 2.0 s of `millis()` (1.5 s after `setup()` starts the sensors). The corrected figure is about 2 s of `millis()` (the first tick at 1.0 s still sees no valid temperature); the earlier headline "about 1 s" was wrong, per `opus-fidelity-check.md` R4 and M1. If setup overhead after the delay is large, the real figure could be about 1.5 to 2.3 s. These are `millis()` values, not time after power-on. The DHT22 is not even valid yet (`test_cooler_start_at_boot_uses_ds18b20_before_dht22_has_read`).
- With a reset every 60 s and T above 24 C (S6): six ON edges in 5 min, OFF gaps of about 2 s instead of 180 s (`test_reboot_loop_cycles_the_cooler_faster_than_three_minutes`). Without resets the min-OFF is honoured (`test_without_reset_min_off_time_is_honoured`).
- Reset itself also drops the relay to OFF (line 375), so every reset is an immediate OFF/ON cycle for the Peltier supply.

Plain-language impact
- The 3 min protection for the Peltier modules does not work across a reset. A reboot loop (or manual power cycling) can switch the cooler on and off every few seconds to a minute, which is the stress the min-time was meant to prevent. In normal running without resets there is no problem.

## Summary of assumptions and limits
- Model time step is 10 to 100 ms; the real `loop()` is much faster, so timings can differ by a few ms to tens of ms.
- Sensors are modelled by value and answer/no answer, not by physics. The CO2 reply is assumed to arrive within one loop call.
- The independent second read (Opus) is DONE: see `opus-fidelity-check.md` (no logic mismatch; R4 timing corrected; unmodelled behaviour M1-M10 listed). It is a second reader, not execution on hardware.
