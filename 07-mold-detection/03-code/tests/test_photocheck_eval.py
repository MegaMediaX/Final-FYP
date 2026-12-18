import csv

import numpy as np
import pytest
from PIL import Image

import photocheck_eval as ev
from molddet2 import photocheck as pc


def test_hf_split_is_deterministic_and_binary():
    assert ev.hf_split("G001") == ev.hf_split("G001")
    assert {ev.hf_split(f"G{i:03d}") for i in range(28)} == {"dev", "held"}


def test_m18k_split_blocks():
    files = [f"f{i:03d}.jpg" for i in range(40)]
    s = ev.m18k_split(files[::-1])
    assert s["f000.jpg"] == s["f014.jpg"] == "dev" and s["f015.jpg"] == s["f029.jpg"] == "held" and s["f030.jpg"] == "dev"


def test_rate_and_summarise():
    assert ev.rate(0, 10)["ci"][1] == pytest.approx(0.3085, abs=2e-3)
    assert ev.rate(0, 0)["rate"] is None
    rows = [{"set": "hf_mold_green", "scene": "A", "status": "SUSPECT"}, {"set": "hf_mold_green", "scene": "A", "status": "NORMAL"},
            {"set": "hf_mold_green", "scene": "B", "status": "CANNOT_JUDGE"}, {"set": "m18k_healthy", "scene": "M", "status": "NORMAL"}]
    s = ev.summarise(rows)
    assert s["hf_mold_green"]["scenes"]["A"]["recall"] == 0.5 and s["hf_mold_green"]["mean_scene_recall"] == 0.25
    assert s["hf_mold_green"]["scenes_with_any_suspect"] == 1
    assert s["m18k_healthy"]["NORMAL"]["k"] == 1


def test_pick_best_rule():
    mk = lambda fs, fh, rec, sf: {"values": {"decision.suspect_frac": sf}, "fs_m18k": fs, "fs_hf": fh, "recall": rec, "cj_healthy": 0.1}  # noqa: E731
    assert ev.pick_best([mk(0.2, 0, 0.9, 0.01)]) is None
    best = ev.pick_best([mk(0.0, 0.0, 0.3, 0.01), mk(0.04, 0.1, 0.6, 0.02), mk(0.2, 0, 0.9, 0.03)])
    assert best["recall"] == 0.6


def test_with_overrides_ties_normal_frac():
    cfg = ev.with_overrides(pc.load_photo_config(), {"decision.suspect_frac": 0.02, "dark.policy": "watch"})
    assert cfg["decision"]["normal_frac"] == pytest.approx(0.005) and cfg["dark"]["policy"] == "watch"


def _rows(tmp_path):
    hf, m = tmp_path / "hf", tmp_path / "m"
    hf.mkdir(), m.mkdir()
    rng = np.random.default_rng(1)
    img = np.clip(rng.normal(130, 20, (480, 640, 3)), 0, 255).astype(np.uint8)
    for d, names in ((hf, ["a.jpg", "b.jpg", "c.jpg"]), (m, ["x.jpg", "y.jpg"])):
        for n in names:
            Image.fromarray(img).save(d / n)
    lab = tmp_path / "l.csv"
    with open(lab, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "final_label", "colour_class", "confidence", "dup_group", "keep", "sources", "note"])
        w.writerow(["a.jpg", "mold", "green", "", "G001", "True", "", ""])
        w.writerow(["b.jpg", "mold", "black", "", "G002", "True", "", ""])
        w.writerow(["c.jpg", "no_mold", "none", "", "G003", "True", "", ""])
    return lab, hf, m


def test_build_items_and_runner(tmp_path):
    lab, hf, m = _rows(tmp_path)
    items = ev.build_items(lab, hf, m)
    assert sorted(i["set"] for i in items) == ["hf_mold_dark", "hf_mold_green", "hf_no_mold", "m18k_healthy", "m18k_healthy"]
    r = ev.Runner(items)
    rows = r.run(pc.load_photo_config(), "dev") + r.run(pc.load_photo_config(), "held")
    assert len(rows) == 5 and all(x["status"] in pc.STATUSES for x in rows)
    items.append({"path": hf / "nope.jpg", "set": "hf_no_mold", "scene": "Z", "split": "dev"})
    assert any(x["reasons"] == "unreadable" for x in ev.Runner(items).run(pc.load_photo_config(), "dev"))


def test_old_rule_and_csv(tmp_path):
    lab, hf, m = _rows(tmp_path)
    from molddet2.config import load_config
    from molddet2.geometry import build_geometry
    cfg = load_config()
    assert ev.old_rule(hf / "a.jpg", cfg, build_geometry(cfg).area) in (True, False)
    ev.write_csv(tmp_path / "o.csv", [{"a": 1}])
    ev.write_csv(tmp_path / "e.csv", [])
    assert (tmp_path / "o.csv").is_file() and not (tmp_path / "e.csv").exists()
    assert len(ev.sha256_file(tmp_path / "o.csv")) == 64
