# 11. Manual `P`/`P<n>` ignore the soil reading and the lockout

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 11 of 12 | Severity: Low | Diff: `proposals/11-manual-pump.diff`

## What happens
- Lines 457-461: a manual pulse starts whenever the pump is idle, with no soil or lockout check; `P30` can be repeated. A manual pulse also restarts the AUTO lockout from that moment.

## Why it matters for the mushroom farm
Manual pumping is a bench feature and `P<n>` is capped at 30 s, but repeated lines can pour in a lot of water into the casing.

## Minimal fix
`11-manual-pump.diff`: manual pulses must be at least 60 s apart (`PUMP_MANUAL_GAP_MS`), otherwise `CMD,refused=pump gap 60 s`. `P0` always works.

## Proof in the Python model
`tests/patched/test_fix11_manual_pump.py`: `test_five_pulses_in_25_seconds` (5 before, 1 after), `test_pulses_60_seconds_apart_are_accepted`, `test_p0_always_works_and_first_pulse_is_not_delayed`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
Does not check soil moisture; that would stop wet-bench priming, which is a legitimate use.

## Suggested bench check for Ameer
**Safety first: pump submerged in water (plan.md:50, status.md:30) and its outlet into a container away from the electronics, before you run this check.** `M`, `P3`, `P3` again within a minute: second refused.
