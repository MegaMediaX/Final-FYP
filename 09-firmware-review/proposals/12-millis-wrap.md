# 12. The CO2 warm-up restarts every 49.7 days (millis wrap)

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 12 of 12 | Severity: Low | Diff: `proposals/12-millis-wrap.diff`

## What happens
- Line 297 computes `co2WarmingUp = (now - co2StartMs) < 180000` on every call. When `millis()` wraps after 2^32 ms (49.7 days of uptime) the difference is small again, so the 3 min warm-up flag becomes true again and the fans ignore CO2 for 3 min.
- The min-time guards (lines 386, 391, 397, 436) use the same difference form. They are correct, but a device that has not changed for 49.7 days may be blocked once for up to 30 s, 3 min or 10 min. Not fixed here: harmless.

## Why it matters for the mushroom farm
A chamber that runs for weeks without a reset loses CO2 ventilation for 3 minutes once every 49.7 days. Small, but trivial to remove.

## Minimal fix
`12-millis-wrap.diff`, one line: the flag may only fall (`if (co2WarmingUp) co2WarmingUp = ...`).

## Proof in the Python model
`tests/patched/test_fix12_millis_wrap.py`: `test_warmup_flag_after_the_wrap`, `test_fans_ignore_co2_after_wrap_only_in_original`. The clock is jumped to 50 s before 2^32 ms, so the test needs no 49 days of simulation.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
None.

## Suggested bench check for Ameer
Not testable on a bench in reasonable time. Review only.
