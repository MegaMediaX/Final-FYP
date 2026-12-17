# 05. Noise left in the buffer breaks the next `A`

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 8 of 12 | Severity: Medium-low | Diff: `proposals/05-noise-in-buffer.diff`

## What happens
- A line ends only at `\n` or `\r` (line 445). Bytes without a line end stay in `buf` and are glued in front of the next command, so `A` after noise becomes e.g. `\x01\x02A` and is rejected as unknown (which also enters MANUAL).

## Why it matters for the mushroom farm
After a glitch the operator cannot get back to AUTO with a single `A`; he has to send a line end first, and may not realise it. Combined with proposal 01 this is the way a chamber stays in MANUAL unnoticed.

## Minimal fix
`05-noise-in-buffer.diff`: a half-received line is dropped when the next byte arrives more than 1 s after the previous one (`CMD_LINE_TIMEOUT_MS`).

## Proof in the Python model
`tests/patched/test_fix05_07_parser.py`: `test_noise_then_a_a_second_later`, `test_slow_typing_within_the_timeout_is_not_dropped`, `test_noise_and_a_in_same_second_is_rejected_not_misread`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
Noise and `A` within 1 s are still joined; the line is rejected (with 06) and a second clean `A` works. Typing slower than 1 s per character is not supported. Terminals that send each keystroke at once (PuTTY, `screen`) can drop a line typed slowly; the Arduino Serial Monitor sends a whole line.

## Suggested bench check for Ameer
Send a stray byte without Enter, wait 2 s, then `A`+Enter: `MODE,AUTO`.
