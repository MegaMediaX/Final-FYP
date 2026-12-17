"""v2b generator extensions: reference card, card faults, casing/pinning events, mushrooms inside mold runs."""
import copy
import csv
import hashlib
import json
import os
import sys

import numpy as np
import pytest
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from synth import card as sc, scenarios_v2 as sv2, scenarios_v2b as sb  # noqa: E402
from synth.generate_v2 import build_state, generate_v2, render_v2  # noqa: E402
from synth.generate_v2b import generate_v2b  # noqa: E402

GAMMA = 2.2


def _lin_patch(rgb, rect):
    x0, y0, x1, y1 = rect
    return (rgb[y0:y1, x0:x1].astype(float) / 255.0) ** GAMMA


def _frames(name, cam="CAM1", seed=5, n=None):
    cfg = sb.get(name, cam)
    if n:
        cfg["n_frames"] = n
    return [f for f, _ in render_v2(cfg, seed, cam)], cfg


def test_v2_output_unchanged_by_extension(tmp_path):
    """Pinned digest of an existing v2 scenario (computed before the v2b hooks were added)."""
    generate_v2("mold_green_peat_10mm_corner", str(tmp_path), "CAM1", 3, 10)
    h = hashlib.sha256()
    for f in sorted(os.listdir(tmp_path)):
        if f.endswith(".jpg") or f in ("ground_truth.json", "events.csv"):
            h.update(open(tmp_path / f, "rb").read())
    assert h.hexdigest() == "2ef4d6d20837ea5d6ba7961f12daeb7fab6465166e3b22d9b2b270a843d80d79"


def test_card_rects_fixed_inside_one_cell_and_cameras_differ():
    for cam in ("CAM1", "CAM2"):
        r = sc.card_rects(cam)
        for k in ("white_rect", "black_rect"):
            x0, y0, x1, y1 = r[k]
            assert 0 <= x0 < x1 <= 640 and 0 <= y0 < y1 <= 480
            assert 0.15 * 640 <= x0 and x1 <= 0.85 * 640          # central width, design 2.1
        assert r["exclude_cells"] == ["r5c3"]
        bx0, by0, bx1, by1 = sc.BOARDS[cam]["board"]
        assert 240 <= bx0 and bx1 <= 320 and 400 <= by0 and by1 <= 480   # whole board inside cell r5c3
    a, b = sc.card_rects("CAM1"), sc.card_rects("CAM2")
    assert a["white_rect"] != b["white_rect"]
    assert max(abs(p - q) for p, q in zip(a["white_rect"], b["white_rect"])) <= 12   # slightly different


def test_fragment_loads_in_molddet2_config(tmp_path):
    from molddet2.config import load_config
    for cam in ("CAM1", "CAM2"):
        p = tmp_path / f"{cam}.yaml"
        sc.write_fragment(str(p), cam)
        data = yaml.safe_load(p.read_text())
        assert set(data) == {"grid", "card"} and data["card"]["mode"] == "card"
        cfg = load_config(p)
        assert cfg["card.white_rect"] == sc.card_rects(cam)["white_rect"]
        assert cfg["card.black_rect"] == sc.card_rects(cam)["black_rect"]
        assert cfg["grid.exclude_cells"] == ["r5c3"]


def test_card_visible_healthy_and_readable():
    from molddet2.card import health_failures, read_card
    from molddet2.config import load_config
    frames, cfg = _frames("nomold_card_17d", n=3)
    conf = load_config(None, {"card.mode": "card", **{f"card.{k}": v for k, v in
                                                       sc.card_rects("CAM1").items() if k.endswith("_rect")}})
    r = read_card(frames[0], conf)
    assert health_failures(r, None, conf) == []
    assert float(np.min(r.white / r.black)) > 8
    assert 0.35 < r.white.max() < 0.9     # not clipped, not dark (white about 170/255 encoded)


def test_card_tracks_illumination_wb_and_exposure():
    cfg = sb.get("nomold_card_17d", "CAM1")
    cfg["n_frames"] = 96
    state, events, ex = build_state(copy.deepcopy(cfg), 5, "CAM1")
    frames = [f for f, _ in render_v2(cfg, 5, "CAM1")]
    rect = sc.card_rects("CAM1")["white_rect"]
    w = np.array([f[rect[1]:rect[3], rect[0]:rect[2]].astype(float).mean(axis=(0, 1)) / 255 for f in frames])
    L = cfg["light"]
    t = np.arange(96)
    gain = 1 + L["gain_amp"] * np.sin(2 * np.pi * t / L["period"] + L["phase"]) + L["drift"] * t
    k = L["temp_amp"] * np.sin(2 * np.pi * t / (L["period"] * 1.7) + L["phase"] + 1.0) + L["temp_drift"] * t
    expect = np.log(gain[:, None] * np.stack([1 + k, 1 + 0 * k, 1 - k], 1) * ex["wb"] * ex["ae"][:, None])
    for c in range(3):
        keep = np.array([not any(fg["start"] - 1 <= i <= fg["end"] + 1 for fg in cfg["fog"]) for i in t])  # fog lifts the card
        corr = np.corrcoef(np.log(w[keep, c]), expect[keep, c])[0, 1]
        assert corr > 0.9


def test_fog_raises_black_patch_and_watering_does_not_darken_card():
    cfg = sb.get("nomold_card_17d", "CAM1")
    cfg["n_frames"] = 5 * 24 + 24
    cfg["fog"] = [{"start": 100, "end": 110, "peak": 0.5}]
    cfg["watering"] = [{"frame": 40, "depth": 0.4, "decay": 12.0}]
    cfg["disturbances"] = dict(cfg["disturbances"], fog=cfg["fog"], watering=cfg["watering"])
    fr = [f for f, _ in render_v2(cfg, 5, "CAM1")]
    kr, wr = sc.card_rects("CAM1")["black_rect"], sc.card_rects("CAM1")["white_rect"]
    k = lambda i: _lin_patch(fr[i], kr).mean()   # noqa: E731
    w = lambda i: _lin_patch(fr[i], wr).mean()   # noqa: E731
    assert k(105) > 2 * k(90)                      # veil
    assert abs(np.log(w(41) / w(38))) < 0.35       # watering does not wet the card (only gain wander)
    bed = lambda i: fr[i][:300, :].astype(float).mean()  # noqa: E731
    assert bed(41) < 0.9 * bed(38)                 # the bed does darken


FAULT_CASES = {
    "nomold_card_dirty_17d": "dirty",
    "nomold_card_shadow_17d": "shadow",
    "nomold_card_removed_17d": "removed",
}


@pytest.mark.parametrize("name,kind", list(FAULT_CASES.items()))
def test_card_faults_visible_in_pixels_and_logged_in_truth(name, kind):
    from molddet2.card import health_failures, read_card
    from molddet2.config import load_config
    cfg = sb.get(name, "CAM1")
    f0 = cfg["card"]["faults"][0]
    conf = load_config(None, {"card.mode": "card", **{f"card.{k}": v for k, v in
                                                       sc.card_rects("CAM1").items() if k.endswith("_rect")}})
    assert f0["kind"] == kind
    t_bad = f0["start"] + (f0.get("ramp", 0) + 5 if kind == "dirty" else 3)
    cfg["n_frames"] = t_bad + 1
    cfg["fog"] = []
    cfg["disturbances"] = dict(cfg["disturbances"], fog=[])
    frames = [f for f, _ in render_v2(cfg, 5, "CAM1")]
    good = health_failures(read_card(frames[f0["start"] - 3], conf), None, conf)
    bad_r = read_card(frames[t_bad], conf)
    bad = health_failures(bad_r, None, conf)
    assert good == []
    assert bad, f"{kind} not detectable as a card problem"
    truth = sc.card_truth(cfg["card"], 500)
    assert truth[f0["start"] - 3]["state"] == "ok" and truth[t_bad]["state"] == kind
    if kind == "removed":
        assert truth[f0["start"] + f0["dur"]]["state"] == "ok"
        assert truth[f0["start"] + f0["dur"] - 1]["state"] == "removed"


def test_dirty_card_has_chroma_drift():
    from molddet2.card import chroma, read_card
    from molddet2.config import load_config
    cfg = sb.get("nomold_card_dirty_17d", "CAM1")
    f0 = cfg["card"]["faults"][0]
    cfg["n_frames"] = f0["start"] + f0["ramp"] + 3
    cfg["fog"] = []
    cfg["disturbances"] = dict(cfg["disturbances"], fog=[], ae_steps=[], wb_sigma=0.0)
    conf = load_config(None, {"card.mode": "card", **{f"card.{k}": v for k, v in
                                                       sc.card_rects("CAM1").items() if k.endswith("_rect")}})
    fr = [f for f, _ in render_v2(cfg, 5, "CAM1")]
    c0, c1 = chroma(read_card(fr[f0["start"] - 3], conf).white), chroma(read_card(fr[-1], conf).white)
    assert max(abs(c1[0] - c0[0]), abs(c1[1] - c0[1])) > 0.05


def test_events_casing_at_start_and_variant_without(tmp_path):
    d = str(tmp_path / "a")
    generate_v2b("nomold_card_17d", d, "CAM1", seed=5, n_frames=30)
    rows = list(csv.DictReader(open(os.path.join(d, "events.csv"))))
    assert [r["event"] for r in rows[:2]] == ["start", "casing"]
    assert rows[0]["timestamp"] == rows[1]["timestamp"] == "2026-03-01 00:00:00"
    assert {r["camera"] for r in rows} == {"ALL"}
    alt = list(csv.DictReader(open(os.path.join(d, "events_no_casing.csv"))))
    assert "casing" not in {r["event"] for r in alt} and alt[0]["event"] == "start"
    assert [r["timestamp"] for r in rows if r["event"] == "watering"] == [r["timestamp"] for r in alt if r["event"] == "watering"]
    from molddet2.ingest import load_events
    ev = load_events(os.path.join(d, "events.csv"))
    assert [e.kind for e in ev[:2]] == ["start", "casing"]
    assert "casing" not in {e.kind for e in load_events(os.path.join(d, "events_no_casing.csv"))}


def test_outputs_card_files_and_ground_truth_unaltered_format(tmp_path):
    d = str(tmp_path / "b")
    generate_v2b("moldmush_green_peat_10mm_centre", d, "CAM2", seed=6, n_frames=40)
    for n in ("card_rects.yaml", "card_truth.json", "mushroom_truth.json", "ground_truth.json", "events.csv",
              "events_no_casing.csv", "masks.npz", "scenario_config.json"):
        assert os.path.exists(os.path.join(d, n)), n
    gt = json.load(open(os.path.join(d, "ground_truth.json")))
    assert gt["version"] == 2 and gt["events"][0]["onset_frame"] is not None
    ct = json.load(open(os.path.join(d, "card_truth.json")))
    assert ct["rects"] == sc.card_rects("CAM2") and len(ct["frames"]) == 40
    assert yaml.safe_load(open(os.path.join(d, "card_rects.yaml")))["card"]["white_rect"] == ct["rects"]["white_rect"]


def test_mushrooms_appear_while_mold_grows(tmp_path):
    d = str(tmp_path / "c")
    generate_v2b("moldmush_green_peat_10mm_centre", d, "CAM1", seed=6)
    mt = json.load(open(os.path.join(d, "mushroom_truth.json")))
    gt = json.load(open(os.path.join(d, "ground_truth.json")))
    start = gt["events"][0]["start"]
    t0s = [c["t0"] for c in mt["caps"]]
    assert len(t0s) >= 6 and min(t0s) >= start and max(t0s) < gt["n_frames"] - 10
    a = np.array(gt["events"][0]["area_mm2_per_frame"])
    assert a[min(t0s)] > 0 and a[max(t0s)] > a[min(t0s)]           # mold is growing when pins appear
    assert mt["cap_area_mm2_per_frame"][min(t0s) - 1] == 0 and mt["cap_area_mm2_per_frame"][-1] > 0
    rows = list(csv.DictReader(open(os.path.join(d, "events.csv"))))
    pin = [r for r in rows if r["event"] == "pinning"]
    assert len(pin) == 1
    ev = {r["event"] for r in list(csv.DictReader(open(os.path.join(d, "events_no_casing.csv"))))}
    assert "pinning" not in ev and "casing" not in ev


def test_mold_truth_does_not_include_mushrooms_or_card():
    cfg = sb.get("moldmush_green_peat_10mm_centre", "CAM1")
    cfg["n_frames"] = 60
    truths = [t for _, t in render_v2(cfg, 5, "CAM1")]
    assert not truths[10].any() and truths[59].any()
    x0, y0, x1, y1 = sc.BOARDS["CAM1"]["board"]
    assert not truths[59][y0:y1, x0:x1].any()


def test_deterministic_and_seed_bookkeeping(tmp_path):
    hs = []
    for i in range(2):
        d = tmp_path / str(i)
        generate_v2b("nomold_card_shadow_17d", str(d), "CAM1", seed=7, n_frames=12)
        hs.append(hashlib.sha256(b"".join(open(d / f, "rb").read() for f in sorted(os.listdir(d)) if f.endswith(".jpg"))).hexdigest())
    assert hs[0] == hs[1]
    assert sb.SEEDS["CAM1"] != sb.SEEDS["CAM2"] and not {sb.SEEDS["CAM1"], sb.SEEDS["CAM2"]} & {0, 1}


def test_scenario_names_and_do_not_touch_v2_matrix():
    n = sb.names()
    assert "nomold_card_17d" in n and len(n) == len(set(n))
    assert set(n).isdisjoint(sv2.names())
    assert sv2.names()[0] == "nomold_17d" and len(sv2.names()) == 37
