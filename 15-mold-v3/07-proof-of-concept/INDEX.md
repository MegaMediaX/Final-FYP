# 07-proof-of-concept: "each public dataset is a new site" (healthy-only detector)

Status 2026-12-19: protocol and code revised after the pre-registration review (`../05-reviews/opus-poc-protocol-review.md`), dry-run on VAL done, locked run NOT done. Nothing here has scored a TEST photo.

| file | what |
|---|---|
| `PROTOCOL.md` | pre-registered protocol (method, domains, N and seeds, threshold, metrics, gates, comparison, limits, hashes list) |
| `code/poc_score.py` | runner: `--dry-run` (VAL only, in-sample threshold), `--locked` (refuses if any locked-run-* folder exists, except a declared `--crash-rerun-of`, or a hash differs), `--print-hashes` |
| `code/poc_lib.py` | row loading with split guards, subset draw, threshold, cluster metrics, de-leak, gate, N curve, M18K report, hash check (statistics reused from `../02-code/v3lib.py`) |
| `code/poc_bank.py` | PatchCore-style bank and scoring (same method as `../06-better-approach/prototype/patchcore_proto.py`) |
| `code/tests/test_poc.py` | pytest, synthetic data only: `.venv/bin/python -I -m pytest code/tests` (run from `code/`) |
| `requirements.lock` | pip freeze of `../.venv` (hashed) |
| `dryrun/` | dry-run output, VAL ONLY, in-sample threshold, plumbing check, NOT a result |
| `PRETRAIN-HASHES.txt` | to be written by the lead before the locked run (format in PROTOCOL section 10) |
| `locked-run-1/` | will be created by the locked run, once |

Locked command: `/home/marven/Documents/Final-FYP/15-mold-v3/.venv/bin/python -I code/poc_score.py --locked --outdir locked-run-1` (from this folder).
