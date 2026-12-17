# 11-wifi-design (WP5: Wi-Fi reporting design, schema and mock)

RECOMMENDATION for Ameer, who owns the firmware. No firmware code, nothing compiled or uploaded, no serial port
opened, no outbound network. The mock binds 127.0.0.1 only. Inputs were read only; nothing outside this folder was
changed (the 10-data-logging parser is imported read-only, with bytecode writing off).

| Path | Content |
|---|---|
| `spec.md` | the design: STA + AP fallback, read-only `GET /` and `GET /status`, no remote control, memory/timing impact, security, failure modes, serial -> JSON mapping, review checklist, bench tests T1-T6 for Ameer |
| `opus-review.md` | independent review (Opus, 2026-12-18) plus the "review fixes applied" table at the end |
| `open-questions.md` | 13 questions for Ameer |
| `status.schema.json` | JSON Schema (2020-12), id `fyp-sensor-status/1` |
| `examples/*.json` | 7 payloads from WP1 states (normal, S1 MANUAL + ERR, S4 CO2 ERR, boot after brown-out, stale, no snapshot, pump lockout after PANIC) |
| `mock/wifimock/` | stdlib-only mock: `status.py` (row -> JSON), `serialmap.py` (JSON -> ALL/CTRL), `feeds.py` (replay via fyplog, synthetic), `server.py` (HTTP, loopback only), `cli.py`, `examples.py` |
| `tools/gen_examples.py` | regenerates `examples/` |
| `tests/` | 127 pytest tests (schema, examples, mapping, round trip, feeds, server, CLI) |

## Use (from this folder)
    PYTHONPATH=mock .venv/bin/python -m wifimock serve --replay ../10-data-logging/sample/session_demo.log --speed 10
    PYTHONPATH=mock .venv/bin/python -m wifimock serve --synthetic          # then open http://127.0.0.1:8765/
    PYTHONPATH=mock .venv/bin/python -m wifimock dump --synthetic           # one JSON to stdout
    PYTHONPATH=mock .venv/bin/python -m wifimock poll --url http://127.0.0.1:8765/status > cap.txt
        # cap.txt holds ALL/CTRL lines; feed it to 10-data-logging: python -m fyplog --replay cap.txt --out out/
    .venv/bin/python -m pytest -q --cov=wifimock --cov-report=term-missing

## Venv
`.venv` uses `--system-site-packages` (jsonschema, pytest) plus a `.pth` pointing at
`07-mold-detection/03-code/.venv` site-packages for pytest-cov (read-only reuse, no downloads). The mock itself needs
only the Python standard library; jsonschema is used by the tests only.

## Status (2026-12-18)
127 tests pass, coverage 99 % (review fixes H1, H2, M1-M5 applied, see opus-review.md). On 2026-12-17: 99 tests. Manual check done: served the 10-data-logging demo log, polled it, piped the lines into
fyplog (rows parsed, checks ran), `POST /status` gave 405. Board-side numbers in spec.md section 5 are estimates.
