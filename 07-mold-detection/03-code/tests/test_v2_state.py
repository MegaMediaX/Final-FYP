import dataclasses

import numpy as np
import pytest
from PIL import Image

from molddet2 import events as ev, ingest, persist, refstore as rs
from molddet2.config import load_config
from molddet2.geometry import build_geometry, cell_sum, parse_cell_id
from molddet2.state import AlarmState, new_state, reset_cycle, wipe_white

CFG = load_config()
GEO = build_geometry(CFG)
H = 3600.0


def test_geometry_shapes():
    assert GEO.sub_shape == (30, 40) and GEO.cell_shape == (6, 8)
    assert GEO.area.shape == GEO.sub_shape and GEO.area.min() > 0
    assert cell_sum(np.ones(GEO.sub_shape), GEO.k).shape == GEO.cell_shape
    assert parse_cell_id(GEO.cell_id(2, 3)) == (2, 3)
    with pytest.raises(ValueError):
        parse_cell_id("zz")


def test_geometry_mask_rect_excludes():
    g = build_geometry(CFG.with_values({"grid.mask_rects": [[0, 0, 80, 80]]}))
    assert not g.static_valid[:5, :5].any() and g.static_valid.sum() < GEO.static_valid.sum()
    g2 = build_geometry(CFG.with_values({"grid.exclude_cells": ["r1c1"]}))
    assert g2.excluded.any()


def test_ring_append_trims_and_references():
    ring = rs.empty_ring(GEO.sub_shape)
    m = np.full((*GEO.sub_shape, 3), 0.4, np.float32)
    ok = np.ones(GEO.sub_shape, bool)
    zero = np.zeros(GEO.sub_shape, np.float32)
    row = rs.card_row(None, None, None)
    for h in range(0, 100):
        ring = rs.append(ring, h * H, m * (1 + 0.001 * h), ok, zero, zero, row, CFG)
    assert ring.t[-1] - ring.t[0] <= CFG["references.ring_h"] * H
    t = 99 * H
    assert rs.short_reference(ring, t, CFG).shape == m.shape
    ref, age = rs.rolling_reference(ring, t, CFG)
    assert 24 <= age <= 72 and ref.shape == m.shape
    assert rs.gate_reference(ring, t, CFG) is None              # no card rows -> no gate reference
    carded = rs.append(ring, t + H, m, ok, zero, zero, rs.card_row(np.array([.8, .8, .8]), 0.02, 0.01), CFG)
    carded = rs.append(carded, t + 2 * H, m, ok, zero, zero, rs.card_row(np.array([.8, .8, .8]), 0.02, 0.01), CFG)
    carded = rs.append(carded, t + 3 * H, m, ok, zero, zero, rs.card_row(np.array([.8, .8, .8]), 0.02, 0.01), CFG)
    assert set(rs.gate_reference(carded, t + 3 * H, CFG)) >= {"white", "tint", "veil"}
    assert rs.rolling_reference(rs.empty_ring(GEO.sub_shape), t, CFG) is None
    assert rs.short_reference(rs.empty_ring(GEO.sub_shape), t, CFG) is None
    assert rs.bed_median(m, ok).shape == (3,)


def test_persist_roundtrip_and_atomic(tmp_path):
    s = new_state("CAM1", GEO)
    ring = rs.append(s.ring, 5.0, np.full((*GEO.sub_shape, 3), .3, np.float32), np.ones(GEO.sub_shape, bool),
                     np.zeros(GEO.sub_shape, np.float32), np.zeros(GEO.sub_shape, np.float32),
                     rs.card_row(None, None, None), CFG)
    s = s.but(ring=ring, last_t=5.0, casing_t=2.0, alarm=AlarmState(True, "green", 1.0, True),
              table_green={3: {"state": 2, "on": [1.0], "off": 0, "since": 1.0}}, recent=[[5.0, "OK"]],
              bm_ref=np.array([.1, .2, .3]), install={"white": [1, 1, 1], "chroma": [0.1, 0.2], "ratio12": None})
    p = tmp_path / "sub" / "s.npz"
    persist.save_state(s, p)
    assert [f.name for f in p.parent.iterdir()] == ["s.npz"]          # no temp files left behind
    back = persist.load_state(p)
    for f in dataclasses.fields(s):
        a, b = getattr(s, f.name), getattr(back, f.name)
        if isinstance(a, rs.Ring):
            assert all(np.array_equal(x, y, equal_nan=True) for x, y in zip(dataclasses.astuple(a), dataclasses.astuple(b)))
        elif isinstance(a, np.ndarray):
            assert np.array_equal(a, b, equal_nan=True), f.name
        else:
            assert a == b, f.name
    assert back.table_green[3]["state"] == 2           # int keys restored


def test_persist_rejects_missing_corrupt_and_foreign(tmp_path):
    assert persist.load_state(tmp_path / "none.npz") is None
    bad = tmp_path / "bad.npz"
    bad.write_bytes(b"not an npz")
    assert persist.load_state(bad) is None
    foreign = tmp_path / "f.npz"
    np.savez(foreign, x=np.zeros(2))
    assert persist.load_state(foreign) is None


def test_persist_failure_cleans_temp(tmp_path, monkeypatch):
    s = new_state("CAM1", GEO)
    monkeypatch.setattr(persist.os, "replace", lambda *a: (_ for _ in ()).throw(OSError("disk")))
    with pytest.raises(OSError):
        persist.save_state(s, tmp_path / "s.npz")
    assert list(tmp_path.iterdir()) == []


def test_events_apply():
    s = new_state("CAM1", GEO).but(white_active=np.ones(GEO.sub_shape, bool), alarm=AlarmState(True, "white", 1.0, True),
                                   pinning_t=9.0)
    e = lambda kind, t=100.0: ingest.Event(t, "CAM1", kind, "")
    c = ev.apply_event(s, e("casing"), GEO, CFG)
    assert c.casing_t == 100.0 and c.ref_t0 == 100.0 and c.ref_delay_h == CFG["references.casing_delay_h"]
    assert not c.white_active.any() and not c.alarm.latched and c.pinning_t is None
    st = ev.apply_event(s, e("start"), GEO, CFG)
    assert st.alarm.latched and st.ref_t0 == 100.0                        # a start keeps an alarm
    assert not ev.apply_event(s, e("rebaseline"), GEO, CFG).alarm.latched
    assert ev.apply_event(s, e("ack"), GEO, CFG).ack_pending
    assert ev.apply_event(s, e("pinning"), GEO, CFG).pinning_t == 9.0      # first pinning wins
    assert ev.apply_event(new_state("CAM1", GEO), e("pinning"), GEO, CFG).pinning_t == 100.0
    h = ev.apply_event(s, e("harvest"), GEO, CFG)
    assert not h.white_active.any() and h.table_white == {}
    w = ev.apply_event(s, e("watering"), GEO, CFG)
    assert w.wet_start == 100.0 and w.wet_pre is None
    assert ev.apply_event(s, ingest.Event(1.0, "CAM1", "unknown", ""), GEO, CFG) is s


def test_apply_due_events_cursor_and_camera_filter():
    s = new_state("CAM1", GEO)
    evs = (ingest.Event(10.0, "CAM2", "casing", ""), ingest.Event(20.0, "ALL", "casing", ""),
           ingest.Event(40.0, "CAM1", "pinning", ""))
    s, cur = ev.apply_due_events(s, evs, 0, 30.0, GEO, CFG)
    assert cur == 2 and s.casing_t == 20.0 and s.pinning_t is None
    s, cur = ev.apply_due_events(s, evs, cur, 50.0, GEO, CFG)
    assert cur == 3 and s.pinning_t == 40.0


def test_reset_and_wipe_keep_install():
    s = new_state("CAM1", GEO).but(install={"white": [1, 1, 1], "chroma": [0, 0], "ratio12": None},
                                   white_active=np.ones(GEO.sub_shape, bool), last_t=3.0)
    r = reset_cycle(s, GEO)
    assert r.install == s.install and r.last_t == 3.0 and not r.white_active.any()
    assert not wipe_white(s, GEO).white_active.any()


def test_ingest_names_events_and_images(tmp_path):
    for n in ("CAM1_20260101_000000.jpg", "frame_0003.jpg", "latest_x.jpg", "junk.txt"):
        (tmp_path / n).write_bytes(b"x")
    refs = ingest.discover_frames(CFG, tmp_path)
    assert [r.path.name for r in refs] == ["CAM1_20260101_000000.jpg", "frame_0003.jpg"]
    assert refs[1].t - refs[0].t == 3 * H
    assert ingest.iso_utc(refs[0].t) == "2026-01-01T00:00:00Z"
    assert ingest.to_epoch("2026-01-01 02:00:00", "%Y-%m-%d %H:%M:%S", 2.0) == refs[0].t
    p = tmp_path / "events.csv"
    p.write_text("timestamp,camera,event,note\n2026-01-02 00:00:00,CAM1,casing,\nbad,CAM1,casing,\n"
                 "2026-01-01 00:00:00,,ack,x\n2026-01-03 00:00:00,CAM1,wat")        # last line partial -> skipped
    events = ingest.load_events(p)
    assert [e.kind for e in events] == ["ack", "casing"] and events[0].camera == "ALL"
    assert ingest.load_events(tmp_path / "none.csv") == ()
    Image.fromarray(np.zeros((480, 640, 3), np.uint8)).save(tmp_path / "ok.jpg")
    Image.fromarray(np.zeros((100, 100, 3), np.uint8)).save(tmp_path / "small.jpg")
    assert ingest.load_rgb(tmp_path / "ok.jpg", [640, 480]).shape == (480, 640, 3)
    assert ingest.load_rgb(tmp_path / "small.jpg", [640, 480]) is None
    assert ingest.load_rgb(tmp_path / "junk.txt", [640, 480]) is None
