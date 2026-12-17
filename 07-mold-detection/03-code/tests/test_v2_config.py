import json

import pytest

from molddet2 import config as C


def test_defaults_load_and_tuned_keys_present():
    cfg = C.load_config()
    for k in C.TUNED_KEYS:
        assert cfg[k] > 0
    assert cfg["card.mode"] == "global"


def test_overlay_file_and_overrides(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("white:\n  k_w: 5\n")
    cfg = C.load_config(p, {"region.A_min": 900})
    assert cfg["white.k_w"] == 5 and cfg["region.A_min"] == 900
    assert cfg.with_values({"green.f_G": 0.2})["green.f_G"] == 0.2


def test_json_overlay(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"white": {"g_on": 300}}))
    assert C.load_config(p)["white.g_on"] == 300


@pytest.mark.parametrize("text", [
    "nosuch:\n  a: 1\n",                      # unknown section
    "white:\n  nosuch: 1\n",                  # unknown key
    "white:\n  k_w: high\n",                  # wrong type
    "green:\n  s_min: 2\n",                   # out of range
    "card:\n  mode: card\n",                  # card mode without rectangles
    "card:\n  mode: weird\n",
    "region:\n  span_min_h: 20\n",
    "gates:\n  lighting_ratio: 0.5\n",
    "references:\n  short_h: 100\n",
    "grid:\n  mask_rects: [[0, 0, 9999, 10]]\n",
    "green:\n  hue_lo: 300\n",
    "white:\n  off_factor: 2\n",
    "- a list\n- not a map\n",
    "::: not yaml [",
])
def test_invalid_config_is_refused(tmp_path, text):
    p = tmp_path / "bad.yaml"
    p.write_text(text)
    with pytest.raises(C.ConfigError):
        C.load_config(p)


def test_missing_file_refused(tmp_path):
    with pytest.raises(C.ConfigError):
        C.load_config(tmp_path / "nope.yaml")


def test_every_default_is_tagged():
    """Design: no hard-coded tunables; every line in defaults.yaml names its tier."""
    import re
    tags = ("[TUNED]", "[FORMAT]", "[JUDGE]", "[GUESS]", "[SITE]")
    for line in C.DEFAULTS_PATH.read_text().splitlines():
        if re.match(r"^\s+\w+:\s+\S", line) and not line.strip().startswith("#"):
            assert any(t in line for t in tags), line


def test_only_five_tuned():
    import re
    text = C.DEFAULTS_PATH.read_text()
    assert len(re.findall(r"^\s+\w+:.*# \[TUNED\]", text, re.M)) == len(C.TUNED_KEYS) == 5
