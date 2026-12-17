"""v2 synthetic generator: ESP32-style JPEG, 17-day run, mold scenario matrix, two cameras, mm2 truth."""
import io
import json
import os
import sys

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from synth import camera, scenarios, scenarios_v2 as sv2  # noqa: E402
from synth.generate_v2 import generate_v2  # noqa: E402


def _img(seed=0):
    rng = np.random.default_rng(seed)
    base = np.linspace(0, 255, 640)[None, :, None] * np.ones((480, 1, 3))
    return np.clip(base + rng.normal(0, 8, (480, 640, 3)), 0, 255).astype(np.uint8)


def _psnr(a, b):
    mse = ((a.astype(float) - b.astype(float)) ** 2).mean()
    return 10 * np.log10(255 ** 2 / mse)


def test_esp32_tables_scale_with_quality_and_clip():
    t12, t30 = camera.esp32_qtables(12), camera.esp32_qtables(30)
    assert len(t12) == 2 and all(len(t) == 64 for t in t12)
    assert all(1 <= v <= 255 for t in t12 for v in t)
    assert sum(t30[0]) > sum(t12[0])          # higher QS value = coarser
    assert camera.libjpeg_equivalent(12) == 80


def test_encode_roundtrip_has_requested_tables_and_is_422():
    data = camera.encode_esp32(_img(), qs=12)
    im = Image.open(io.BytesIO(data))
    assert im.size == (640, 480)
    assert [list(im.quantization[i]) for i in (0, 1)] == [list(t) for t in camera.esp32_qtables(12)]
    from PIL import JpegImagePlugin
    assert JpegImagePlugin.get_sampling(im) == 1      # 4:2:2


def test_esp32_q12_is_much_gentler_than_pil_q12():
    import cv2
    src = cv2.GaussianBlur(_img(), (0, 0), 1.5)          # textured but compressible, like the bed
    esp = np.asarray(Image.open(io.BytesIO(camera.encode_esp32(src, qs=12))).convert("RGB"))
    b = io.BytesIO()
    Image.fromarray(src).save(b, "JPEG", quality=12)
    pil = np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGB"))
    assert _psnr(src, esp) > _psnr(src, pil) + 3
    assert np.mean(camera.esp32_qtables(12)[0]) < 0.5 * np.mean(camera._base_tables()[0])


def test_tables_from_real_jpeg_override(tmp_path):
    p = tmp_path / "r.jpg"
    Image.fromarray(_img()).save(p, "JPEG", quality=70, subsampling=2)
    tables, sub = camera.tables_from_jpeg(p)
    data = camera.encode_esp32(_img(), qtables=tables, subsampling=sub)
    im = Image.open(io.BytesIO(data))
    assert [list(im.quantization[i]) for i in (0, 1)] == [list(t) for t in tables]


def test_v2_scenario_matrix():
    ns = sv2.names()
    assert "nomold_17d" in ns
    mold = [n for n in ns if n != "nomold_17d"]
    assert len(mold) == 4 * 3 * 3
    assert {sv2.get(n, "CAM1")["substrate"] for n in mold} == {"green_peat", "green_mycelium", "teal_peat", "cobweb"}
    assert {sv2.get(n, "CAM1")["speed_mm_day"] for n in mold} == {1, 3, 10}
    assert {sv2.get(n, "CAM1")["position"] for n in mold} == {"centre", "edge", "corner"}
    assert not set(ns) & set(scenarios.names())      # v1 scenarios untouched, names distinct
    c = sv2.get("nomold_17d", "CAM1")
    assert c["n_frames"] == 17 * 24 and c["events"] == []


def test_growth_rate_in_px_per_frame_matches_mm_per_day():
    c = sv2.get("mold_green_peat_10mm_centre", "CAM1")
    ev = c["events"][0]
    assert ev["growth_rate"] == pytest.approx(10 / sv2.MM_PER_PX / 24)
    assert ev["type"] == "green"
    assert sv2.get("mold_teal_peat_3mm_edge", "CAM1")["events"][0]["type"] == "teal"
    assert sv2.get("mold_cobweb_3mm_edge", "CAM1")["events"][0]["type"] == "cobweb"


def test_start_positions_hit_centre_edge_corner_of_a_cell():
    cs = {p: sv2.get(f"mold_green_peat_3mm_{p}", "CAM1")["events"][0]["centre"] for p in ("centre", "edge", "corner")}
    cx, cy = cs["centre"]
    assert cx % 80 == 40 and cy % 80 == 40
    assert (cs["edge"][0] % 80 == 0) != (cs["edge"][1] % 80 == 0)
    assert cs["corner"][0] % 80 == 0 and cs["corner"][1] % 80 == 0


def test_cameras_differ_in_seed_and_lighting():
    a, b = sv2.get("nomold_17d", "CAM1"), sv2.get("nomold_17d", "CAM2")
    assert a["light"]["phase"] != b["light"]["phase"]
    assert a["noise_sigma"] != b["noise_sigma"]
    assert a["camera_index"] != b["camera_index"]


@pytest.fixture(scope="module")
def short(tmp_path_factory):
    out = {}
    for cam in ("CAM1", "CAM2"):
        d = tmp_path_factory.mktemp(cam)
        generate_v2("mold_green_peat_10mm_corner", str(d), cam=cam, seed=1, n_frames=40)
        out[cam] = str(d)
    return out


def test_outputs_and_naming(short):
    d = short["CAM1"]
    files = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
    assert files[0] == "CAM1_20260301_000000.jpg" and files[1] == "CAM1_20260301_010000.jpg"
    assert len(files) == 40
    for n in ("ground_truth.json", "scenario_config.json", "masks.npz", "events.csv"):
        assert os.path.exists(os.path.join(d, n))
    im = Image.open(os.path.join(d, files[0]))
    assert im.size == (640, 480)
    assert list(im.quantization[0]) == list(camera.esp32_qtables(12)[0])


def test_ground_truth_mm2_and_masks(short):
    d = short["CAM1"]
    gt = json.load(open(os.path.join(d, "ground_truth.json")))
    assert gt["version"] == 2 and gt["mm_per_px"] == pytest.approx(sv2.MM_PER_PX)
    ev = gt["events"][0]
    area = np.array(ev["area_mm2_per_frame"])
    assert len(area) == 40 and (np.diff(area) >= -1e-6).all()
    assert area[:ev["start"]].sum() == 0 and area[-1] > 0
    z = np.load(os.path.join(d, "masks.npz"))
    cov = z["subcell_coverage"]
    assert cov.shape == (40, 30, 40)
    assert (cov.astype(float).sum(axis=(1, 2)) * 256 * sv2.MM_PER_PX ** 2 == pytest.approx(area, rel=2e-2, abs=1e-6))
    assert z["cell_area_mm2"].shape == (40, 6, 8)
    # first-frame-at-area thresholds
    on = ev["onset_frame"]
    if on["300"] is not None:
        assert area[on["300"]] >= 300 and (on["300"] == 0 or area[on["300"] - 1] < 300)
    # v1-compatible superset
    assert gt["grid"]["cols"] == 8 and len(gt["frames"]) == 40 and "mold_present" in gt["frames"][0]


def test_cameras_give_different_frames_same_truth_schedule(short):
    f = "CAM%d_20260301_030000.jpg"
    a = np.asarray(Image.open(os.path.join(short["CAM1"], f % 1)))
    b = np.asarray(Image.open(os.path.join(short["CAM2"], f % 2)))
    assert np.abs(a.astype(int) - b.astype(int)).mean() > 2
    g1 = json.load(open(os.path.join(short["CAM1"], "ground_truth.json")))
    g2 = json.load(open(os.path.join(short["CAM2"], "ground_truth.json")))
    assert g1["events"][0]["start"] == g2["events"][0]["start"]


def test_deterministic(tmp_path):
    import hashlib
    hs = []
    for i in range(2):
        d = tmp_path / str(i)
        generate_v2("nomold_17d", str(d), cam="CAM1", seed=2, n_frames=6)
        h = hashlib.sha256()
        for f in sorted(os.listdir(d)):
            if f.endswith(".jpg"):
                h.update(open(d / f, "rb").read())
        hs.append(h.hexdigest())
    assert hs[0] == hs[1]


def test_nomold_has_disturbances_and_no_truth(tmp_path):
    generate_v2("nomold_17d", str(tmp_path), cam="CAM1", seed=0, n_frames=60)
    gt = json.load(open(tmp_path / "ground_truth.json"))
    assert gt["no_mold"] and gt["events"] == []
    assert not any(f["any_mold"] for f in gt["frames"])
    rows = open(tmp_path / "events.csv").read().splitlines()
    assert rows[0].startswith("timestamp") and any(",watering," in r for r in rows)
    assert len(gt["disturbances"]["watering"]) >= 1


def test_green_on_mycelium_sits_on_pale_patch_and_peat_scenario_does_not():
    from synth.generate_v2 import build_state
    for name, want_patch in (("mold_green_mycelium_3mm_centre", True), ("mold_green_peat_3mm_centre", False),
                             ("mold_teal_peat_3mm_corner", False)):
        cfg = sv2.get(name, "CAM1")
        state, events, _ = build_state(cfg, 1, "CAM1")
        cx, cy = events[0][0]["centre"]
        near = [p for p in state["patches"] if np.hypot(p["cx"] - cx, p["cy"] - cy) < 100]
        assert bool(near) == want_patch, name
