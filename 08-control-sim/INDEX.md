# 08-control-sim: behaviour model of automatic_control_code.ino (WP1)

Python model of Ameer's control firmware, written from a read of the .ino text. The .ino is not compiled, uploaded or run. No serial port or board is touched. No network.

## Layout
- `src/control_sim/` model: `firmware.py` (control, parser, setup/loop), `sensors.py` (DS18B20, DHT22, soil, CO2), `env.py` (simulated sensor inputs), `board.py` (clock, pin log, reset), `cstr.py` (strcmp/atoi/toupper semantics)
- `tests/` pytest suite. `test_risk_*.py` are the four review risks; `test_thresholds.py`, `test_manual_commands.py`, `test_sensor_modules.py` are normal-operation checks
- `docs/findings.md` each risk with evidence (.ino lines) and plain-language impact
- `docs/traceability.md` rule to .ino line table (independent second read done, see `docs/opus-fidelity-check.md`)
- `tools/linecov.py` stdlib line-coverage runner (coverage.py is not installed)
- `.venv/` virtualenv (`--system-site-packages`, pytest from the system)

## Run
```
cd 08-control-sim
.venv/bin/python -I -m pytest -q
.venv/bin/python -I tools/linecov.py
```

## Status
85 tests pass, line coverage 99.8 %. All four reviewed risks reproduced. See `docs/findings.md`.
