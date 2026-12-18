# 07-proof-of-concept: "each public dataset is a new camera" (healthy-only detector)

Status 2026-12-18: protocol and code written, dry-run on VAL done, locked run NOT done. Nothing here has scored a TEST photo.

| file | what |
|---|---|
| `PROTOCOL.md` | pre-registered protocol (method, domains, N and seeds, threshold, metrics, gates, comparison, limits, hashes list) |
| `code/poc_score.py` | runner: `--dry-run` (VAL only, in-sample threshold), `--locked` (refuses if OUTDIR exists or a hash differs), `--print-hashes` |
| `code/poc_lib.py` | row loading with split guards, subset draw, threshold, cluster metrics, de-leak, gate, N curve, M18K report, hash check (statistics reused from `../02-code/v3lib.py`) |
| `code/poc_bank.py` | PatchCore-style bank and scoring (same method as `../06-better-approach/prototype/patchcore_proto.py`) |
| `code/tests/test_poc.py` | pytest, synthetic data only: `.venv/bin/python -I -m pytest code/tests` (run from `code/`) |
| `dryrun/` | dry-run output, VAL ONLY, in-sample threshold, plumbing check, NOT a result |
| `PRETRAIN-HASHES.txt` | to be written by the lead before the locked run (format in PROTOCOL section 10) |
| `locked-run-1/` | will be created by the locked run, once |

Locked command: `/home/marven/Documents/Final-FYP/15-mold-v3/.venv/bin/python -I code/poc_score.py --locked --outdir locked-run-1` (from this folder).
