# 08. A probe out of the soil or a broken wire reads dry, so the pump waters every 10 min without limit

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 3 of 12 | Severity: Medium-high | Diff: `proposals/08-soil-probe-dry.diff`

## What happens
- Only a raw value below 50 counts as a probe fault (lines 182, 233). A probe pulled out of the casing reads about 4095, which is 0 % moisture. A broken AO wire leaves GPIO34/35 floating (no internal pull) and can read high too.
- Lines 435-437 then start a 5 s pulse every 10 min, forever. There is no cap on the total water and no float switch.

## Why it matters for the mushroom farm
The casing floods slowly and nobody is told. This is the same over-watering as proposal 02, from a sensor fault instead of a reset, and it is also the most likely way a real probe fails (cable pulled while handling the casing).

## Minimal fix
`08-soil-probe-dry.diff`: if two AUTO pulses in a row did not raise the soil value by at least 3 points (`SOIL_MIN_RISE_PCT`), further AUTO pulses are blocked (`PUMP_MAX_NO_RISE = 2`, so three pulses at most) and one line `WARN,pump_blocked=soil_not_rising` is printed. The block clears when the soil reads 60 % or more. Manual `P` still works.

## Proof in the Python model
`tests/patched/test_fix08_soil_probe.py`: `test_probe_in_air_for_two_hours` (11+ pulses before, 3 after, one WARN line), `test_real_watering_that_raises_the_reading_is_not_blocked`, `test_block_clears_when_soil_reads_wet_again`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- A real casing whose reading rises less than 3 points per pulse would also be blocked after three pulses. The two constants are Ameer's to tune against the real probe response (not known yet).
- The block is kept in RAM only; a reset (with proposal 02: after 10 min) allows up to three more pulses.

- **Open limit (not fixed here): one probe out, one in soil.** The 16 Dec sample (software.md:58) shows `soil1=11,soil2=0`. The pump rule uses the average, so with one probe at 0 % the average cannot reach 60 %, the pump keeps watering until the good probe saturates, and this block only trips after that. Then the block does not clear (it needs a reading of 60 % or more). A per-probe plausibility check (a probe at or near the in-air `SOIL_DRY_RAW`, about 4000+, treated as a fault like raw below 50) would carry the rule on the other probe alone. It is not in the diff because the in-air and dry-casing raw values have not been measured, so a safe threshold is unknown; Ameer can choose it once he has raw readings from both.

## Suggested bench check for Ameer
**Safety first: pump submerged in water (plan.md:50, status.md:30) and its outlet into a container away from the electronics, before you run this check.** With the probe in air and the board running: three pulses 10 min apart, then `WARN,pump_blocked=soil_not_rising` and no more pulses.
