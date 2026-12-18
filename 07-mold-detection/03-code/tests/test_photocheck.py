"""Single-photo photo check: NORMAL / SUSPECT / CANNOT_JUDGE (never a hard alarm)."""
import json

import numpy as np
import pytest
from PIL import Image

from molddet2 import photocheck as pc

RNG = np.random.default_rng(7)


def bed(colour=(150, 120, 90), noise=14.0):
    """A textured, neutral-ish brown bed that passes every quality gate."""
    a = np.empty((480, 640, 3), np.float32)
    a[:] = colour
    a += RNG.normal(0, noise, a.shape)
    return np.clip(a, 0, 255).astype(np.uint8)


def paint(a, x0, y0, x1, y1, colour, noise=10.0):
    a = a.copy()
    h, w = y1 - y0, x1 - x0
    a[y0:y1, x0:x1] = np.clip(np.array(colour, np.float32) + RNG.normal(0, noise, (h, w, 3)), 0, 255).astype(np.uint8)
    return a


def test_config_defaults_load_and_validate():
    cfg = pc.load_photo_config()
    assert cfg["decision"]["suspect_frac"] > cfg["decision"]["normal_frac"] > 0
    with pytest.raises(pc.PhotoConfigError):
        pc.load_photo_config(overrides={"decision": {"nope": 1}})
    with pytest.raises(pc.PhotoConfigError):
        pc.load_photo_config(overrides={"nosection": {"a": 1}})
    with pytest.raises(pc.PhotoConfigError):
        pc.load_photo_config(overrides={"decision": {"suspect_frac": 0.001, "normal_frac": 0.01}})
    with pytest.raises(pc.PhotoConfigError):
        pc.load_photo_config(overrides={"decision": {"suspect_frac": "x"}})


def test_config_file_overlay(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("decision:\n  suspect_frac: 0.05\n")
    assert pc.load_photo_config(p)["decision"]["suspect_frac"] == 0.05
    with pytest.raises(pc.PhotoConfigError):
        pc.load_photo_config(tmp_path / "missing.yaml")
    bad = tmp_path / "b.yaml"
    bad.write_text("- a\n- b\n")
    with pytest.raises(pc.PhotoConfigError):
        pc.load_photo_config(bad)


def test_healthy_bed_is_normal():
    r = pc.check_photo(bed())
    assert r.status == pc.NORMAL and not r.regions and not r.reasons


def test_green_patch_is_suspect_with_region():
    r = pc.check_photo(paint(bed(), 100, 100, 300, 260, (90, 140, 80)))
    assert r.status == pc.SUSPECT
    assert r.regions and r.regions[0].kind in ("green", "teal")   # grey-world shifts the hue of a patch on a brown bed
    x0, y0, x1, y1 = r.regions[0].bbox
    assert 80 <= x0 <= 120 and 80 <= y0 <= 120 and 280 <= x1 <= 320
    assert r.regions[0].area_frac > 0.05


def test_teal_patch_is_suspect_teal():
    r = pc.check_photo(paint(bed((128, 128, 128)), 300, 200, 480, 340, (85, 140, 140)))
    assert r.status == pc.SUSPECT
    assert any(g.kind == "teal" for g in r.regions)


def test_dark_patch_on_pale_bed_is_suspect_black():
    r = pc.check_photo(paint(bed((190, 175, 150)), 200, 150, 460, 330, (22, 22, 24), noise=4))
    assert r.status == pc.SUSPECT
    assert any(g.kind == "black" for g in r.regions)


def test_brown_patch_on_pale_bed_is_suspect_brown():
    r = pc.check_photo(paint(bed((200, 190, 170)), 200, 150, 460, 330, (80, 45, 15), noise=4))
    assert r.status == pc.SUSPECT
    assert any(g.kind == "brown" for g in r.regions)


def test_dark_policy_watch_only_never_suspect():
    cfg = pc.load_photo_config(overrides={"dark": {"policy": "watch"}})
    r = pc.check_photo(paint(bed((190, 175, 150)), 200, 150, 460, 330, (22, 22, 24), noise=4), cfg)
    assert r.status == pc.NORMAL
    assert any("dark" in w for w in r.watch)


def test_small_green_speck_is_normal():
    r = pc.check_photo(paint(bed(), 100, 100, 112, 112, (90, 140, 80)))
    assert r.status == pc.NORMAL


def test_borderline_green_is_cannot_judge():
    cfg = pc.load_photo_config()
    frac = (cfg["decision"]["normal_frac"] + cfg["decision"]["suspect_frac"]) / 2
    side = int(np.sqrt(frac * 640 * 480))
    r = pc.check_photo(paint(bed(), 100, 100, 100 + side, 100 + side, (90, 140, 80)))
    assert r.status == pc.CANNOT_JUDGE and "borderline_evidence" in r.reasons


def test_vivid_green_object_is_not_mold():
    r = pc.check_photo(paint(bed(), 100, 100, 300, 260, (0, 230, 0), noise=3))
    assert r.status != pc.SUSPECT


def test_green_dominated_scene_cannot_judge():
    r = pc.check_photo(paint(bed(), 0, 0, 640, 400, (90, 140, 80)))
    assert r.status == pc.CANNOT_JUDGE and "green_dominated" in r.reasons


def test_dark_photo_cannot_judge():
    r = pc.check_photo(bed((12, 12, 12), noise=3))
    assert r.status == pc.CANNOT_JUDGE and "too_dark" in r.reasons


def test_overexposed_photo_cannot_judge():
    r = pc.check_photo(bed((253, 253, 253), noise=1))
    assert r.status == pc.CANNOT_JUDGE and "overexposed" in r.reasons


def test_blurry_photo_cannot_judge():
    r = pc.check_photo(np.full((480, 640, 3), 130, np.uint8))
    assert r.status == pc.CANNOT_JUDGE and "blurry" in r.reasons


def test_colour_cast_cannot_judge():
    r = pc.check_photo(bed((200, 90, 40)))
    assert r.status == pc.CANNOT_JUDGE and "colour_cast" in r.reasons


def test_too_few_valid_cells_cannot_judge():
    a = bed()
    a[:, :400] = 255
    r = pc.check_photo(a)
    assert r.status == pc.CANNOT_JUDGE


def test_white_fuzz_is_watch_only():
    a = bed((120, 110, 100))
    fuzz = np.clip(235 + RNG.normal(0, 22, (200, 260, 3)), 0, 249).astype(np.uint8)
    a[100:300, 100:360] = fuzz
    r = pc.check_photo(a)
    assert r.status in (pc.NORMAL, pc.CANNOT_JUDGE)
    assert r.status != pc.SUSPECT
    assert any("white" in w for w in r.watch)


def test_status_is_always_one_of_three_and_no_alarm_field():
    for a in (bed(), paint(bed(), 100, 100, 300, 260, (90, 140, 80)), bed((12, 12, 12))):
        r = pc.check_photo(a)
        assert r.status in pc.STATUSES
        assert "alarm" not in r.to_dict()


def test_to_dict_is_json_serialisable():
    r = pc.check_photo(paint(bed(), 100, 100, 300, 260, (90, 140, 80)))
    d = json.loads(json.dumps(r.to_dict()))
    assert d["status"] == "SUSPECT" and d["regions"][0]["kind"] in ("green", "teal")
    assert "metrics" in d and "watch" in d


def test_load_and_check_file_and_unreadable(tmp_path):
    p = tmp_path / "a.jpg"
    Image.fromarray(paint(bed(), 100, 100, 300, 260, (90, 140, 80))).save(p, quality=95)
    assert pc.check_file(p).status == pc.SUSPECT
    bad = tmp_path / "bad.jpg"
    bad.write_bytes(b"not an image")
    r = pc.check_file(bad)
    assert r.status == pc.CANNOT_JUDGE and r.reasons == ["unreadable"]
    r = pc.check_file(tmp_path / "gone.jpg")
    assert r.status == pc.CANNOT_JUDGE and r.reasons == ["unreadable"]


def test_large_photo_is_downscaled(tmp_path):
    a = np.kron(paint(bed(), 100, 100, 300, 260, (90, 140, 80)), np.ones((2, 2, 1), np.uint8))
    p = tmp_path / "big.png"
    Image.fromarray(a).save(p)
    assert pc.check_file(p).status == pc.SUSPECT


def test_annotate_draws_on_photo_and_keeps_size():
    a = paint(bed(), 100, 100, 300, 260, (90, 140, 80))
    r = pc.check_photo(a)
    out = pc.annotate(a, r)
    assert out.shape[1] == 640 and out.shape[0] >= 480
    assert not np.array_equal(out[:480], a)
    quiet = pc.annotate(bed(), pc.check_photo(bed()))
    assert quiet.shape[1] == 640


def test_annotate_cannot_judge_banner():
    a = bed((12, 12, 12), noise=3)
    out = pc.annotate(a, pc.check_photo(a))
    assert out.shape[0] > 480


def test_cli_writes_outputs(tmp_path, capsys):
    img = tmp_path / "m.jpg"
    Image.fromarray(paint(bed(), 100, 100, 300, 260, (90, 140, 80))).save(img, quality=95)
    ok = tmp_path / "n.jpg"
    Image.fromarray(bed()).save(ok, quality=95)
    out = tmp_path / "out"
    rc = pc.main([str(img), str(ok), "--out", str(out)])
    assert rc == 0
    text = capsys.readouterr().out
    assert "m.jpg: SUSPECT" in text and "n.jpg: NORMAL" in text
    assert (out / "m_photocheck.jpg").is_file()
    summary = json.loads((out / "photocheck.json").read_text())
    assert [s["status"] for s in summary] == ["SUSPECT", "NORMAL"]


def test_cli_errors(tmp_path, capsys):
    assert pc.main([str(tmp_path / "none.jpg")]) == 0       # unreadable is CANNOT_JUDGE, not a crash
    assert "CANNOT_JUDGE" in capsys.readouterr().out
    assert pc.main(["x.jpg", "--config", str(tmp_path / "missing.yaml")]) == 2
    assert pc.main(["--help"] if False else ["x.jpg", "--config", str(tmp_path / "missing.yaml"), "--json"]) == 2


def test_cli_json_stdout(tmp_path, capsys):
    ok = tmp_path / "n.jpg"
    Image.fromarray(bed()).save(ok, quality=95)
    assert pc.main([str(ok), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["status"] == "NORMAL"
