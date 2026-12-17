"""Regression tests for code-review-v2 findings C1, C2 and High (each written to fail before its fix)."""
import json

import numpy as np
import pytest

from molddet2 import events as ev, ingest, system
from molddet2.config import load_config
from molddet2.geometry import build_geometry
from molddet2.pipeline import run_pipeline
from molddet2.state import AlarmState, new_state
from tests.v2_helpers import CARD_CFG, GREEN, WHITE, disc, run_frames, write_events, write_frames

CFG = load_config()
CARD = CFG.with_values({"card.mode": "card", "card.white_rect": CARD_CFG["card"]["white_rect"],
                        "card.black_rect": CARD_CFG["card"]["black_rect"], "grid.mask_rects": CARD_CFG["grid"]["mask_rects"]})
CARDPX = (200, 12)
ALL = np.ones((480, 640), bool)
CASING = [("2026-01-01 00:00:00", "casing")]
FRUIT = CASING + [("2026-01-01 00:00:00", "pinning")]


def _green(i):
    return () if i < 30 else [(disc(300, 200, 12 + (i - 30)), GREEN, 0.9)]


def _final(run):
    return run.results["CAM1"][-1]


def _statuses(run):
    return [r.status for r in run.results["CAM1"]]


# ---- C1: DEGRADED never hides a latched alarm ----------------------------------------------------------------------

def test_camera_status_alarm_outranks_degraded():
    a = AlarmState(True, "green", 1.0, False)
    assert system.camera_status(a, "no OK frame for 9 h", False, False) == "ALARM_GREEN"
    assert system.camera_status(AlarmState(True, "white", 1.0, True), "card", True, False) == "ALARM_WHITE"
    assert system.recommended_action("ALARM_GREEN", "clean or replace reference card") == "inspect_and_remove_patch"
    assert system.combine_status(["DEGRADED", "ALARM_WHITE", "WATCH"]) == "ALARM_WHITE"
    assert system.combine_status(["DEGRADED", "WATCH"]) == "DEGRADED"


def test_latched_alarm_survives_dark_frames_in_log_and_status_json(tmp_path):
    fr, run = run_frames(tmp_path, 75, CARD, _green, card=CARDPX, gain_fn=lambda i: 0.02 if i >= 60 else 1.0)
    assert run.results["CAM1"][59].system_status == "ALARM_GREEN"
    tail = run.results["CAM1"][66:]
    assert {r.status for r in tail} <= {"REJECT_DARK", "REJECT_DUPLICATE"}
    assert all(r.system_status == "ALARM_GREEN" and r.action == "inspect_and_remove_patch" for r in tail)
    assert tail[-1].degraded and "no OK frame" in tail[-1].message
    st = json.loads((tmp_path / "frames_out" / "status.json").read_text())
    assert st["system_status"] == "ALARM_GREEN" and st["recommended_action"] == "inspect_and_remove_patch"
    cam = st["cameras"][0]
    assert cam["degraded"] and "no OK frame" in cam["degraded_reason"] and cam["alarm"]["latched"]
    assert cam["flagged_regions"]
    last_row = (tmp_path / "frames_out" / "log" / "CAM1_frames.csv").read_text().splitlines()[-1]
    assert "ALARM_GREEN" in last_row and "no OK frame" in last_row


# ---- C2: watering suppression is bounded and never wipes history ---------------------------------------------------

def test_logged_watering_gets_pre_level_from_last_ok_frame():
    from molddet2 import refstore as rs
    geo = build_geometry(CFG)
    s = new_state("CAM1", geo)
    ok, zero = np.ones(geo.sub_shape, bool), np.zeros(geo.sub_shape, np.float32)
    m = np.full((*geo.sub_shape, 3), 0.3, np.float32)
    ring = rs.append(s.ring, 0.0, m, ok, zero, zero, rs.card_row(None, None, None), CFG)   # one frame < short_min_frames
    out = ev.apply_event(s.but(ring=ring), ingest.Event(3600.0, "CAM1", "watering", ""), geo, CFG)
    assert out.wet_pre == pytest.approx([0.3, 0.3, 0.3], rel=1e-5)


@pytest.mark.parametrize("cfg,card", [(CARD, CARDPX), (CFG, None)])
def test_logged_watering_without_visible_darkening_is_bounded(tmp_path, cfg, card):
    _, run = run_frames(tmp_path, 40, cfg, events=[("2026-01-02 02:00:00", "watering")], card=card)   # frame 26
    st = _statuses(run)
    assert st.count("SUPPRESSED_WATERING") <= 4 and st[-1] == "OK"
    assert run.states["CAM1"].reanchors == 0 and len(run.states["CAM1"].ring) >= 30
    assert "DEGRADED" not in {r.system_status for r in run.results["CAM1"]}


def test_logged_watering_with_no_prior_frames_is_bounded(tmp_path):
    _, run = run_frames(tmp_path, 25, CARD, events=[("2026-01-01 00:00:00", "watering")], card=CARDPX)
    st = _statuses(run)
    assert st.count("SUPPRESSED_WATERING") <= 4 and st[-1] == "OK" and len(run.states["CAM1"].ring) >= 15


def test_logged_watering_after_fog_gap_still_recovers(tmp_path):
    """Watering logged when the short reference has fewer than 3 frames (e.g. right after fog)."""
    gain = lambda i: 0.02 if 20 <= i < 24 else 1.0
    dark = lambda i: [(ALL, (0, 0, 0), 0.2)] if 25 <= i < 29 else ()
    _, run = run_frames(tmp_path, 50, CARD, dark, events=[("2026-01-02 01:00:00", "watering")], card=CARDPX, gain_fn=gain)
    st = _statuses(run)
    assert st[-1] == "OK" and st.count("SUPPRESSED_WATERING") <= 8
    assert len(run.states["CAM1"].ring) >= 25 and "DEGRADED" not in {r.system_status for r in run.results["CAM1"]}


def test_watering_timeout_keeps_the_ring(tmp_path):
    cfg = CARD.with_values({"watering.drop": 0.9})            # no auto onset: the period is the logged one
    dark = lambda i: [(ALL, (0, 0, 0), 0.2)] if i >= 30 else ()      # bed stays darker for good: never recovers
    _, run = run_frames(tmp_path, 70, cfg, dark, events=[("2026-01-02 06:00:00", "watering")], card=CARDPX)
    st = _statuses(run)
    assert st.count("SUPPRESSED_WATERING") >= 20 and st[-1] != "SUPPRESSED_WATERING"
    assert len(run.states["CAM1"].ring) >= 20           # old frames kept, not an empty ring


def test_four_hour_fog_run_is_not_degraded(tmp_path):
    gain = lambda i: 0.02 if 30 <= i < 35 else 1.0           # five dark/non-OK frames in a row
    _, run = run_frames(tmp_path, 45, CARD, card=CARDPX, gain_fn=gain)
    assert "DEGRADED" not in {r.system_status for r in run.results["CAM1"]}


# ---- H1: card mode is the template default; global is a loud WATCH-only fallback -----------------------------------

def test_config_template_is_card_mode():
    from molddet2.config import load_config as lc
    import pathlib
    tpl = lc(pathlib.Path(__file__).resolve().parent.parent / "configs" / "v2.yaml")
    assert tpl["card.mode"] == "card" and tpl["card.white_rect"] and tpl["card.black_rect"]


def test_global_mode_never_alarms_and_says_so(tmp_path):
    _, run = run_frames(tmp_path, 60, CFG, _green)
    last = _final(run)
    assert not any(r.flagged_regions for r in run.results["CAM1"])
    assert not any(r.system_status.startswith("ALARM") for r in run.results["CAM1"])
    assert last.system_status == "WATCH" and "GLOBAL" in last.card_status and "no card" in last.message
    cam = json.loads((tmp_path / "frames_out" / "status.json").read_text())["cameras"][0]
    assert "no card" in cam["message"] and not cam["degraded"]


def test_card_mode_green_alarm(tmp_path):
    _, run = run_frames(tmp_path, 60, CARD, _green, card=CARDPX)
    assert _final(run).system_status == "ALARM_GREEN"


# ---- H2: white without a casing event follows the WATCH-only policy ------------------------------------------------

def _white(i):
    return () if i < 40 else [(disc(300, 200, 8 + 1.5 * (i - 40)), WHITE, 0.85)]


def test_white_without_casing_event_is_watch_only(tmp_path):
    _, run = run_frames(tmp_path, 90, CARD, _white, card=CARDPX)
    last = _final(run)
    assert last.stage == "unknown" and last.system_status == "WATCH"
    assert not any(r.flagged_regions for r in run.results["CAM1"]) and "no casing event" in last.message
    _, run2 = run_frames(tmp_path, 90, CARD.with_values({"white.alarm_policy": "alarm"}), _white, events=FRUIT, card=CARDPX, name="fruit")   # legacy policy
    assert _final(run2).system_status == "ALARM_WHITE"


# ---- H5: chroma drift only checked with AE/AWB locked --------------------------------------------------------------

def test_chroma_drift_ignored_under_awb_checked_when_locked():
    from molddet2 import card as cd
    w = np.array([0.6, 0.6, 0.6])
    inst = cd.Install(w, cd.chroma(w), None)
    shifted = cd.CardReading(w * np.array([1.0, 1.08, 1.0]), np.full(3, 0.01), 0.01, 0.01, 0.02, 0.07)
    assert "chroma_drift" not in cd.health_failures(shifted, inst, CFG)
    assert "chroma_drift" in cd.health_failures(shifted, inst, CFG.with_values({"card.ae_locked": True}))


# ---- Medium / Low fixes ------------------------------------------------------------------------------------------------

def test_unreadable_state_stops_the_run_instead_of_resetting(tmp_path):
    from molddet2 import run as cli
    from molddet2.persist import StateError
    fr, _ = run_frames(tmp_path, 6, CFG)
    out = tmp_path / "frames_out"
    (out / "state" / "CAM1.npz").write_bytes(b"corrupt")
    log = (out / "log" / "CAM1_frames.csv").read_text()
    with pytest.raises(StateError):
        run_pipeline(CFG, fr, out, write_images=False)
    assert (out / "log" / "CAM1_frames.csv").read_text() == log            # logs not truncated
    assert cli.main(["--frames", str(fr), "--out", str(out), "--no-images"]) == 2
    assert cli.main(["--frames", str(fr), "--out", str(out), "--no-images", "--fresh"]) == 0


def test_exclude_cell_outside_grid_is_a_config_error():
    from molddet2.config import ConfigError
    with pytest.raises(ConfigError):
        build_geometry(CFG.with_values({"grid.exclude_cells": ["r9c9"]}))
    with pytest.raises(ConfigError):
        CFG.with_values({"region.min_points": 0})


def test_index_epoch_is_utc_regardless_of_offset(tmp_path):
    (tmp_path / "frame_0000.jpg").write_bytes(b"x")
    a = ingest.discover_frames(CFG, tmp_path)[0].t
    b = ingest.discover_frames(CFG.with_values({"input.utc_offset_hours": 2.0}), tmp_path)[0].t
    assert a == b

