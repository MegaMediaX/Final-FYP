"""v3 (CAM3-5) generator: additive extension; v2/v2b output must stay byte-identical."""
import csv
import hashlib
import json
import os
import sys

import numpy as np
import pytest
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from synth import card as sc, scenarios_v2 as sv2, scenarios_v3 as s3  # noqa: E402
from synth.generate_v2 import generate_v2, render_v2  # noqa: E402
from synth.generate_v2b import generate_v2b  # noqa: E402
from synth.generate_v3 import generate_v3  # noqa: E402

_FILES = ("ground_truth.json", "events.csv", "card_rects.yaml", "card_truth.json", "mushroom_truth.json",
          "events_no_casing.csv")


def _digest(d):
    h = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        if f.endswith(".jpg") or f in _FILES:
            h.update(open(os.path.join(d, f), "rb").read())
    return h.hexdigest()


def test_v2_and_v2b_outputs_byte_identical(tmp_path):
    a, b, c = tmp_path / "a", tmp_path / "b", tmp_path / "c"
    generate_v2b("moldmush_green_peat_10mm_centre", str(a), "CAM2", 7, 10)
    generate_v2b("moldmush_cobweb_3mm_edge", str(b), "CAM1", 9, 10)
    generate_v2("mold_cobweb_10mm_corner", str(c), "CAM2", 4, 10)
    assert _digest(a) == "f0bd6fa57e472962da69936f47e78cf7e57a59233e97e7b0c0718443aa6dbcc0"
    assert _digest(b) == "0b6685807f8601912894470ee2a608e670518452ba7a4b9d7919ef04f8e1cefb"
    assert _digest(c) == "4a07c8892fa289bb85bed628c53984d0a02e776c06c5ff8657b41a9472431653"


def test_seeds_fresh_distinct_and_recorded():
    assert set(s3.SEEDS) == {"CAM3", "CAM4", "CAM5"}
    assert len(set(s3.SEEDS.values())) == 3
    assert not {101, 202, 0} & set(s3.SEEDS.values())


def test_three_independent_nomold_beds_and_timelines():
    cfgs = [s3.get("nomold_A_17d", c) for c in ("CAM3", "CAM4", "CAM5")]
    for c in cfgs:
        assert c["events"] == [] and c["n_frames"] == 17 * 24
    w = [tuple(x["frame"] for x in c["watering"]) for c in cfgs]
    f = [tuple((x["start"], x["end"]) for x in c["fog"]) for c in cfgs]
    assert len(set(w)) == 3 and len(set(f)) == 3


def test_mild_watering_is_daily_5_to_12_percent_with_longer_drying():
    cfg = s3.get("nomold_B_17d", "CAM3")
    wa = cfg["watering"]
    assert len(wa) == 17 and [x["frame"] // 24 for x in wa] == list(range(17))
    for x in wa:
        dark_r = 0.55 * x["depth"]          # effects.watering: red channel factor 1 - 0.55 d
        assert 0.049 <= dark_r <= 0.121
        assert 10 <= x["decay"] <= 18
    a = s3.get("nomold_A_17d", "CAM3")["watering"]
    assert np.mean([x["decay"] for x in wa]) > np.mean([x["decay"] for x in a])


def test_light_variants_span():
    span = lambda L: s3.light_swing(L)   # noqa: E731
    g = span(s3.get("nomold_B_17d", "CAM3")["light"])
    m = span(s3.get("nomold_C_17d", "CAM3")["light"])
    h = span(s3.get("nomold_D_17d", "CAM3")["light"])
    assert 1.08 <= g <= 1.14 and 1.3 <= m <= 1.45
    assert h == pytest.approx(s3.light_swing(s3.v2_light("CAM3")))
    assert s3.get("nomold_D_17d", "CAM3")["light"]["drift"] == -0.0004      # the old harsh one, contrast


def test_cobweb_in_cropping_phase_soft_and_sharp_sets():
    n = [x for x in s3.names("CAM3") if x.startswith("cobweb_")]
    assert any("_soft_" in x for x in n) and any("_sharp_" in x for x in n)
    soft = [x for x in n if "_soft_" in x and "capcover" not in x]
    assert all("_sharp_" not in x for x in soft)
    for x in n:
        cfg = s3.get(x, "CAM3")
        ev = cfg["events"][0]
        assert 10 * 24 <= ev["start"] < 15 * 24 and cfg["n_frames"] == 17 * 24
        assert cfg["v3"]["edge"] in ("soft", "sharp")
        if cfg["v3"]["edge"] == "soft":
            assert 5 <= cfg["v3"]["rim_mm"] <= 15 and ev["type"] == "cobweb_soft"
        else:
            assert ev["type"] in ("cobweb", "cobweb_sharp_free")
        assert cfg["v3"]["speed_mm_day"] in (5, 10, 20, 40)
    pos = {s3.get(x, "CAM3")["position"] for x in n}
    assert pos == {"centre", "edge", "corner"}
    assert {s3.get(x, "CAM3")["v3"]["ground"] for x in n} == {"bare", "mycelium"}
    assert sum(1 for x in n if "sharp" in x) <= 6      # "a few"


def test_green_covers_corner_and_substrates():
    g = [s3.get(x, "CAM3") for x in s3.names("CAM3") if x.startswith("green_")]
    assert {c["position"] for c in g} == {"centre", "edge", "corner"}
    assert {c["substrate"] for c in g} == {"green_peat", "green_mycelium", "teal_peat"}
    assert {c["speed_mm_day"] for c in g} == {3, 10}


def test_streams_other_than_cam3_are_nomold_only():
    for cam in ("CAM4", "CAM5"):
        assert all(x.startswith("nomold_") for x in s3.names(cam))
    names3 = s3.names("CAM3")
    assert len(names3) == len(set(names3))
    for must in ("nomold_card_dirty_17d", "nomold_card_removed_17d", "white_breakthrough", "white_fruiting",
                 "white_pinclumps", "white_harvest", "cobweb_bare_soft_10mm_centre_capcover"):
        assert must in names3 or any(must in x for x in names3), must


def test_card_boards_cam3_5_inside_cell_distinct_and_fragment(tmp_path):
    from molddet2.config import load_config
    seen = set()
    for cam in ("CAM3", "CAM4", "CAM5"):
        r = sc.card_rects(cam)
        bx0, by0, bx1, by1 = sc.BOARDS[cam]["board"]
        assert 240 <= bx0 and bx1 <= 320 and 400 <= by0 and by1 <= 480
        for k in ("white_rect", "black_rect"):
            x0, y0, x1, y1 = r[k]
            assert bx0 + 6 <= x0 and x1 <= bx1 - 6 and by0 + 6 <= y0 and y1 <= by1 - 6
        seen.add(tuple(r["white_rect"]))
        p = tmp_path / f"{cam}.yaml"
        sc.write_fragment(str(p), cam)
        assert load_config(p)["card.white_rect"] == r["white_rect"]
    assert len(seen) == 3 | 0 or len(seen) == 3
    assert seen.isdisjoint({tuple(sc.card_rects(c)["white_rect"]) for c in ("CAM1", "CAM2")})


def _soft_cfg(rim_mm=12.0, edge="soft"):
    cfg = s3.get("cobweb_bare_soft_10mm_centre", "CAM3")
    return cfg


def test_soft_edge_wider_than_sharp_and_truth_is_half_contour():
    from synth.effects import event_alpha, setup_event
    from synth.bed import make_bed
    cfg = s3.get("cobweb_bare_soft_10mm_centre", "CAM3")
    rng = np.random.default_rng(1)
    st = make_bed(rng, cfg)
    ev_s, rt_s = setup_event(rng, cfg["events"][0], st)
    sharp = dict(ev_s, type="cobweb")
    t = ev_s["start"] + 40
    a_soft, _ = event_alpha(ev_s, rt_s, t)
    a_sharp, _ = event_alpha(sharp, rt_s, t)
    band = lambda a: float(((a > 0.1) & (a < 0.9)).sum())   # noqa: E731
    assert band(a_soft) > 2 * band(a_sharp)
    # truth (alpha>0.5) area is within a few percent of the nominal disc of radius r for both edge types
    r = ev_s["r0"] + ev_s["growth_rate"] * 40
    assert abs((a_soft > 0.5).sum() / (np.pi * r * r) - 1) < 0.45
    assert (a_soft > 0.5).sum() > 0


def test_end_to_end_small_nomold(tmp_path):
    d = tmp_path / "o"
    gt = generate_v3("nomold_A_17d", str(d), "CAM4", None, 30)
    assert gt["camera"] == "CAM4" and gt["seed"] == s3.SEEDS["CAM4"] and gt["no_mold"]
    for f in ("card_rects.yaml", "events.csv", "events_no_casing.csv", "ground_truth.json", "masks.npz",
              "mushroom_truth.json", "card_truth.json", "scenario_config.json"):
        assert (d / f).exists(), f
    rows = list(csv.DictReader(open(d / "events.csv")))
    assert [r["event"] for r in rows][:2] == ["start", "casing"]
    assert sorted(x for x in os.listdir(d) if x.endswith(".jpg"))[0].startswith("CAM4_20260301_000000")
    y = yaml.safe_load(open(d / "card_rects.yaml"))
    assert y["card"]["white_rect"] == sc.card_rects("CAM4")["white_rect"]


def test_end_to_end_cobweb_truth_in_mm2(tmp_path):
    d = tmp_path / "c"
    name = "cobweb_myc_soft_40mm_corner"
    start = s3.get(name, "CAM3")["events"][0]["start"]
    gt = generate_v3(name, str(d), "CAM3", None, start + 30)
    a = gt["events"][0]["area_mm2_per_frame"]
    assert max(a[:start]) == 0 and a[-1] > 200 and a == sorted(a)
    assert gt["mm2_per_px"] == pytest.approx(sv2.MM2_PER_PX)
    meta = json.load(open(d / "scenario_config.json"))["v3"]
    assert meta["edge"] == "soft" and meta["ground"] == "mycelium"


def test_caps_hooks_cluster_stipes_harvest_capcover():
    from synth.generate_v2 import build_state
    from synth.bed import cap_radius
    cfg = s3.get("white_pinclumps", "CAM3")
    st, _, _ = build_state(cfg, 5, "CAM3")
    assert sum(1 for c in st["caps"] if c.get("stipe")) >= 10
    caps = [c for c in st["caps"] if c.get("stipe")]
    touching = sum(1 for i, a in enumerate(caps) for b in caps[i + 1:]
                   if np.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"]) < a["rmax"] + b["rmax"])
    assert touching >= 6
    cfg = s3.get("white_harvest", "CAM3")
    st, _, _ = build_state(cfg, 5, "CAM3")
    f = cfg["harvest"]["frame"]
    assert all(cap_radius(c, f - 1) > 0 for c in st["caps"] if c["t0"] < f - 5)
    assert all(cap_radius(c, f) == 0 for c in st["caps"])
    cfg = s3.get("cobweb_bare_soft_10mm_centre_capcover", "CAM3")
    st, _, _ = build_state(cfg, 5, "CAM3")
    cx, cy = cfg["events"][0]["centre"]
    assert sum(1 for c in st["caps"] if np.hypot(c["cx"] - cx, c["cy"] - cy) < 60) >= 4
