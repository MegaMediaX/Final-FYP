# molddet2 (laptop-side mold detector)

Time-series detector: `python -m molddet2.run --frames DIR --out DIR [--config YAML]`

Photo check (ONE photo, never an alarm; answers NORMAL / SUSPECT / CANNOT_JUDGE and draws the suspect regions):
`python -m molddet2.photocheck PHOTO.jpg [PHOTO2.jpg ...] --out OUTDIR` (from this folder, venv python; add `--json` for machine output, `--config configs/photocheck-v1.yaml` for the frozen thresholds).
Thresholds are guesses for the real chamber camera; see `../05-reports/photo-check-report.md`.

Tests: `.venv/bin/python -m pytest tests -q`
