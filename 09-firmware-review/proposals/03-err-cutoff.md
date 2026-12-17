# 03. ERR cutoff only when both redundant sensors fail (header line 30 is wrong)

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 6 of 12 | Severity: Medium | Diff: `proposals/03-err-cutoff.diff`

## What happens
- Header line 30 says a device whose sensor has no valid reading is switched OFF. The code does that only for the humidifier (line 424) and for the pump (no start without a soil value, line 435).
- Fans are forced off only when BOTH CO2 and RH are lost (line 421); the cooler only when BOTH DHT22 and DS18B20 are lost (line 430). With one input lost the device follows the other input.
- During the 3 min CO2 warm-up the fans ignore CO2 by design (line 415).

## Why it matters for the mushroom farm
Falling back to a second sensor is good design, so the actuation is not the bug. The problem is silence: if CO2 fails while CO2 is high, the fans follow humidity alone and may stop while CO2 stays high. The only trace is `co2=ERR` in the 5 s summary. The header also promises more than the code does, which misleads the report.

## Minimal fix
`03-err-cutoff.diff`. Actuation is unchanged. (a) Header line 30 replaced by an accurate statement. (b) One line per change when an input is not used: `WARN,unused_inputs=CO2 RH DS18B20 SOIL` (names of the lost inputs), and `INFO,all_inputs_used` when all are back. A few such lines in the first seconds after boot are normal because sensors start one after another.
Rejected alternative: switching fans off when CO2 is lost. With CO2 unknown that removes ventilation, which is the worse failure. Ameer may still choose it.

## Proof in the Python model
`tests/patched/test_fix03_err_visibility.py`: `test_co2_lost_alone_fans_still_follow_rh_and_warning_is_printed` (S4), `test_dht_lost_cooler_keeps_running_on_ds18b20_and_warns` (S5), `test_one_warning_per_change_not_one_per_second`, `test_info_line_when_everything_is_back`, `test_both_sources_lost_still_cut_the_devices_in_auto`, `test_soil_loss_is_reported_and_pump_never_starts`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- Two new line types (`WARN,` and `INFO,`) appear in the serial output. A log parser must tolerate unknown line prefixes (the WP3 parser is meant to).

- `WARN,unused_inputs=CO2` is printed at every boot and lasts the whole CO2 warm-up, even when proposal 09 uses the warm-up reading to start the fans. That is harmless.

## Suggested bench check for Ameer
Unplug the CO2 sensor TX wire: after about 15 s expect one `WARN,unused_inputs=CO2` line and `co2=ERR`. Replug: `INFO,all_inputs_used`.
