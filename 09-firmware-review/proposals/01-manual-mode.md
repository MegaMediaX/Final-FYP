# 01. Unknown lines and any stray command silently enter MANUAL

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 1 of 12 | Severity: High | Diff: `proposals/01-manual-mode.diff`

## What happens
- Line 449 only treats the exact line `A` as "go to AUTO". Line 450 then sets `manualMode = true` for every other non-empty line before it is looked up, so `H0`, a typo, `x` or line noise all freeze the automatic rules (line 410).
- For an unknown line the code prints only `CMD,unknown=...` (line 462) and skips the `MODE,MANUAL` message, so nothing says the mode changed.
- Nothing ever returns to AUTO by itself. MANUAL also skips every ERR cutoff and min-time rule.

## Why it matters for the mushroom farm
A bumped USB cable, a terminal that sends a prompt or an `H0` meant for the humidifier leaves the cooler, fans and pump in whatever state they were. Worst case (scenario S1): cooler ON, `H0` typed, then both temperature sensors fail. In AUTO the cooler is cut within about 20 s; in MANUAL it keeps running for as long as the board is up. A fan or cooler stuck on can over-dry or over-cool the substrate, or let CO2 or heat build up unseen.

## Minimal fix
`01-manual-mode.diff`. (a) New command `M` enters MANUAL and says so. (b) In AUTO every line except `A` and `M` is ignored with `CMD,ignored=<line> (send M first)`. (c) Manual returns to AUTO after 15 min without an accepted command (`MANUAL_TIMEOUT_MS`). (d) In MANUAL the cooler is still switched off when no air temperature exists at all (DHT22 and DS18B20 both lost). (e) Header lines 37-40 updated.

## Proof in the Python model
`tests/patched/test_fix01_manual_mode.py` (each risk test runs on the original behaviour to show the risk and on the patched one to show it gone): `test_h0_in_auto_mode`, `test_unknown_or_noise_line_does_not_change_mode`, `test_s1_cooler_stays_on_when_both_air_sensors_fail_in_manual`, `test_manual_mode_times_out_after_15_minutes`, plus normal-behaviour checks (`M` then F1/H1/P/C work, `A` always returns, pump pulse still ends in MANUAL).

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
- `H0` changes meaning: after this patch the habit in status.md:30 ("send `H0` to go to manual") is silently ignored in AUTO and the pump keeps its AUTO behaviour. The bench notes must be updated together with this patch (see doc-corrections row 5).
- Bench work now needs `M` first. The old habit of sending `H0` to "go to manual" no longer works (it is ignored in AUTO).
- Side effect: in the first ~1.3 s after boot there is no air temperature yet, so a `C1F` sent that early is switched off again. Wait 2 s after boot (test `test_side_effect_manual_c1_in_the_first_second_is_cut_by_the_no_sensor_rule`).
- Bench tests of the cooler with both temperature sensors unplugged are impossible in MANUAL on purpose.
- Lighter alternative if Ameer prefers: keep today's rule that valid commands enter MANUAL, change only (b) for unknown lines, keep (c) and (d). This still leaves `H0` entering MANUAL.

## Suggested bench check for Ameer
Send `x` and then `H0` in AUTO: expect `CMD,ignored=` lines and `mode=AUTO` in the next `CTRL` line. Send `M`, `F1`: fans on, `mode=MANUAL`. Wait 15 min idle: `MODE,AUTO,reason=manual-timeout`. **Note: after the timeout, automatic control resumes unattended and can start the pump or cooler (same for any long bench session left in MANUAL). Have the pump in water and the heatsink fan on first, or disconnect the loads. A `WARN,manual_timeout_in=60s` line before the switch would help; it is not in the diff.**
