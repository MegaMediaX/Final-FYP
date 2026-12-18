# 10-data-logging (WP3: sensor log parser, checks, plots)

Host-side tool for the sensor board's serial text. Reads a saved capture (file) or stdin only. It never opens a serial
port and never touches a board. Nothing outside this folder is modified. The .ino was read only to learn the formats.

| Path | Content |
|---|---|
| `src/fyplog/parse.py` | line parser: ALL, CTRL, MODE, CMD,unknown, boot banner, ERR, partial lines, timestamp prefixes |
| `src/fyplog/table.py` | events -> rows (one per 5 s), CSV writers |
| `src/fyplog/checks.py`, `targets.py` | pass/fail checks for plan steps 2-6 and 8, thresholds |
| `src/fyplog/plot.py` | matplotlib PNGs: `overview.png` (T, RH, CO2, soil with target bands), `relays.png` (relay bands and mode) |
| `src/fyplog/cli.py` | `--replay FILE` (or stdin), `--out`, `--no-plots`, `--strict`, target overrides |
| `tests/` | 102 pytest tests, synthetic lines in `tests/synth.py`, fixture logs in `tests/fixtures/` |
| `tools/gen_fixtures.py` | regenerates the fixture logs and `sample/session_demo.log` (synthetic, deterministic) |
| `sample/` | demo log and its output (`sample/out/`: CSV, checks, PNGs). Synthetic data, not a real run. |
| `docs/formats.md` | exact line formats and the ambiguities found |
| `docs/checks.md` | every check and its rule |

## Use
    cd 10-data-logging
    PYTHONPATH=src .venv/bin/python -m fyplog --replay capture.txt --out out/      # file
    cat capture.txt | PYTHONPATH=src .venv/bin/python -m fyplog --out out/           # stdin
    .venv/bin/python -m pytest -q --cov=fyplog --cov-report=term-missing             # tests (pytest.ini sets the path)

Save the Arduino IDE / terminal output to a text file first (with timestamps if the tool offers them).

## Venv note
`.venv` was created with `--system-site-packages`, and a `.pth` file points at the matplotlib/pytest-cov packages of
`07-mold-detection/03-code/.venv` (read only reuse, no network). To rebuild elsewhere: `pip install -r requirements.txt`.

## Status
Tests 102 passed, coverage 98 %. Real matplotlib rendering is tested. No real board logs exist yet,
so the formats are verified against the firmware source only.

## Note on the demo (review fix M9, 2026-12-18)
`sample/out/checks.txt` is produced from an IDEALISED synthetic log made by this tool. It passes `pump.boot_pulse` although the real firmware pulses the pump at boot after every reset (risk R2, `08-control-sim`, `09-firmware-review`). A passing demo therefore says nothing about the board. A fixture built from the 08 model's R2 scenario that must FAIL that check is still to be added; the checks are unvalidated on a real capture (see `../14-review-fixes/remaining-human-items.md`).
