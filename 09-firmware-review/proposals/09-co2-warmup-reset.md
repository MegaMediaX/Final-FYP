# 09. Resets less than 3 min apart switch CO2 control off for as long as the resets continue

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 5 of 12 | Severity: Medium | Diff: `proposals/09-co2-warmup-reset.diff`

## What happens
- `co2WarmingUp` restarts at every boot (lines 289, 297) and the fans ignore CO2 while it is true (line 415).
- In a reboot loop with a period under 3 min the fans never react to CO2.

## Why it matters for the mushroom farm
The same supply fault that causes proposals 02 and 04 also turns off CO2 ventilation, so a chamber can build up CO2 while it resets. (If the MH-Z14A keeps its 5 V across an ESP32-only reset it may already be warm; the sketch cannot tell.)

## Minimal fix
`09-co2-warmup-reset.diff`: during warm-up a CO2 reading above 1000 ppm may switch the fans ON (no hysteresis during warm-up: the fans follow the 1000 ppm line only, they are not held on down to 800 ppm; the OFF side stays AUTO/RH-driven). After warm-up nothing changes.

## Proof in the Python model
`tests/patched/test_fix09_co2_warmup.py`: `test_reset_loop_with_high_co2` (fans off before, on after), `test_low_co2_during_warmup_does_not_start_fans`, `test_warmup_reading_never_holds_the_fans_on`, `test_after_warmup_behaviour_is_the_original_one`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- Open question for Ameer, not answered by the sources: what does the MH-Z14A output in its first minutes (a fixed value, a low value, a drifting one)? If it can show more than 1000 ppm while cold, the fans would run needlessly for up to 3 min after each boot. Check on the bench before accepting this proposal; the fan-ON direction is the safe one, so the cost is some humidity.

## Suggested bench check for Ameer
Breathe on the CO2 sensor within 60 s of a boot: expect `fanWhy=CO2`. Also log the raw CO2 value for the first 3 min after a cold start (power-up and EN-button reset).
