# 07. Lines longer than 7 characters are silently cut (`P0000100` becomes `P000010`)

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 9 of 12 | Severity: Low | Diff: `proposals/07-long-command.diff`

## What happens
- `char buf[8]` keeps 7 characters; the rest is dropped without notice (line 445). `P0000100` (100 s, out of the 1-30 range) becomes `P000010` and is accepted as a 10 s pulse. Overlong unknown lines are reported cut.

## Why it matters for the mushroom farm
A mistyped pump command can run for a different time than the operator meant. Bounded by 30 s, but it defeats the range check.

## Minimal fix
`07-long-command.diff`: a line that overflows the buffer is dropped with `CMD,rejected`.

## Proof in the Python model
`tests/patched/test_fix05_07_parser.py`: `test_eight_char_p_command`, `test_seven_char_line_is_still_accepted`, `test_long_noise_line_is_rejected_and_next_line_is_clean`, `test_p_range_still_one_to_thirty`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
None for valid commands (longest is `P30`). Known and accepted, already in the original: `atoi` accepts `P1X` as 1 s and `P 5` as 5 s; the 1-30 range check still holds.

## Suggested bench check for Ameer
Send `P0000100`: expect `CMD,rejected`, no pump click.
