import csv
import datetime as dt
import json
import os

import numpy as np
from PIL import Image

from molddet.annotate import annotate, save_annotated
from molddet.config import load_config
from molddet.detector import process_frame
from molddet.grid import build_grid
from molddet.outputs import (CELL_COLUMNS, FRAME_COLUMNS, atomic_write_text, build_status, cell_rows,
                             frame_row, write_csv_header, append_csv)
from molddet.state import new_state

CFG = load_config(None)
T0 = dt.datetime(2026, 12, 18, 9)


def _run_some(n=9):
    state = new_state("CAM1", build_grid(CFG))
    rng = np.random.default_rng(0)
    out = []
    for i in range(n):
        img = np.clip(np.array([120, 80, 50]) + rng.normal(0, 2, (480, 640, 3)), 1, 240).astype(np.uint8)
        state, res = process_frame(state, CFG, img, T0 + dt.timedelta(hours=i), f"CAM1_{i}.jpg")
        out.append((state, res, img))
    return out


def test_columns_match_design():
    assert FRAME_COLUMNS[:4] == ["timestamp", "file", "camera", "frame_status"]
    assert "alarm_latched" in FRAME_COLUMNS and "n_cells_white" in FRAME_COLUMNS
    assert CELL_COLUMNS[:5] == ["timestamp", "camera", "cell_id", "row", "col"]
    assert CELL_COLUMNS[-3:] == ["count_on", "count_off", "label"] or CELL_COLUMNS[-1] == "label"
    assert len(CELL_COLUMNS) == 24 and len(FRAME_COLUMNS) == 22


def test_frame_and_cell_rows():
    runs = _run_some()
    state, res, _ = runs[-1]
    row = frame_row(res)
    assert set(row) == set(FRAME_COLUMNS)
    assert row["frame_status"] == "OK" and row["camera"] == "CAM1"
    assert row["timestamp"] == res.timestamp.isoformat()
    rows = cell_rows(res, state.grid)
    assert len(rows) == 48 and rows[0]["cell_id"] == "r0c0" and rows[-1]["cell_id"] == "r5c7"
    assert set(rows[0]) == set(CELL_COLUMNS)
    assert cell_rows(runs[0][1], state.grid) == []     # baseline frame has no cell rows


def test_csv_blank_for_nan_and_header(tmp_path):
    p = tmp_path / "x.csv"
    write_csv_header(p, ["a", "b"])
    append_csv(p, ["a", "b"], [{"a": float("nan"), "b": 0.123456789}, {"a": None, "b": True}])
    rows = list(csv.reader(p.open()))
    assert rows[0] == ["a", "b"] and rows[1] == ["", "0.123457"] and rows[2] == ["", "1"]


def test_atomic_write(tmp_path):
    p = tmp_path / "s.json"
    atomic_write_text(p, '{"a": 1}')
    assert json.loads(p.read_text()) == {"a": 1}
    assert [f.name for f in tmp_path.iterdir()] == ["s.json"]


def test_status_schema():
    runs = _run_some()
    state, res, _ = runs[-1]
    st = build_status({"CAM1": (state, res, res)}, CFG, T0)
    assert st["schema_version"] == 1 and st["system_status"] == "OK"
    assert st["recommended_action"] == "none"
    cam = st["cameras"][0]
    for key in ("camera", "status", "last_frame", "last_ok_frame", "hours_since_ok", "baseline",
                "days_since_casing", "alarm", "flagged_cells", "watch_cells", "frame_counts_24h"):
        assert key in cam
    assert cam["frame_counts_24h"]["ok"] == 3
    json.dumps(st)


def test_annotate_size_and_save(tmp_path):
    state, res, img = _run_some()[-1]
    im = annotate(img, state, res, CFG)
    assert im.size == (640, 520)
    save_annotated(im, tmp_path, "CAM1", res.timestamp)
    names = sorted(os.listdir(tmp_path))
    assert names == ["CAM1_20261218_170000_annot.jpg", "CAM1_latest_annot.jpg"]
    assert Image.open(tmp_path / names[0]).size == (640, 520)
