import csv
import json
import subprocess
import sys
import pathlib

import numpy as np
from PIL import Image

from molddet.config import load_config
from molddet.pipeline import run_pipeline
from molddet.run import main

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _frames(d, n=10, patch_from=None):
    rng = np.random.default_rng(1)
    for i in range(n):
        img = np.array([120.0, 80.0, 50.0]) + rng.normal(0, 2, (480, 640, 3))
        if patch_from is not None and i >= patch_from:
            a = min(1.0, 0.3 * (i - patch_from + 1))
            img[2:42, 2:42] = (1 - a) * img[2:42, 2:42] + a * np.array([235, 230, 220])
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(d / f"CAM1_20261218_{i:02d}0000.jpg", quality=92)


def test_pipeline_writes_all_outputs(tmp_path):
    fr, out = tmp_path / "f", tmp_path / "o"
    fr.mkdir()
    _frames(fr, 10)
    run = run_pipeline(load_config(None), fr, out)
    assert len(run.results["CAM1"]) == 10
    assert (out / "log" / "CAM1_frames.csv").is_file()
    assert (out / "log" / "CAM1_cells.csv").is_file()
    assert (out / "status.json").is_file()
    assert (out / "annotated" / "CAM1_latest_annot.jpg").is_file()
    frames = list(csv.DictReader((out / "log" / "CAM1_frames.csv").open()))
    assert len(frames) == 10 and frames[0]["frame_status"] == "BASELINE_BUILDING"
    cells = list(csv.DictReader((out / "log" / "CAM1_cells.csv").open()))
    assert len(cells) == 48 * 4   # frames 6..9 are OK


def test_pipeline_does_not_modify_inputs(tmp_path):
    fr = tmp_path / "f"
    fr.mkdir()
    _frames(fr, 7)
    before = {p.name: p.stat().st_mtime_ns for p in fr.iterdir()}
    run_pipeline(load_config(None), fr, tmp_path / "o")
    assert {p.name: p.stat().st_mtime_ns for p in fr.iterdir()} == before


def test_corrupt_file_is_logged_not_fatal(tmp_path):
    fr = tmp_path / "f"
    fr.mkdir()
    _frames(fr, 8)
    (fr / "CAM1_20261218_075500.jpg").write_bytes(b"garbage")
    run = run_pipeline(load_config(None), fr, tmp_path / "o")
    statuses = [r.status for r in run.results["CAM1"]]
    assert "REJECT_CORRUPT" in statuses and len(statuses) == 9


def test_cli_main_and_exit_codes(tmp_path, capsys):
    fr, out = tmp_path / "f", tmp_path / "o"
    fr.mkdir()
    _frames(fr, 8)
    cfgp = tmp_path / "cfg.yaml"
    cfgp.write_text("alarm:\n  stale_hours: 5\n")
    assert main(["--config", str(cfgp), "--frames", str(fr), "--out", str(out)]) == 0
    assert json.loads((out / "status.json").read_text())["system_status"] == "OK"
    assert main(["--config", str(tmp_path / "missing.yaml"), "--frames", str(fr), "--out", str(out)]) == 2
    assert "not found" in capsys.readouterr().err
    assert main(["--config", str(cfgp), "--frames", str(tmp_path / "nodir"), "--out", str(out)]) == 2


def test_cli_module_invocation(tmp_path):
    fr, out = tmp_path / "f", tmp_path / "o"
    fr.mkdir()
    _frames(fr, 7)
    r = subprocess.run([sys.executable, "-m", "molddet.run", "--config", str(ROOT / "configs" / "default.yaml"),
                        "--frames", str(fr), "--out", str(out)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (out / "status.json").is_file()


def test_events_file_is_used(tmp_path):
    fr = tmp_path / "f"
    fr.mkdir()
    _frames(fr, 14)
    (fr / "events.csv").write_text("timestamp,camera,event,note\n2026-12-18 09:00:00,CAM1,casing,\n")
    run = run_pipeline(load_config(None), fr, tmp_path / "o")
    res = run.results["CAM1"]
    assert res[8].status == "OK" or res[8].status == "BASELINE_BUILDING"
    assert res[9].days_since_casing is not None and abs(res[9].days_since_casing - 0) < 1.0
    assert res[7].days_since_casing is None
