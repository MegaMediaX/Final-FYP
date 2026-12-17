import json
import pathlib

import numpy as np
import pytest

from molddet2 import run as cli
from molddet2.config import load_config
from molddet2.pipeline import run_pipeline
from tests.v2_helpers import CARD_CFG, GREEN, WHITE, disc, write_events, write_frames

CFG = load_config()
CARD = CFG.with_values({"card.mode": "card", "card.white_rect": [10, 10, 50, 50], "card.black_rect": [60, 10, 100, 50],
                        "grid.mask_rects": [[0, 0, 112, 64]]})


def _green(i):
    return () if i < 30 else [(disc(300, 200, 12 + (i - 30)), GREEN, 0.9)]


def _white(i):
    return () if i < 40 else [(disc(300, 200, 8 + 1.5 * (i - 40)), WHITE, 0.85)]


def _run(tmp_path, n, patch=None, events=(), cfg=CFG, **kw):
    fr = tmp_path / "frames"
    write_frames(fr, n, patch, **{k: kw.pop(k) for k in ("gain_fn", "card") if k in kw})
    if events:
        write_events(fr, list(events))
    return fr, run_pipeline(cfg, fr, tmp_path / "out", write_images=False, **kw)


def _final(run):
    return run.results["CAM1"][-1]


def test_clean_bed_never_alarms(tmp_path):
    _, run = _run(tmp_path, 60, events=[("2026-01-01 00:00:00", "casing"), ("2026-01-01 00:00:00", "pinning")])
    assert {r.system_status for r in run.results["CAM1"]} <= {"OK", "BASELINE_BUILDING"}
    assert not any(r.flagged_regions for r in run.results["CAM1"])


def test_green_patch_raises_green_alarm_and_latches_until_ack(tmp_path):
    fr, run = _run(tmp_path, 60, _green, cfg=CARD, card=(200, 12))
    last = _final(run)
    assert last.system_status == "ALARM_GREEN" and last.action == "inspect_and_remove_patch"
    assert last.flag_green.any() and not last.flag_white.any()
    # patch removed, 20 clean frames: without an ack the alarm stays latched; with an ack (event) it clears
    write_frames(fr, 20, start=60, card=(200, 12))
    (tmp_path / "noack").mkdir()
    for p in fr.glob("CAM1_*.jpg"):
        (tmp_path / "noack" / p.name).write_bytes(p.read_bytes())
    held = run_pipeline(CARD, tmp_path / "noack", tmp_path / "out_noack", write_images=False)
    assert _final(held).alarm.latched and _final(held).system_status == "ALARM_GREEN"
    write_events(fr, [("2026-01-03 14:00:00", "ack")])          # frame 62
    acked = run_pipeline(CARD, fr, tmp_path / "out", write_images=False)
    assert len(acked.results["CAM1"]) == 20
    after = _final(acked)
    assert not after.alarm.latched and after.system_status != "ALARM_GREEN" and not after.flagged_regions


def test_growing_white_in_fruiting_alarms_but_in_case_run_only_watches(tmp_path):
    _, run = _run(tmp_path, 90, _white, events=[("2026-01-01 00:00:00", "casing"), ("2026-01-01 00:00:00", "pinning")],
                  cfg=CARD.with_values({"white.alarm_policy": "alarm"}), card=(200, 12))      # legacy policy; default is watch_only (v2.1)
    assert _final(run).system_status == "ALARM_WHITE"
    case = tmp_path / "case"
    case.mkdir()
    _, run2 = _run(case, 90, _white, events=[("2026-01-01 00:00:00", "casing")], cfg=CARD, card=(200, 12))
    assert _final(run2).system_status == "WATCH" and not _final(run2).flagged_regions


def test_restart_gives_same_result_as_uninterrupted(tmp_path):
    ev = [("2026-01-01 00:00:00", "casing"), ("2026-01-01 00:00:00", "pinning")]
    fr = tmp_path / "frames"
    write_frames(fr, 70, _green)
    write_events(fr, ev)
    whole = run_pipeline(CFG, fr, tmp_path / "whole", write_images=False)
    half = tmp_path / "half"
    (tmp_path / "part").mkdir()
    for p in sorted(fr.glob("CAM1_*.jpg"))[:35]:
        (tmp_path / "part" / p.name).write_bytes(p.read_bytes())
    (tmp_path / "part" / "events.csv").write_text((fr / "events.csv").read_text())
    run_pipeline(CFG, tmp_path / "part", half, write_images=False)
    resumed = run_pipeline(CFG, fr, half, write_images=False)           # picks up from the saved state
    assert len(resumed.results["CAM1"]) == 35
    a, b = whole.results["CAM1"][-1], resumed.results["CAM1"][-1]
    assert (a.status, a.system_status, len(a.regions)) == (b.status, b.system_status, len(b.regions))
    assert [r.area for r in a.regions] == pytest.approx([r.area for r in b.regions])
    log = (half / "log" / "CAM1_frames.csv").read_text().strip().splitlines()
    assert len(log) == 1 + 70                                          # appended, no duplicate rows, one header
    # --fresh starts over
    fresh = run_pipeline(CFG, fr, half, write_images=False, fresh=True)
    assert len(fresh.results["CAM1"]) == 70


def test_outputs_status_json_and_images(tmp_path):
    fr = tmp_path / "frames"
    write_frames(fr, 40, _green, card=(200, 12))
    out = tmp_path / "out"
    run_pipeline(CARD, fr, out, write_images=True)
    st = json.loads((out / "status.json").read_text())
    assert st["schema_version"] == 2 and st["system_status"] == "ALARM_GREEN" and st["recommended_action"]
    cam = st["cameras"][0]
    assert cam["alarm"]["latched"] and cam["flagged_regions"] and cam["flagged_regions"][0]["cells"]
    assert (out / "annotated" / "CAM1_latest_annot.jpg").is_file()
    assert len(list((out / "annotated").glob("CAM1_2026*_annot.jpg"))) == 40
    for kind in ("frames", "cells", "regions"):
        assert (out / "log" / f"CAM1_{kind}.csv").is_file()
    assert (out / "state" / "CAM1.npz").is_file()
    rows = (out / "log" / "CAM1_regions.csv").read_text().splitlines()
    assert rows[0].startswith("timestamp,camera,region_id") and len(rows) > 1


def test_bad_frames_are_rejected_not_crashed(tmp_path):
    fr = tmp_path / "frames"
    write_frames(fr, 12)
    files = sorted(fr.glob("CAM1_*.jpg"))
    files[3].write_bytes(b"corrupt")
    write_frames(tmp_path / "dark", 1, gain_fn=lambda i: 0.02)
    dark = next((tmp_path / "dark").glob("*.jpg"))
    (fr / "CAM1_20260101_053000.jpg").write_bytes(dark.read_bytes())
    run = run_pipeline(CFG, fr, tmp_path / "out", write_images=False)
    st = [r.status for r in run.results["CAM1"]]
    assert "REJECT_CORRUPT" in st and "REJECT_DARK" in st and st.count("OK") >= 9
    assert (tmp_path / "out" / "status.json").is_file()


def test_duplicate_frame_rejected(tmp_path):
    fr = tmp_path / "frames"
    write_frames(fr, 3)
    (fr / "CAM1_20260101_023000.jpg").write_bytes((fr / "CAM1_20260101_020000.jpg").read_bytes())
    run = run_pipeline(CFG, fr, tmp_path / "out", write_images=False)
    assert "REJECT_DUPLICATE" in [r.status for r in run.results["CAM1"]]


ALL = np.ones((480, 640), bool)


def _darken(alpha_fn):
    """Bed-only darkening (the card keeps its own level, as in a real chamber)."""
    return lambda i: [(ALL, (0, 0, 0), alpha_fn(i))] if alpha_fn(i) else ()


def test_global_event_and_reanchor(tmp_path):
    cfg = CARD.with_values({"watering.drop": 0.9})        # keep the watering gate out of this scenario
    _, run = _run(tmp_path, 45, _darken(lambda i: 0.0 if i < 30 else 0.22), cfg=cfg, card=(200, 12))
    st = [r.status for r in run.results["CAM1"]]
    assert "GLOBAL_EVENT" in st and any(r.reanchored for r in run.results["CAM1"]) and _final(run).status == "OK"


def test_watering_is_suppressed_then_recovers(tmp_path):
    _, run = _run(tmp_path, 50, _darken(lambda i: 0.2 if 30 <= i < 34 else 0.0), cfg=CARD, card=(200, 12))
    st = [r.status for r in run.results["CAM1"]]
    assert "SUPPRESSED_WATERING" in st and st[-1] == "OK"
    assert not any(r.flagged_regions for r in run.results["CAM1"])


def test_logged_watering_in_global_mode_ends_when_bed_is_back(tmp_path):
    _, run = _run(tmp_path, 20, events=[("2026-01-01 10:00:00", "watering")])
    st = [r.status for r in run.results["CAM1"]]
    assert st.count("SUPPRESSED_WATERING") <= 4 and st[-1] == "OK"       # bounded by watering.confirm_frames


def test_out_of_order_frame_ignored(tmp_path):
    fr = tmp_path / "frames"
    write_frames(fr, 6)
    out = tmp_path / "out"
    run_pipeline(CFG, fr, out, write_images=False)
    write_frames(fr, 1, start=-1)                      # a frame older than the saved state
    again = run_pipeline(CFG, fr, out, write_images=False)
    assert again.results["CAM1"] == ()


def test_card_mode_normalises_and_flags_bad_card(tmp_path):
    cfg = load_config(overrides=None).with_values({"card.mode": "card", "card.white_rect": [10, 10, 50, 50],
                                                   "card.black_rect": [60, 10, 100, 50],
                                                   "grid.mask_rects": [[0, 0, 112, 64]]})
    fr = tmp_path / "frames"
    write_frames(fr, 30, card=(200, 12))
    run = run_pipeline(cfg, fr, tmp_path / "out", write_images=False)
    last = _final(run)
    assert last.status == "OK" and last.card_status.startswith("OK") and last.white is not None
    # card gets dirty: patch becomes non-uniform -> health failure, fallback, DEGRADED after card.degraded_hours
    fr2 = tmp_path / "frames2"
    write_frames(fr2, 80, card=(200, 12))
    for p in sorted(fr2.glob("*.jpg"))[30:]:
        from PIL import Image
        a = np.array(Image.open(p))
        a[10:50, 10:30] = 60
        Image.fromarray(a).save(p, quality=95)
    run2 = run_pipeline(cfg, fr2, tmp_path / "out2", write_images=False)
    assert "FAIL" in run2.results["CAM1"][40].card_status
    assert _final(run2).system_status == "DEGRADED" and "card" in _final(run2).message


def test_cli(tmp_path, capsys):
    fr = tmp_path / "frames"
    write_frames(fr, 8)
    cfgp = tmp_path / "c.yaml"
    cfgp.write_text("white:\n  k_w: 5\n")
    assert cli.main(["--config", str(cfgp), "--frames", str(fr), "--out", str(tmp_path / "o"), "--no-images"]) == 0
    assert "CAM1: 8 new frames" in capsys.readouterr().out
    assert cli.main(["--frames", str(fr), "--out", str(tmp_path / "o"), "--no-images"]) == 0     # resume: 0 new
    assert cli.main(["--config", str(tmp_path / "missing.yaml"), "--frames", str(fr), "--out", str(tmp_path / "o")]) == 2
    assert cli.main(["--frames", str(tmp_path / "nodir"), "--out", str(tmp_path / "o")]) == 2
    empty = tmp_path / "empty"
    empty.mkdir()
    assert cli.main(["--frames", str(empty), "--out", str(tmp_path / "o3")]) == 0
    assert json.loads((tmp_path / "o3" / "status.json").read_text())["cameras"] == []
