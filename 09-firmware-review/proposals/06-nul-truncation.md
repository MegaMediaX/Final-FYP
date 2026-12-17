# 06. A NUL byte truncates the command (`A\0junk` counts as `A`)

> Recommendation for Ameer, who owns this firmware. Nothing was applied to his file. The diff is written against a text copy (`automatic_control_code.baseline.ino`), is UNCOMPILED and not bench-tested. Model results show what the source text says, not what the board does.

Rank 10 of 12 | Severity: Low | Diff: `proposals/06-nul-truncation.diff`

## What happens
- Line 445 stores every byte, including NUL. `strcmp` stops at the first NUL, so `A\0junk` equals `A`, `F\x001` equals `F`, and a NUL-only line still enters MANUAL.

## Why it matters for the mushroom farm
Corrupted bytes can be taken for valid commands (a corrupted `A\0...` returns to AUTO, a corrupted pump command may start a pulse). Unlikely on a short USB cable, but the fix is small.

## Minimal fix
`06-nul-truncation.diff`: any byte below 0x20 or above 0x7E marks the line bad. A bad line is dropped with `CMD,rejected` and changes nothing.

## Proof in the Python model
`tests/patched/test_fix05_07_parser.py`: `test_a_followed_by_nul_junk`, `test_bad_bytes_never_execute_a_command`, `test_lowercase_and_crlf_still_accepted`.

Run: `cd model-patched && ../.venv/bin/python -I -m pytest -q` (all pass).

## Side effects and trade-offs
Any non-ASCII byte (for example an accented letter pasted into the terminal) rejects the line.

## Suggested bench check for Ameer
Send `A` followed by a NUL byte and text from a terminal that can send binary: expect `CMD,rejected`.
