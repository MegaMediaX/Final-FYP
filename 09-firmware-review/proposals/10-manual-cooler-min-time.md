# 10. Manual `C1`/`C0` skip the cooler's 3 min protection

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 7 of 12 | Severity: Medium | Diff: `proposals/10-manual-cooler-min-time.diff`

## What happens
- Lines 455-456 call `setCool(..., force = true)`, so `C1`, `C0`, `C1` typed in a second switch the Peltier relay on, off and on.

## Why it matters for the mushroom farm
The 3 min rule exists for the Peltier modules and the 30 A relay. A hurried bench session, or a terminal macro, can cycle them. Related to proposal 04 (same relay, same protection).

## Minimal fix
`10-manual-cooler-min-time.diff`: `C1`/`C0` use the normal min times and print `CMD,refused=cooler min time (C1F forces)` when refused. New `C1F`/`C0F` force, for bench use only.

## Proof in the Python model
`tests/patched/test_fix10_manual_cooler.py`: `test_c1_c0_c1_toggling` (2 starts before, 1 after), `test_c1_waits_for_min_off_then_works`, `test_c0_respects_min_on_and_works_after_three_minutes`, `test_forced_commands_still_bypass`, `test_other_manual_commands_unchanged`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- Relay-click test (plan step 1) with `C1`/`C0` now needs `C1F`/`C0F`. Fans and humidifier keep their forced behaviour (30 s rule bypass is harmless for them).

## Suggested bench check for Ameer
`M`, `C1F` (click), `C0` right after: expect `CMD,refused=...`. After 3 min `C0` works.
