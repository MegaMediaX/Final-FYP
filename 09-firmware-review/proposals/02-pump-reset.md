# 02. Pump pulses at the first soil reading after every reset

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 2 of 12 | Severity: High | Diff: `proposals/02-pump-reset.diff`

## What happens
- `pumpEverRun` (line 366) is a RAM variable, false after every reset. The 10 min lockout is only checked when it is true (lines 435-437). The first soil reading comes 150 ms after start (lines 196, 216), so the pump starts at the first control tick, about 1.0 s of `millis()`.
- Without resets the lockout works (one pulse per 10 min).

## Why it matters for the mushroom farm
A brown-out, watchdog or power-cycle loop (loose supply, relay noise on the 5 V rail) waters the casing for 5 s on every boot whenever soil reads under 60 %, with no 10 min spacing and no float switch. Four resets in 100 s give four pulses (scenario S3). This can over-water the casing.

## Minimal fix
`02-pump-reset.diff`, two lines in `ctrlBegin()`: `pumpLastPulse = now; pumpEverRun = true;`. Boot counts as a pulse, so the first AUTO pulse comes 10 min after boot. Manual `P` is not affected.

## Proof in the Python model
`tests/patched/test_fix02_pump_reset.py`: `test_s3_reset_loop_pulses` (4 pulses before, 0 after), `test_reset_every_9_minutes_never_waters_automatically`, `test_no_pulse_in_first_ten_minutes_after_boot_then_normal_cycle`, `test_pulses_spaced_ten_minutes_without_reset_are_unchanged_in_count_per_time`, `test_wet_soil_never_pulses`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- A genuinely dry casing waits 10 min after every boot before its first automatic pulse.
- A reset loop with a period above 10 min still waters once per boot. Saving the last pulse time in flash (NVS) would remove that; it is Ameer's call.
- Does not replace a float switch on a spare GPIO (pin choice is Ameer's).

## Suggested bench check for Ameer
Reset the board (EN button) with the probe in air: no pump click for 10 min, then one pulse. Repeat the reset every few minutes: no pulse.
