import hashlib
import json
import os
import sys

import cv2
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from synth import scenarios  # noqa: E402
from synth.generate import generate  # noqa: E402

NF = 16


def digest(d):
    h = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        h.update(f.encode())
        h.update(open(os.path.join(d, f), "rb").read())
    return h.hexdigest()


def load(d):
    return json.load(open(os.path.join(d, "ground_truth.json")))


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    out = {}
    for n in scenarios.names():
        d = tmp_path_factory.mktemp(n)
        generate(n, str(d), seed=3, n_frames=NF if n != "mixed" else 40)
        out[n] = str(d)
    return out


def test_determinism(tmp_path):
    a, b, c = (str(tmp_path / x) for x in "abc")
    generate("green_fast", a, seed=5, n_frames=8)
    generate("green_fast", b, seed=5, n_frames=8)
    generate("green_fast", c, seed=6, n_frames=8)
    assert digest(a) == digest(b)
    assert digest(a) != digest(c)


def test_output_shapes_and_files(runs):
    for n, d in runs.items():
        gt = load(d)
        assert len(gt["frames"]) == gt["n_frames"]
        assert os.path.exists(os.path.join(d, "scenario_config.json"))
        for fr in gt["frames"]:
            img = cv2.imread(os.path.join(d, fr["file"]))
            assert img.shape == (480, 640, 3) and img.dtype == np.uint8
            assert np.array(fr["area_fraction"]).shape == (6, 8)
            assert np.array(fr["mold_present"]).shape == (6, 8)
        assert gt["frames"][0]["file"] == "frame_0000.jpg"


def test_no_mold_scenarios_have_empty_truth(runs):
    for n in ["clean_baseline", "lighting_drift_only", "fog_only", "watering_only",
              "mushroom_growth_only"]:
        gt = load(runs[n])
        assert gt["events"] == []
        assert not any(f["any_mold"] for f in gt["frames"]), n
        assert all(np.array(f["area_fraction"]).sum() == 0 for f in gt["frames"])


@pytest.mark.parametrize("name", ["green_slow", "green_fast", "cobweb", "mixed"])
def test_event_truth_consistency(runs, name):
    gt = load(runs[name])
    start = min(e["start"] for e in gt["events"])
    cellarea = gt["grid"]["cell_px"][0] * gt["grid"]["cell_px"][1]
    prev = 0.0
    for f in gt["frames"]:
        frac = np.array(f["area_fraction"])
        assert ((frac >= 0) & (frac <= 1)).all()
        assert frac.sum() * cellarea / (640 * 480) == pytest.approx(f["total_area_fraction"], abs=1e-4)
        present = np.array(f["mold_present"])
        assert (present == (frac >= gt["grid"]["present_threshold"])).all()
        if f["frame"] < start:
            assert not f["any_mold"]
        else:
            assert f["any_mold"]
        assert f["total_area_fraction"] >= prev - 1e-6  # molds only grow
        prev = f["total_area_fraction"]
    # truth is centred on the event centre
    e = gt["events"][0]
    cx, cy = e["centre"]
    col, row = int(cx // 80), int(cy // 80)
    assert np.array(gt["frames"][-1]["mold_present"])[row, col]


def test_green_mold_is_visibly_green_and_in_truth_region(runs):
    gt = load(runs["green_fast"])
    e = gt["events"][0]
    last = gt["frames"][-1]
    img = cv2.imread(os.path.join(runs["green_fast"], last["file"])).astype(float)
    cx, cy = (int(v) for v in e["centre"])
    patch = img[cy - 5:cy + 5, cx - 5:cx + 5]
    b, g, r = patch[..., 0].mean(), patch[..., 1].mean(), patch[..., 2].mean()
    assert g > r and g > b
    # before onset the same spot is not green-dominant
    img0 = cv2.imread(os.path.join(runs["green_fast"], gt["frames"][0]["file"])).astype(float)
    p0 = img0[cy - 5:cy + 5, cx - 5:cx + 5]
    assert p0[..., 1].mean() < p0[..., 2].mean()


def test_lighting_actually_changes(runs):
    gt = load(runs["lighting_drift_only"])
    means = [cv2.imread(os.path.join(runs["lighting_drift_only"], f["file"])).mean()
             for f in gt["frames"]]
    base = [cv2.imread(os.path.join(runs["clean_baseline"], f["file"])).mean()
            for f in load(runs["clean_baseline"])["frames"]]
    assert np.ptp(means) > 3 * np.ptp(base)
