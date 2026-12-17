import datetime as dt

import numpy as np
from PIL import Image

from molddet.config import load_config
from molddet.ingest import discover_frames, load_events, load_rgb

CFG = load_config(None)


def _jpg(path, size=(640, 480), val=100):
    Image.fromarray(np.full((size[1], size[0], 3), val, np.uint8)).save(path, quality=90)


def _write(tmp_path, obj):
    import json
    p = tmp_path / "cfg.json"
    p.write_text(json.dumps(obj))
    return p


def test_timestamp_convention(tmp_path):
    _jpg(tmp_path / "CAM1_20261218_093000.jpg")
    _jpg(tmp_path / "CAM2_20261218_090000.jpg")
    _jpg(tmp_path / "latest_CAM1.jpg")
    cfg2 = load_config(_write(tmp_path, {"input": {"cameras": ["CAM1", "CAM2"]}}))
    frames = discover_frames(cfg2, tmp_path)
    assert [(f.camera, f.timestamp) for f in frames] == [
        ("CAM1", dt.datetime(2026, 12, 18, 9, 30)),
        ("CAM2", dt.datetime(2026, 12, 18, 9, 0)),
    ]


def test_ordering_by_time_not_name(tmp_path):
    _jpg(tmp_path / "CAM1_20261218_100000.jpg")
    _jpg(tmp_path / "CAM1_20261217_230000.jpg")
    frames = discover_frames(CFG, tmp_path)
    assert frames[0].timestamp < frames[1].timestamp


def test_index_names_use_interval(tmp_path):
    for i in (2, 0, 1):
        _jpg(tmp_path / f"frame_{i:04d}.jpg")
    frames = discover_frames(CFG, tmp_path)
    gaps = [(b.timestamp - a.timestamp) for a, b in zip(frames, frames[1:])]
    assert gaps == [dt.timedelta(hours=1)] * 2
    assert frames[0].camera == "CAM1"


def test_mtime_fallback(tmp_path):
    p = tmp_path / "weird_name.jpg"
    _jpg(p)
    frames = discover_frames(CFG, tmp_path)
    assert len(frames) == 1
    assert abs(frames[0].timestamp.timestamp() - p.stat().st_mtime) < 1


def test_camera_filter(tmp_path):
    _jpg(tmp_path / "CAM3_20261218_090000.jpg")
    assert discover_frames(CFG, tmp_path) == ()


def test_load_rgb_ok_and_size(tmp_path):
    _jpg(tmp_path / "a.jpg")
    _jpg(tmp_path / "b.jpg", size=(320, 240))
    assert load_rgb(tmp_path / "a.jpg", (640, 480)).shape == (480, 640, 3)
    assert load_rgb(tmp_path / "b.jpg", (640, 480)) is None


def test_load_rgb_corrupt(tmp_path):
    (tmp_path / "c.jpg").write_bytes(b"not a jpeg")
    assert load_rgb(tmp_path / "c.jpg", (640, 480)) is None
    assert load_rgb(tmp_path / "missing.jpg", (640, 480)) is None


def test_events_parse(tmp_path):
    p = tmp_path / "events.csv"
    p.write_text("timestamp,camera,event,note\n"
                 "2026-12-18 09:00:00,CAM1,casing,x\n"
                 "2026-12-18 08:00:00,ALL,start,\n"
                 "2026-12-18 10:00:00,CAM1,bogus,\n")
    ev = load_events(p)
    assert [e.kind for e in ev] == ["start", "casing"]  # sorted, bogus dropped
    assert ev[0].camera == "ALL"


def test_events_missing_file(tmp_path):
    assert load_events(tmp_path / "none.csv") == ()
