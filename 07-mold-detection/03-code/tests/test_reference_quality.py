import datetime as dt
import json

import numpy as np

from molddet.config import load_config
from molddet.quality import (check_dark, check_duplicate, check_fog, check_lighting,
                             check_lowvalid, check_tint, check_watering, global_jump_fraction)
from molddet.reference import bed_median, global_offsets, patch_mean, read_card, tint_index

CFG = load_config(None)


def _card_cfg(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"reference": {"mode": "card", "white_rect": [0, 0, 20, 20],
                                           "black_rect": [20, 0, 40, 20]}}))
    return load_config(p)


def test_patch_mean_trims_outliers():
    rgb = np.full((20, 20, 3), 100, np.uint8)
    rgb[0, :4] = 255
    plain = patch_mean(rgb, (0, 0, 20, 20), 0.0, CFG)
    trimmed = patch_mean(rgb, (0, 0, 20, 20), 0.10, CFG)
    assert trimmed[0] < plain[0]
    assert np.allclose(trimmed, (100 / 255) ** 2.2, rtol=1e-4)


def test_read_card_gains_make_white_unity(tmp_path):
    cfg = _card_cfg(tmp_path)
    rgb = np.zeros((40, 40, 3), np.uint8)
    rgb[0:20, 0:20] = (200, 180, 160)
    rgb[0:20, 20:40] = (20, 20, 20)
    card = read_card(rgb, cfg)
    np.testing.assert_allclose(card.gains * card.white, 1.0, rtol=1e-5)
    assert 0 < card.veil < 0.1


def test_tint_index_neutral_and_green():
    assert abs(tint_index(np.array([0.5, 0.5, 0.5]))) < 1e-9
    assert tint_index(np.array([0.3, 0.6, 0.3])) > 0.5


def test_global_offsets_median_ignores_active():
    L = np.zeros((4, 4, 3))
    L[0, 0] = 5.0
    L += np.array([0.1, 0.0, -0.1])
    valid = np.ones((4, 4), bool)
    active = np.zeros((4, 4), bool)
    active[0, 0] = True
    o = global_offsets(L, valid, active)
    np.testing.assert_allclose(o, [0.1, 0.0, -0.1])


def test_bed_median_uses_valid_only():
    mu = np.ones((2, 2, 3)) * 0.2
    mu[0, 0] = 5
    valid = np.array([[False, True], [True, True]])
    np.testing.assert_allclose(bed_median(mu, valid), 0.2)


def test_check_dark_and_duplicate():
    mu = np.full((3, 3, 3), 0.001)
    valid = np.ones((3, 3), bool)
    assert check_dark(mu, valid, None, CFG) == "REJECT_DARK"
    assert check_dark(mu * 100, valid, None, CFG) is None
    assert check_dark(mu * 100, valid, np.array([0.01] * 3), CFG) == "REJECT_DARK"
    a = np.random.default_rng(0).random((3, 3, 3))
    assert check_duplicate(a, a.copy(), CFG) == "REJECT_DUPLICATE"
    assert check_duplicate(a, a + 0.01, CFG) is None
    assert check_duplicate(a, None, CFG) is None


def test_check_tint_lighting_fog_lowvalid():
    assert check_tint(0.5, 0.0, CFG) == "REJECT_TINT"
    assert check_tint(0.1, 0.0, CFG) is None
    assert check_lighting(np.array([0.0, 0.1, 0.8]), CFG) == "REJECT_LIGHTING"
    assert check_lighting(np.array([0.0, 0.1, -0.5]), CFG) is None
    assert check_fog(0.1, 0.0, CFG) == "REJECT_FOG"
    assert check_fog(None, -0.5, CFG) == "REJECT_FOG"
    assert check_fog(0.01, -0.1, CFG) is None
    assert check_lowvalid(0.5, CFG) == "REJECT_LOWVALID"
    assert check_lowvalid(0.9, CFG) is None


def test_check_watering_window():
    t0 = dt.datetime(2026, 1, 1, 12)
    assert check_watering(t0 + dt.timedelta(hours=1), t0 + dt.timedelta(hours=3)) == "SUPPRESSED_WATERING"
    assert check_watering(t0 + dt.timedelta(hours=4), t0 + dt.timedelta(hours=3)) is None
    assert check_watering(t0, None) is None


def test_global_jump_fraction():
    L = np.zeros((4, 4, 3))
    prev = np.zeros((4, 4, 3))
    L[:2] += 0.3
    valid = np.ones((4, 4), bool)
    assert np.isclose(global_jump_fraction(L, prev, valid, CFG), 0.5)
    assert global_jump_fraction(L, None, valid, CFG) == 0.0
