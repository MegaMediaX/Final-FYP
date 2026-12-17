# Firmware review for Ameer: suggestions for `automatic_control_code.ino`

Hi Ameer,

Marven's software helper read your `automatic_control_code.ino` carefully and built a small Python model of it to see how it behaves in unusual situations. Nothing was compiled, uploaded or run on a board, and your file was not touched. Below are the things we found, ranked, each with a short note and a small patch (as text) that you can accept, change or ignore. The firmware is yours; these are only recommendations, and none of the patches has been compiled or bench-tested. **Nothing here has been compiled or run on any hardware: the patches and the Python model are text and desktop checks only.**

**If you take any of these, please apply them one at a time, on a copy of your file, compile and bench-check each one (the check is in its note) before the next, and keep your current file as the fallback.** `all-fixes.diff` is only a convenience for reading all the changes together; it is not a ready-to-apply bundle.

Thank you for the clear, well-commented code. The control structure made this review easy.

## Ranked list
| Rank | # | Finding | Patch |
|---|---|---|---|
| 1 | [01](proposals/01-manual-mode.md) | Unknown lines and any stray command silently enter MANUAL | `proposals/01-manual-mode.diff` |
| 2 | [02](proposals/02-pump-reset.md) | Pump pulses at the first soil reading after every reset | `proposals/02-pump-reset.diff` |
| 3 | [08](proposals/08-soil-probe-dry.md) | A probe out of the soil or a broken wire reads dry, so the pump waters every 10 min without limit | `proposals/08-soil-probe-dry.diff` |
| 4 | [04](proposals/04-cooler-boot.md) | Cooler can start about 2 s after boot, skipping the 3 min min-OFF | `proposals/04-cooler-boot.diff` |
| 5 | [09](proposals/09-co2-warmup-reset.md) | Resets less than 3 min apart switch CO2 control off for as long as the resets continue | `proposals/09-co2-warmup-reset.diff` |
| 6 | [03](proposals/03-err-cutoff.md) | ERR cutoff only when both redundant sensors fail (header line 30 is wrong) | `proposals/03-err-cutoff.diff` |
| 7 | [10](proposals/10-manual-cooler-min-time.md) | Manual `C1` skips the cooler's 3 min min-OFF protection (`C0` always works) | `proposals/10-manual-cooler-min-time.diff` |
| 8 | [05](proposals/05-noise-in-buffer.md) | Noise left in the buffer breaks the next `A` | `proposals/05-noise-in-buffer.diff` |
| 9 | [07](proposals/07-long-command.md) | Lines longer than 7 characters are silently cut (`P0000100` becomes `P000010`) | `proposals/07-long-command.diff` |
| 10 | [06](proposals/06-nul-truncation.md) | A NUL byte truncates the command (`A\0junk` counts as `A`) | `proposals/06-nul-truncation.diff` |
| 11 | [11](proposals/11-manual-pump.md) | Manual `P`/`P<n>` ignore the soil reading and the lockout | `proposals/11-manual-pump.diff` |
| 12 | [12](proposals/12-millis-wrap.md) | The CO2 warm-up restarts every 49.7 days (millis wrap) | `proposals/12-millis-wrap.diff` |

Short version of the top items:
1. **Any line other than `A` (including `H0` and line noise) puts the board in MANUAL**, where nothing reacts to sensors and nothing times out. Proposal: explicit `M`, ignore unknown lines, 15 min timeout, keep the cooler cutoff.
2. **The pump pulses at the first soil reading after every reset**, because the lockout is only in RAM. Proposal: count boot as a pulse.
3. **A probe out of soil or a broken wire reads dry**, so the pump waters every 10 min for ever. Proposal: stop after 3 pulses that did not raise the reading.
4. **The cooler can start about 2 s after boot** (millis), skipping its 3 min OFF time; a reset loop can cycle the Peltier relay. Proposal: one line.
5. Resets under 3 min apart keep CO2 control off for as long as the resets continue (warm-up restarts).

Smaller items: sensor-loss behaviour is good design but silent (and the header comment on line 30 overstates it), manual `C1/C0` and `P` bypass the protections, parser edge cases, and a warm-up flag that restarts every 49.7 days.

## What is in this folder
- `proposals/NN-*.md`: one short note per finding (what happens, why it matters, minimal fix, what the model shows, side effects, a bench check).
- `proposals/NN-*.diff`: the patch for each finding, written against `proposals/automatic_control_code.baseline.ino` (a text copy of your file). Each applies on its own; `proposals/all-fixes.diff` has them all together. They check out with `git apply --check` on the copy.
- `doc-corrections.md`: places in the docs and the header comment that do not match the code.
- `model-patched/`: the Python model with each proposal behind a flag, plus tests showing the risk before and the fix after, and that normal behaviour (thresholds, hysteresis, timing) is unchanged. 200 tests pass (line coverage 99.7 %); you do not need to run them.

## Caveats
- The model is a hand reading of your code checked against the source; it shows what the code text says, not what the board does. Boot timings are in `millis()` and approximate.
- Some choices are yours: the limits (15 min, 3 pulses, 3 %, 60 s), whether to save the pump time in flash, a float switch pin, and whether CO2 may start the fans during warm-up (proposal 09 needs one bench check first).
- Several proposals change bench habits: `M` before manual commands, `C1F` to force the cooler ON (`C0` always switches it off). Proposal 01 also changes what `H0` means: sending `H0` to "go to manual" (status.md:30) is then ignored in AUTO, so the bench notes must be updated together with 01.
- **Reset-loop trade-off (silent).** With proposals 04 and 02, a board that keeps resetting no longer runs actuators by itself: resets less than 3 min apart mean no cooling, and resets less than 10 min apart mean no automatic watering. Nothing is printed to say so. It is probably the right choice, but a chamber can overheat or dry while the cause of the resets is not fixed. A boot line with `esp_reset_reason()` would make such loops visible in the log; that is your call and is not in any diff.
- Terminals that send each keystroke at once (PuTTY, `screen`) can drop a line typed slowly because of proposal 05's 1 s gap between characters; the Arduino Serial Monitor sends whole lines.
- Open limit of proposal 08: with one probe out of the soil and one in it, the average reading is still wrong; see the note.
- Bench checks that run the pump need the pump submerged in water with the outlet in a container; checks that run the cooler need the hot-side heatsink fan on. Each note says so.

If any of this is unclear or you disagree, please say so; you know the hardware and we do not.
