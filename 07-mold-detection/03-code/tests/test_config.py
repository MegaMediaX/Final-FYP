import json
import pathlib

import pytest

from molddet.config import DEFAULTS, ConfigError, load_config

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_defaults_match_design():
    cfg = load_config(None)
    assert cfg["white.e_on"] == 0.25
    assert cfg["green.gs_on"] == 0.20
    assert cfg["grid.subcell_px"] == 16
    assert cfg["rate.window_hours"] == 12
    assert cfg["reference.mode"] == "global"  # no card rects by default


def test_yaml_override_merges(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("white:\n  e_on: 0.3\n")
    cfg = load_config(p)
    assert cfg["white.e_on"] == 0.3
    assert cfg["white.e_off"] == 0.15


def test_json_override_merges(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"green": {"n_on": 5}}))
    assert load_config(p)["green.n_on"] == 5


def test_unknown_key_rejected(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"white": {"nope": 1}}))
    with pytest.raises(ConfigError, match="unknown"):
        load_config(p)


def test_on_must_exceed_off(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"green": {"gs_on": 0.1, "gs_off": 0.2}}))
    with pytest.raises(ConfigError, match="gs_on"):
        load_config(p)


def test_card_mode_needs_rects(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"reference": {"mode": "card"}}))
    with pytest.raises(ConfigError, match="white_rect"):
        load_config(p)


def test_card_rect_inside_frame(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"reference": {"mode": "card", "white_rect": [0, 0, 700, 20],
                                           "black_rect": [0, 20, 20, 40]}}))
    with pytest.raises(ConfigError, match="inside"):
        load_config(p)


def test_roi_snapped_to_16(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"grid": {"roi": [3, 5, 635, 475]}}))
    assert load_config(p)["grid.roi"] == [0, 0, 640, 480]


def test_wrong_type_rejected(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"white": {"n_on": "four"}}))
    with pytest.raises(ConfigError, match="n_on"):
        load_config(p)


def test_missing_file():
    with pytest.raises(ConfigError, match="not found"):
        load_config("/nonexistent/cfg.yaml")


def test_shipped_default_yaml_equals_defaults():
    assert load_config(ROOT / "configs" / "default.yaml").data == DEFAULTS
