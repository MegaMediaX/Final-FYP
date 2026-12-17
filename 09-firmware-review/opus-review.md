# Independent review of 09-firmware-review (Opus, 2026-12-18)

Scope: the 12 proposals (`proposals/NN-*.md` + `.diff`), `all-fixes.diff`, `doc-corrections.md`, `README.md` (the note for Ameer) and `model-patched/`. I checked them against the original `00-inbox-raw/extracted/Fyp-balamand/sensorcode/automatic_control_code/automatic_control_code.ino` and `08-control-sim/docs/findings.md`. Nothing was compiled, no board or port was touched, and no file was edited except this one.

## What I checked and found correct
- `proposals/automatic_control_code.baseline.ino` is byte-identical to Ameer's original (`diff`: no output).
- All 13 diffs apply cleanly to a scratch copy of the baseline (`patch --dry-run -p1`), and so does `all-fixes.diff`.
- `model-patched`: 198 tests pass (`../.venv/bin/python -I -m pytest -q`). I spot-checked `firmware.py` (`ctrl_update`, `serial_commands`, `_dispatch`) against every diff. The model follows the C text, including the order of the stale, bad-byte and overflow checks.
- Each diff does what its note says (traced by hand: 08 allows exactly 3 pulses, 05+06+07 together reset `bad` on a stale line, 12 latches only downward, and so on).
- I found no compile errors by reading: the identifiers are declared before use, `continue` is used only inside the `while`, and default arguments are fine. The diffs are still uncompiled, so a compile of `all-fixes` is the first bench step.
- None of the diffs touches the boot order in `ctrlBegin()` (OFF level written before `pinMode`), so relay state at boot is unchanged. All new time comparisons use the same wrap-safe `now - t` unsigned form. `atoi` input is capped at 6 digits by the 7-character buffer, so it cannot overflow.
- doc-corrections rows 1, 3, 4, 6, 7, 8 and 9 match the code.

## Findings (severity-ranked)

### High
**H1. Proposal 10 refuses an OFF command (`C0`) for up to 3 min.** With diff 10, `C0` uses the min-ON time, so after a `C1`/`C1F` the operator cannot switch the Peltier cooler off for 3 min without knowing `C0F`. An OFF request should never be refused by a timer. Example: the hot-side fan stops on the bench and the module overheats in seconds. The rest of the package follows the opposite rule: `P0` always works, the ERR cutoff is forced, and doc-corrections row 5 tells people "to stop everything send F0, H0, C0, P0", which stops being true once 10 is applied.
*Correction:* `C0` stays forced (`setCool(false, now, true)`). Only `C1` respects the min-OFF and prints `CMD,refused=...`. `C1F` stays as the bench override and `C0F` is dropped. Limiting the ON side alone already prevents rapid cycling, because every start needs 3 min OFF first. Update note 10, its test `test_c0_respects_min_on_and_works_after_three_minutes`, and `all-fixes.diff` to match.

### Medium
**M1. doc-corrections line references do not match the current docs.** `00-inbox-raw/software.md` has 69 lines, `plan.md` 50 and `status.md` 55. The references were copied from `05-research-findings/03-code-analysis.md`, which seems to have used an older, longer version.
- Row 2: `software.md:106` and `plan.md:246` do not exist. They should be `software.md:51` and `plan.md:32`.
- Row 5: `software.md:94` does not exist. Keep `:37` and `:39`.
- Row 7: `software.md:113` does not exist. Use `:58-59`.
- Row 10: `software.md:70` should be `software.md:15`.
- Row 11: `plan.md:234` should be `plan.md:20`.
Rows 1, 3, 4 and 6 are correct.
*Also row 11:* `plan.md:20` does record "10 min lockout works in auto mode" as passed. Instead of "no record of it being tested", write: "claimed as passed in plan.md:20; status.md:22 and the pump report only record 'water flowed on a 5 s pulse', so no evidence of the lockout itself is recorded".

**M2. Proposals 02 and 04 turn a fast reset loop into no watering and no cooling, and nothing tells Ameer.** Note 04 only says "waits 3 min after a clean power-up". With 04, a reset loop with a period under 3 min means the cooler never runs: the Peltier is protected, but the chamber can overheat. With 02, a loop under 10 min never waters; this one is tested on purpose but not presented as a trade-off. Both are probably the right choice, but neither is announced on serial.
*Correction:* add this trade-off to notes 04 and 02 and to the README "Caveats". Suggest one boot line with `esp_reset_reason()` (e.g. `BOOT,reason=BROWNOUT`) so reset loops show up in the log; 11-wifi-design already plans to show `reset_reason`. Optional: a `WARN,cooler_hold=boot` line while the boot hold blocks a wanted start.

**M3. Proposal 08 misses the case actually seen in the data: one probe out, one in soil.** The 16 Dec sample in `software.md:58` shows `soil1=11,soil2=0`. The pump rule uses the average, so with one probe at 0 % the average can never reach 60 %. The pump keeps watering the real casing until the good probe saturates, and only then does the no-rise block trip. After that the block never clears (it needs average >= 60). The note's "block clears when the soil reads 60 % or more" is therefore never reached in this failure.
*Correction:* add a per-probe plausibility check next to 08. A probe whose raw value is at or near `SOIL_DRY_RAW` (in-air calibration, about 4000+) is treated as a fault for that probe, the same way raw < 50 is today. The other probe then carries the rule alone. State the one-probe case in note 08.

**M4. Some bench checks run actuators without the safety preconditions.**
- 02 ("no pump click for 10 min, then one pulse"), 08 ("three pulses 10 min apart" with the probe in air) and 11 (`P3`, `P3`) all run the pump. Each should say: pump submerged (plan.md:50, status.md:30) and outlet into a container away from the electronics.
- 10 (`C1F`) and 04 (power-cycle above 24 C) switch the Peltier on. Each should say: hot-side heatsink fan powered first.
- 01's "wait 15 min idle" check ends with automatic control resuming unattended, which can start the pump or cooler. The same applies to any long manual bench session. The note should say this, and Ameer may want a `WARN,manual_timeout_in=60s` line before the switch.

**M5. README wording overstates in places and under-instructs in others.**
- "Resets less than 3 min apart switch CO2 control off **for good**" (README table and note 09 title): it only lasts as long as the resets continue. Use "for as long as the resets continue".
- The README says the patches are uncompiled and not bench-tested, but it never recommends a procedure. Add one sentence, for example: "If you take any of these, please apply them one at a time on a copy, compile, and run the bench check in its note before relying on it. Keep your current file as the fallback." Without that, `all-fixes.diff` reads like a ready-to-apply bundle.
- Proposal 01 changes the meaning of `H0`. Once applied, the habit in status.md:30 ("send H0 to go to manual") is silently ignored in AUTO, so the pump keeps its AUTO behaviour. Say in the README that the bench notes must be updated together with 01. doc-corrections row 5 covers only the before-01 case.

### Low
- **L1. Note 09 wording.** "Never hold them on" is inaccurate: during warm-up the fans stay on as long as CO2 is above 1000 ppm. What is dropped is the 800 ppm hysteresis. Say "no hysteresis during warm-up: fans follow the 1000 ppm line only".
- **L2. 03 and 09 together.** `WARN,unused_inputs=CO2` is printed at every boot and lasts the whole warm-up, even when 09 uses the warm-up reading to start the fans. That is harmless, but say so in note 03.
- **L3. 06.** `toupper(c)` with a negative `char` (bytes >= 0x80) is undefined behaviour in C. The bug exists already, and the patch still calls `toupper` before rejecting the byte. Use `toupper((unsigned char)c)`.
- **L4. Lax `P<n>` parsing (already in the original, not raised).** `atoi` accepts `P1X` as 1 s and `P 5` as 5 s. The range check holds, so the impact is low. Mention it in note 07 or 11 as known and accepted.
- **L5. 05's 1 s gap between characters.** Terminals that send each keystroke (PuTTY, screen) drop a line typed slowly. The note says this; the README should say it too, because Ameer may not use the Arduino Serial Monitor.
- **L6. Authorship.** The README says "Marven's software helper". If the review was produced with an AI assistant, saying so plainly would be more transparent for Ameer and for the FYP record. This is Marven's call.

## Verdict on the README for Ameer
**Not as is. It can be forwarded after small edits.** The tone is right: polite, recommendation-only, and the README says plainly that Ameer owns the firmware and that nothing was compiled or tested. I found no wording that orders him to apply anything. Before sending:
1. Fix H1 (keep `C0` always forced) in note 10, its diff and `all-fixes.diff`.
2. Correct the doc-corrections line references (M1).
3. Add the "apply one at a time, compile, bench-check" sentence and the reset-loop trade-off (M2, M5).
4. Add the water and heatsink preconditions to the bench checks (M4).
5. Change "for good" to "while resets continue".
M3 (one probe out) can go in as a new item or as a known limit of 08. The rest is optional.

## Review fixes applied (2026-12-18)
Text and model only: nothing compiled, uploaded or run on hardware; nothing under `00-inbox-raw` edited; nothing sent. Model suite after the fixes: 200 passed (was 198), line coverage 99.7 % (587/589). All 12 diffs and `all-fixes.diff` pass `patch --dry-run -p1` and `git apply --check` on scratch copies of the baseline; the baseline is still byte-identical to Ameer's file.

| Finding | Status | What was done |
|---|---|---|
| H1 `C0` refused by min-ON | Fixed | Test first (3 failing), then `firmware.py`: `C0` always forced, only `C1` waits out the min-OFF, `C1F` stays, `C0F` removed. Tests replaced: `test_c0_always_switches_the_cooler_off_even_inside_min_on`, `test_c1_right_after_forced_c0_is_refused_until_min_off_passed`, `test_c1f_still_bypasses_min_off`, `test_c0f_no_longer_exists`; `test_fix01` now uses `C0`. Diff 10, `all-fixes.diff` (regenerated) and note 10 updated. |
| M1 doc-corrections line references | Fixed | Rows 2, 5, 7, 10, 11 corrected against the current docs (software.md 69 lines, plan.md 50, status.md 55): `software.md:51`, `plan.md:32`, `software.md:37/:39`, `software.md:58-59`, `software.md:15`, `plan.md:20`. Row 11 reworded as the review suggests (claimed in plan.md:20, no lockout evidence in status.md:22). |
| M2 reset-loop trade-off | Fixed (documented) | Added to notes 02 and 04 and the README Caveats: resets under 3 min = no cooling, under 10 min = no watering, silent. Boot line with `esp_reset_reason()` and `WARN,cooler_hold=boot` offered as optional, not in any diff. Note 09 title now "for as long as the resets continue". |
| M3 one probe out, one in soil (08) | Open, documented | No diff change: the safe threshold needs measured in-air and dry-casing raw values, which do not exist yet. Stated as an open limit in note 08 with the review's suggested per-probe check. |
| M4 bench-check preconditions | Fixed | "Pump submerged, outlet into a container" added to the bench checks of 02, 08 and 11; "hot-side heatsink fan on first" added to 04 and 10; note 01 warns that automatic control resumes unattended after the manual timeout. The `WARN,manual_timeout_in=60s` line is only suggested. (Note 11's `P3` check and the 09 check were covered; 09 runs fans only.) |
| M5 README wording | Fixed | "for good" removed (README table, item 5, note 09 title); "apply one at a time, on a copy, compile and bench-check each before the next, keep your file as the fallback" added; `all-fixes.diff` described as a reading aid; `H0` change with 01 added (also doc-corrections row 5); reset-loop trade-off and "nothing compiled or run on hardware" stated. Recommendation-only tone kept. Test count now 200. |
| L1 note 09 wording | Fixed | "no hysteresis during warm-up: the fans follow the 1000 ppm line only". |
| L2 03 and 09 together | Fixed | Sentence added to note 03. |
| L3 `toupper` with negative `char` | Fixed | `toupper((unsigned char)c)` on the added lines of diffs 05, 06, 07 and `all-fixes.diff` (the original line is untouched context). Uncompiled. |
| L4 lax `P<n>` parsing | Fixed (documented) | Known and accepted, in note 07. |
| L5 05's 1 s gap and terminals | Fixed (documented) | In note 05 and the README Caveats. |
| L6 authorship wording | Open, Marven's call | README still says "Marven's software helper"; not changed. |
