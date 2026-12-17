# 04. Cooler can start about 2 s after boot, skipping the 3 min min-OFF

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 4 of 12 | Severity: High | Diff: `proposals/04-cooler-boot.diff`

## What happens
- Line 381 sets `coolChanged = now - COOLER_MIN_OFF_MS`, so the 3 min OFF timer looks already expired at boot (uint32 wrap-around). Header line 28 promises min 3 min OFF.
- Timing: the first control tick at about 1.0 s of `millis()` still sees no temperature (DS18B20 is ready 0.8 s after `dsBegin`), so the cooler starts at the tick at about 2.0 s of `millis()` (about 1.5-2.3 s depending on setup time). With no DS18B20 it waits for the DHT22 and starts at about 3 s. (The first review wrote "about 1 s after power-on"; both numbers were corrected: it is `millis()`, not time since power-on.)
- A reset also drops the relay OFF first (line 375), so every reset is an OFF/ON cycle.

## Why it matters for the mushroom farm
The 3 min rule exists to protect the Peltier modules and the 30 A cooler relay. A reboot loop with air above 24 C cycles them every reset (scenario S6: 6 starts in 5 min with a reset each minute, OFF gaps of about 2 s instead of 180 s). Normal running without resets is fine.

## Minimal fix
`04-cooler-boot.diff`, one line: `coolChanged = now;` so the min-OFF counts from boot. Forced OFF (ERR cutoff) is unaffected.

## Proof in the Python model
`tests/patched/test_fix04_cooler_boot.py`: `test_first_start_after_boot` (starts at under 2.5 s before, 3 min after), `test_s6_reboot_loop` (6 starts before, 0 after), `test_reset_while_cooler_on_waits_three_minutes_before_next_start`, `test_normal_cooling_cycle_unchanged_after_the_first_three_minutes`, `test_err_cutoff_still_immediate`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- After a clean power-up the chamber waits 3 min before the first cooling, even when it is hot. Acceptable for a thermally slow box; Ameer can use a shorter value for boot only if he prefers.
- Manual forced `C1F` is still immediate (see proposal 10).

- Reset-loop trade-off (silent): with this patch, resets less than 3 min apart mean the cooler never runs and resets less than 10 min apart mean the pump never waters, and nothing is printed to say so. Cooler: the Peltier is protected, but a chamber can overheat while the board keeps resetting. Pump: the casing can dry out. Both are probably the right choice, since a board that keeps resetting should not run actuators on its own, but it should be known. Optional, Ameer's call (not in any diff): print one boot line with `esp_reset_reason()` (for example `BOOT,reason=BROWNOUT`) so reset loops show up in the log, and a `WARN,cooler_hold=boot` line while the boot hold blocks a wanted start. 11-wifi-design already plans to report `reset_reason`.

## Suggested bench check for Ameer
**Safety first: hot-side heatsink fan switched on and running before the cooler relay is switched on (check, or run it, before any `C1`/`C1F` or before the 3 min boot hold ends).** Power-cycle the board with air above 24 C: cooler relay stays off for 3 min after boot, then clicks on at the next tick.
