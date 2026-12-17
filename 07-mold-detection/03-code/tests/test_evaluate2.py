"""evaluate2: exact intervals, alarm episodes, per-event metrics and the tune/test report (fake engine outputs)."""
import csv
import datetime as dt
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import evaluate2 as ev2  # noqa: E402


# ---- exact statistics ------------------------------------------------------------------------------------
def test_clopper_pearson_one_sided_lower_matches_design_table():
    assert ev2.cp_lower(5, 5) == pytest.approx(0.05 ** (1 / 5), abs=1e-6)
    assert round(ev2.cp_lower(5, 5), 2) == 0.55
    assert round(ev2.cp_lower(8, 10), 2) == 0.49
    assert round(ev2.cp_lower(10, 10), 2) == 0.74
    assert round(ev2.cp_lower(20, 20), 2) == 0.86
    assert ev2.cp_lower(0, 7) == 0.0


def test_clopper_pearson_two_sided_known_values():
    lo, hi = ev2.cp_interval(3, 10)
    assert lo == pytest.approx(0.0667, abs=1e-3) and hi == pytest.approx(0.6525, abs=1e-3)
    assert ev2.cp_interval(0, 5)[0] == 0.0 and ev2.cp_interval(5, 5)[1] == 1.0
    assert ev2.cp_interval(0, 5)[1] == pytest.approx(1 - 0.025 ** (1 / 5), abs=1e-6)


def test_poisson_upper_matches_design_table():
    assert ev2.poisson_upper(0) == pytest.approx(2.9957, abs=1e-3)
    assert ev2.poisson_upper(1) == pytest.approx(4.7439, abs=1e-3)
    lo, hi = ev2.poisson_interval(2)
    assert lo == pytest.approx(0.2422, abs=1e-3) and hi == pytest.approx(7.2247, abs=1e-3)


def test_false_alarm_rate_bounds():
    r = ev2.false_alarm_rate(0, 17 * 24 / 168)
    assert r["per_week"] == 0 and r["upper95_per_week"] == pytest.approx(2.9957 / 2.4286, abs=1e-3)


def test_rate_validates_inputs():
    with pytest.raises(ValueError):
        ev2.cp_interval(6, 5)
    with pytest.raises(ValueError):
        ev2.false_alarm_rate(1, 0)


# ---- parsing run outputs ---------------------------------------------------------------------------------
T0 = dt.datetime(2026, 3, 1)


def fake_run(run_dir, camera, files, statuses):
    """Write a molddet-style frame log. statuses: list of system_status per frame."""
    d = os.path.join(run_dir, "log")
    os.makedirs(d)
    with open(os.path.join(d, f"{camera}_frames.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["timestamp", "file", "camera", "frame_status", "system_status", "alarm_latched"])
        for i, (f, s) in enumerate(zip(files, statuses)):
            w.writerow([(T0 + dt.timedelta(hours=i)).isoformat(), f, camera, "OK", s, int(s.startswith("ALARM"))])


def test_alarm_episodes_are_rising_edges():
    st = ["OK", "ALARM_GREEN", "ALARM_GREEN", "WATCH", "ALARM_WHITE", "OK", "ALARM_WHITE"]
    rows = [{"timestamp": T0 + dt.timedelta(hours=i), "file": f"f{i}", "system_status": s} for i, s in enumerate(st)]
    assert [e["index"] for e in ev2.alarm_episodes(rows)] == [1, 4, 6]
    assert ev2.alarm_episodes(rows)[0]["status"] == "ALARM_GREEN"


def _gt(n=40, start=10, onset600=14, etype="green", nomold=False):
    files = [f"CAM1_{i}.jpg" for i in range(n)]
    gt = {"version": 2, "no_mold": nomold, "cadence_h": 1.0, "n_frames": n,
          "frames": [{"frame": i, "file": f} for i, f in enumerate(files)], "events": []}
    if not nomold:
        gt["events"] = [{"type": etype, "start": start, "substrate": "green_peat", "speed_mm_day": 3,
                         "position": "edge", "onset_frame": {"300": 11, "600": onset600, "1200": 30}}]
    return gt, files


def test_event_outcome_detection_delay_and_early_alarm(tmp_path):
    gt, files = _gt()
    st = ["OK"] * 20 + ["ALARM_GREEN"] * 20
    fake_run(str(tmp_path / "r"), "CAM1", files, st)
    rows = ev2.load_frame_log(str(tmp_path / "r"), "CAM1")
    out = ev2.score_sequence(gt, rows, a_min=600)
    e = out["events"][0]
    assert e["detected"] and e["delay_h"] == pytest.approx(6.0)        # alarm frame 20 - onset frame 14
    assert out["false_alarm_episodes"] == 0


def test_alarm_before_event_start_is_a_false_alarm_not_a_detection(tmp_path):
    gt, files = _gt()
    st = ["OK"] * 5 + ["ALARM_WHITE"] * 3 + ["OK"] * 12 + ["ALARM_GREEN"] * 20
    fake_run(str(tmp_path / "r"), "CAM1", files, st)
    out = ev2.score_sequence(gt, ev2.load_frame_log(str(tmp_path / "r"), "CAM1"), a_min=600)
    assert out["false_alarm_episodes"] == 1
    assert out["events"][0]["detected"] and out["events"][0]["delay_h"] == pytest.approx(6.0)


def test_missed_event_and_nomold_false_alarms(tmp_path):
    gt, files = _gt()
    fake_run(str(tmp_path / "a"), "CAM1", files, ["OK"] * 40)
    out = ev2.score_sequence(gt, ev2.load_frame_log(str(tmp_path / "a"), "CAM1"))
    assert out["events"][0]["detected"] is False and out["events"][0]["delay_h"] is None
    gt0, files0 = _gt(nomold=True)
    fake_run(str(tmp_path / "b"), "CAM1", files0, ["OK"] * 10 + ["ALARM_WHITE"] * 3 + ["OK"] * 3 + ["ALARM_GREEN"] * 24)
    out0 = ev2.score_sequence(gt0, ev2.load_frame_log(str(tmp_path / "b"), "CAM1"))
    assert out0["false_alarm_episodes"] == 2 and out0["camera_weeks"] == pytest.approx(40 / 168)


def test_unreached_amin_is_not_evaluable(tmp_path):
    gt, files = _gt(onset600=None)
    gt["events"][0]["onset_frame"]["600"] = None
    fake_run(str(tmp_path / "r"), "CAM1", files, ["OK"] * 40)
    out = ev2.score_sequence(gt, ev2.load_frame_log(str(tmp_path / "r"), "CAM1"), a_min=600)
    assert out["events"][0]["evaluable"] is False


def test_multi_event_requires_matching_alarm_type(tmp_path):
    gt, files = _gt(n=60)
    gt["events"] = [{"type": "green", "start": 5, "onset_frame": {"600": 6}},
                    {"type": "cobweb", "start": 30, "onset_frame": {"600": 31}}]
    st = ["OK"] * 8 + ["ALARM_GREEN"] * 52
    fake_run(str(tmp_path / "r"), "CAM1", files, st)
    out = ev2.score_sequence(gt, ev2.load_frame_log(str(tmp_path / "r"), "CAM1"))
    assert [e["detected"] for e in out["events"]] == [True, False]


# ---- aggregation / report --------------------------------------------------------------------------------
def _ev(sub, speed, pos, detected, delay=None):
    return {"substrate": sub, "speed_mm_day": speed, "position": pos, "detected": detected, "delay_h": delay,
            "evaluable": True}


def test_summarise_groups_with_cp_intervals_and_delay_stats():
    evs = [_ev("cobweb", 10, "centre", True, 30.0), _ev("cobweb", 10, "edge", True, 40.0),
           _ev("cobweb", 10, "corner", False), _ev("cobweb", 1, "centre", False)]
    s = ev2.summarise_events(evs)
    g = s["by_group"]["cobweb|10"]
    assert g["k"] == 2 and g["n"] == 3 and g["rate"] == pytest.approx(2 / 3)
    assert g["ci"][0] < 2 / 3 < g["ci"][1]
    assert g["delay"]["median"] == pytest.approx(35.0) and g["delay"]["n"] == 2
    assert s["overall"]["k"] == 2 and s["overall"]["n"] == 4
    assert s["by_position"]["edge"]["k"] == 1
    assert s["position_spread_h"]["cobweb|10"] == pytest.approx(10.0)


def test_summarise_empty():
    assert ev2.summarise_events([])["overall"]["n"] == 0


def test_cameras_reported_separately_with_roles(tmp_path):
    res = {"CAM1": {"nomold": [{"false_alarm_episodes": 1, "camera_weeks": 2.4286}], "events": [_ev("cobweb", 3, "edge", True, 5.0)]},
           "CAM2": {"nomold": [{"false_alarm_episodes": 0, "camera_weeks": 2.4286}], "events": [_ev("cobweb", 3, "edge", False)]}}
    cfg = tmp_path / "c.yaml"
    cfg.write_text("a: 1\n")
    md = ev2.render_report(res, engine="molddet2", cfg_path=str(cfg), a_min=600, roles={"CAM1": "tune", "CAM2": "test"})
    assert "CAM1 (tune)" in md and "CAM2 (test)" in md
    assert hashlib.sha256(cfg.read_bytes()).hexdigest() in md
    assert "Do not pool" in md or "not pooled" in md


def test_frozen_hash_guard(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("a: 1\n")
    ev2.check_frozen(str(cfg), hashlib.sha256(cfg.read_bytes()).hexdigest())
    with pytest.raises(SystemExit):
        ev2.check_frozen(str(cfg), "0" * 64)


def test_engine_missing_gives_clear_error(monkeypatch):
    monkeypatch.setattr(ev2, "_engine_available", lambda e: False)
    with pytest.raises(SystemExit) as ei:
        ev2.require_engine("molddet2")
    assert "molddet2" in str(ei.value)


def test_end_to_end_reuse_on_generated_data(tmp_path):
    """Generate two tiny sequences, fabricate engine outputs, run main(--reuse)."""
    from synth.generate_v2 import generate_v2
    data, runs = tmp_path / "data", tmp_path / "runs"
    for cam in ("CAM1", "CAM2"):
        for s in ("nomold_17d", "mold_green_peat_10mm_centre"):
            generate_v2(s, str(data / cam / s), cam, 0, n_frames=40)
            gt = json.load(open(data / cam / s / "ground_truth.json"))
            files = [f["file"] for f in gt["frames"]]
            st = ["OK"] * 40 if s == "nomold_17d" else ["OK"] * 30 + ["ALARM_GREEN"] * 10
            fake_run(str(runs / cam / s), cam, files, st)
    rep = tmp_path / "rep.md"
    rc = ev2.main(["--data", str(data), "--runs", str(runs), "--reuse", "--report", str(rep), "--no-v1-compare",
                   "--json", str(tmp_path / "r.json")])
    assert rc == 0
    md = rep.read_text()
    assert "CAM1 (tune)" in md and "CAM2 (test)" in md
    j = json.load(open(tmp_path / "r.json"))
    assert j["cameras"]["CAM1"]["events"][0]["detected"] is True


def test_v1_vs_v2_comparison_reuse(tmp_path):
    from synth.generate import generate
    v1d, runs = tmp_path / "v1", tmp_path / "runs"
    for s in ("clean_baseline", "green_fast"):
        gt = generate(s, str(v1d / s), seed=0, n_frames=30)
        files = [f["file"] for f in gt["frames"]]
        start = gt["events"][0]["start"] if gt["events"] else None
        v1_st = ["OK"] * 30 if start is None else ["OK"] * (start + 10) + ["ALARM_GREEN"] * (30 - start - 10)
        v2_st = ["OK"] * 5 + ["ALARM_WHITE"] * 25 if start is None else ["OK"] * (start + 4) + ["ALARM_GREEN"] * (30 - start - 4)
        fake_run(str(runs / "v1-vs-v2" / "molddet" / s), "CAM1", files, v1_st)
        fake_run(str(runs / "v1-vs-v2" / "molddet2" / s), "CAM1", files, v2_st)
    cmp_ = ev2.compare_v1_v2(v1d, runs, None, None, reuse=True, extra2=[])
    assert set(cmp_) == {"clean_baseline", "green_fast"}
    assert cmp_["clean_baseline"]["molddet"]["false_alarm_episodes"] == 0
    assert cmp_["clean_baseline"]["molddet2"]["false_alarm_episodes"] == 1
    d1 = cmp_["green_fast"]["molddet"]["events"][0]["delay_h"]
    d2 = cmp_["green_fast"]["molddet2"]["events"][0]["delay_h"]
    assert d1 == pytest.approx(10.0) and d2 == pytest.approx(4.0)
    md = ev2.render_report({"CAM1": {"nomold": [], "events": []}}, "molddet2", None, 600, {}, cmp_)
    assert "v1 vs v2" in md and "green_fast" in md


def test_config_for_camera_only_changes_cameras(tmp_path):
    import yaml
    cfg = tmp_path / "c.yaml"
    cfg.write_text("input:\n  cameras: [CAM1]\ngreen:\n  s_min: 0.12\n")
    assert ev2.config_for_camera(str(cfg), "CAM1", tmp_path / "x") == str(cfg)
    out = ev2.config_for_camera(str(cfg), "CAM2", tmp_path / "x")
    d = yaml.safe_load(open(out))
    assert d == {"input": {"cameras": ["CAM2"]}, "green": {"s_min": 0.12}}
    assert ev2.config_for_camera(None, "CAM1", tmp_path / "x") is None
    assert yaml.safe_load(open(ev2.config_for_camera(None, "CAM2", tmp_path / "x"))) == {"input": {"cameras": ["CAM2"]}}
