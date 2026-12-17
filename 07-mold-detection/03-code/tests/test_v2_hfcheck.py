import csv

import numpy as np
import pytest
from PIL import Image

import hf_check as hf
from molddet2.config import load_config

CFG = load_config()


def test_clopper_pearson_known_values():
    lo, hi = hf.clopper_pearson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.3085, abs=1e-3)       # 1 - 0.025**(1/10)
    lo, hi = hf.clopper_pearson(10, 10)
    assert hi == 1.0 and lo == pytest.approx(0.6915, abs=1e-3)
    lo, hi = hf.clopper_pearson(5, 10)
    assert (lo, hi) == (pytest.approx(0.1871, abs=1e-3), pytest.approx(0.8129, abs=1e-3))
    assert hf.clopper_pearson(0, 0) == (0.0, 1.0)


def test_select_filters_rows():
    rows = [dict(file=f"{i}.jpg", keep=k, final_label=fl, colour_class=c)
            for i, (k, fl, c) in enumerate([("True", "mold", "green"), ("False", "mold", "green"),
                                            ("True", "no_mold", "none"), ("True", "excluded", "n/a"),
                                            ("True", "mold", "dark_ambiguous"), ("True", "mold", "black")])]
    assert [r["file"] for r in hf.select(rows)] == ["0.jpg", "2.jpg"]


def _photo(path, green: bool):
    a = np.zeros((480, 640, 3), np.uint8) + np.array([110, 85, 60], np.uint8)
    if green:
        a[100:300, 100:400] = (50, 150, 50)
    Image.fromarray(a).save(path, quality=95)


def test_fires_and_report_end_to_end(tmp_path):
    imgs = tmp_path / "imgs"
    imgs.mkdir()
    _photo(imgs / "g.jpg", True)
    _photo(imgs / "n.jpg", False)
    rows = [dict(file="g.jpg", keep="True", final_label="mold", colour_class="green", note="x"),
            dict(file="n.jpg", keep="True", final_label="no_mold", colour_class="none", note="y")]
    csvp = tmp_path / "l.csv"
    with open(csvp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    out = tmp_path / "r.md"
    assert hf.main(["--labels", str(csvp), "--images", str(imgs), "--out", str(out)]) == 0
    text = out.read_text()
    assert "labels are AI-made" in text.replace("**", "") and "exact 95 % CI" in text
    res = hf.evaluate(rows, imgs, CFG)
    assert res[0]["region"] and not res[1]["region"] and not res[1]["any"]


def test_fires_uses_detector_area_rule_f_g_weighted():
    fg = np.zeros((30, 40), np.float32)
    fg[10:13, 10:13] = 0.16                          # 3x3 sub-cells just above the activation level
    ok = np.ones_like(fg, bool)
    fired, any_active, area = hf.fires(fg, ok, CFG, 289.0)
    assert any_active and not fired and area == pytest.approx(9 * 0.16 * 289.0, rel=1e-4)
    fg[10:13, 10:13] = 1.0
    assert hf.fires(fg, ok, CFG, 289.0)[0]


def test_report_text_does_not_claim_green_needs_growth(tmp_path):
    rows = [dict(file="n.jpg", keep="True", final_label="no_mold", colour_class="none", note="y")]
    imgs = tmp_path / "i"
    imgs.mkdir()
    _photo(imgs / "n.jpg", True)                     # fires although labelled no mold -> the explanatory text is printed
    text = hf.report(rows, imgs, CFG)
    assert "sustained growth" not in text and "growth is not required for green" in text
