# 10. Manual `C1` skips the cooler's 3 min min-OFF protection

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 7 of 12 | Severity: Medium | Diff: `proposals/10-manual-cooler-min-time.diff`

## What happens
- Lines 455-456 call `setCool(..., force = true)`, so `C1`, `C0`, `C1` typed in a second switch the Peltier relay on, off and on.

## Why it matters for the mushroom farm
The 3 min rule exists for the Peltier modules and the 30 A relay. A hurried bench session, or a terminal macro, can cycle them. Related to proposal 04 (same relay, same protection).

## Minimal fix
`10-manual-cooler-min-time.diff`: `C1` uses the normal min-OFF time and prints `CMD,refused=cooler min time (C1F forces)` when refused. `C0` stays forced: an OFF request is never refused by a timer (as `P0` and the ERR cutoff are never refused). New `C1F` forces ON, for bench use only. There is no `C0F`. Limiting the ON side is enough against rapid cycling, because every start needs 3 min OFF first.

## Proof in the Python model
`tests/patched/test_fix10_manual_cooler.py`: `test_c1_c0_c1_toggling` (2 starts before, 1 after), `test_c1_waits_for_min_off_then_works`, `test_c0_always_switches_the_cooler_off_even_inside_min_on`, `test_c1_right_after_forced_c0_is_refused_until_min_off_passed`, `test_c0f_no_longer_exists`, `test_forced_commands_still_bypass`, `test_other_manual_commands_unchanged`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- Relay-click test (plan step 1): switching ON right after an OFF now needs `C1F` (or 3 min of waiting); `C0` works at any time. Fans and humidifier keep their forced behaviour (30 s rule bypass is harmless for them).

## Suggested bench check for Ameer
**Safety first: hot-side heatsink fan switched on and running before the cooler relay is switched on (check, or run it, before any `C1`/`C1F` or before the 3 min boot hold ends).** `M`, `C1F` (click), `C0` right after: the cooler switches off at once (no refusal). `C1` right after that: expect `CMD,refused=...`; after 3 min `C1` works.
