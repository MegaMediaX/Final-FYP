import numpy as np
import pytest

from molddet2 import gates, machine as mc, mushroom, pixels, regions, system
from molddet2.config import load_config
from molddet2.regions import sustained, theil_sen
from molddet2.state import AlarmState

CFG = load_config()


def test_linearise_and_blocks():
    lut = pixels.linearise_lut(2.2)
    assert lut[0] == 0 and lut[255] == pytest.approx(1.0)
    assert pixels.blocks(np.ones((32, 48)), 16).shape == (2, 16, 3, 16)


def test_green_pixels_detect_green_not_brown():
    brown = np.tile(np.array([0.30, 0.20, 0.10]), (4, 4, 1))
    green = np.tile(np.array([0.10, 0.40, 0.10]), (4, 4, 1))
    assert not pixels.green_pixel_mask(brown, CFG).any()
    assert pixels.green_pixel_mask(green, CFG).all()


def test_theil_sen_and_sustained():
    t = np.arange(10.0)
    assert theil_sen(t, 3 * t + 1) == pytest.approx(3.0)
    assert np.isnan(theil_sen(t[:1], t[:1]))
    assert sustained(500, 600, 400) and not sustained(500, 100, 400) and not sustained(float("nan"), 600, 400)


def test_growth_needs_points():
    ts = np.arange(0, 24 * 3600, 3600.0)
    a = 100 + 50 * ts / 3600
    g1, g2, g24 = regions.growth(ts, a, ts[-1], CFG)
    assert g1 == pytest.approx(g2, rel=0.05) and g24 == pytest.approx(1200, rel=0.05)
    assert all(np.isnan(x) for x in regions.growth(ts[:3], a[:3], ts[2], CFG))


def test_components_and_dilate():
    m = np.zeros((10, 10), bool)
    m[1:3, 1:3] = True
    m[7:9, 7:9] = True
    lab, n = regions.components(m)
    assert n == 2 and regions.dilate1(m).sum() > m.sum()


def _frame(valid_share=1.0):
    return np.full((6, 8, 3), 0.4), np.ones((6, 8), bool)


def test_dark_duplicate_lowvalid_fog_tint_lighting_gates():
    m, v = _frame()
    assert gates.check_dark(m * 0.01, v, None, CFG) == "REJECT_DARK"
    assert gates.check_dark(m, v, np.array([0.01, 0.4, 0.4]), CFG) == "REJECT_DARK"
    assert gates.check_dark(m, v, None, CFG) is None
    assert gates.check_duplicate(m, m.copy(), CFG) == "REJECT_DUPLICATE"
    assert gates.check_duplicate(m, None, CFG) is None
    assert gates.check_lowvalid(v & False, v, CFG) == "REJECT_LOWVALID"
    assert gates.check_fog(0.5, None, CFG) == "REJECT_FOG" and gates.check_fog(0.2, 0.0, CFG) == "REJECT_FOG"
    assert gates.check_fog(0.05, 0.04, CFG) is None
    assert gates.check_tint(0.3, 0.0, CFG) == "REJECT_TINT" and gates.check_tint(0.01, 0.0, CFG) is None
    w = np.array([0.8, 0.8, 0.8])
    assert gates.check_lighting(w * 2, w, CFG) == "REJECT_LIGHTING" and gates.check_lighting(w, w, CFG) is None
    assert gates.gross_lighting(w * 5, w, CFG) and not gates.gross_lighting(w, w, CFG)


def test_global_event_and_agreement_and_watering():
    m, v = _frame()
    assert gates.global_event_fraction(m * 2, m, v, CFG) == 1.0
    assert gates.global_event_fraction(m, m, v, CFG) == 0.0
    assert gates.global_event_fraction(m, m, v & False, CFG) == 0.0
    assert gates.frames_agree(m, m * 1.01, v, CFG) and not gates.frames_agree(m, m * 1.5, v, CFG)
    assert gates.watering_onset(m * 0.8, m, v, CFG) and not gates.watering_onset(m, m, v, CFG)
    assert not gates.watering_onset(m, m, v & False, CFG)
    assert gates.watering_recovered(m, v, np.array([0.4] * 3), CFG)
    assert not gates.watering_recovered(m * 0.7, v, np.array([0.4] * 3), CFG)
    assert not gates.watering_recovered(m, v & False, np.array([0.4] * 3), CFG)


def test_machine_flags_after_n_on_and_clears_after_n_off():
    m = mc.new_machine()
    H = 3600.0
    for k in range(3):
        m = mc.advance(m, True, False, k * H, CFG)
    assert m["state"] == mc.FLAGGED and m["since"] is not None
    for k in range(5):
        m = mc.advance(m, False, True, (4 + k) * H, CFG)
    assert m["state"] == mc.FLAGGED               # hysteresis: needs n_off = 6
    m = mc.advance(m, False, True, 10 * H, CFG)
    assert m["state"] == mc.CLEAR


def test_machine_requires_span_and_ignores_band():
    m = mc.new_machine()
    for k in range(3):                              # three ON frames inside one hour: span < span_min
        m = mc.advance(m, True, False, k * 100.0, CFG)
    assert m["state"] == mc.WATCH
    m2 = mc.advance(m, False, False, 4000.0, CFG)   # hysteresis band freezes
    assert m2["state"] == mc.WATCH and m2["on"] == m["on"]
    m3 = mc.advance(m, False, True, 4000.0, CFG)
    assert m3["state"] == mc.CLEAR


def test_system_alarm_latch_and_priority():
    a = system.update_alarm(AlarmState(), ["WATCH"], 0.0, False, CFG)
    assert not a.latched
    a = system.update_alarm(a, ["WHITE_ANOMALY"], 10.0, False, CFG)
    assert a.latched and a.type == "white" and a.active
    a = system.update_alarm(a, ["GREEN_MOLD", "WHITE_ANOMALY"], 20.0, False, CFG)
    assert a.type == "green" and a.since == 10.0
    a = system.update_alarm(a, [], 30.0, False, CFG)
    assert a.latched and not a.active                 # latched until ack
    assert not system.update_alarm(a, [], 40.0, True, CFG).latched
    assert system.camera_status(a, "", False, False) == "ALARM_GREEN"
    assert system.camera_status(AlarmState(), "card", True, False) == "DEGRADED"
    assert system.camera_status(AlarmState(), "", True, False) == "WATCH"
    assert system.camera_status(AlarmState(), "", False, True) == "BASELINE_BUILDING"
    assert system.camera_status(AlarmState(), "", False, False) == "OK"
    assert system.combine_status(["OK", "ALARM_WHITE", "WATCH"]) == "ALARM_WHITE"
    assert system.combine_status([]) == "OK"
    assert system.recommended_action("DEGRADED", "clean or replace reference card") == "clean_or_replace_card"
    assert system.recommended_action("ALARM_GREEN") == "inspect_and_remove_patch"
    assert system.recommended_action("OK") == "none"


def test_mushroom_compact_sharp_cap_is_found():
    yy, xx = np.mgrid[:60, :60]
    cap = ((xx - 30) ** 2 + (yy - 30) ** 2 <= 10 ** 2).astype(float) * 0.5 + 0.2   # sharp-edged disc
    comps = mushroom.cap_components(cap, 0.4, 1.0, CFG.with_values({"mushroom.diameter_min_mm": 10}))
    assert len(comps) == 1
    flat = np.full((60, 60), 0.2)
    assert mushroom.cap_components(flat, 0.4, 1.0, CFG) == []


def test_mushroom_diffuse_blob_rejected():
    yy, xx = np.mgrid[:80, :80]
    blob = 0.2 + 0.4 * np.exp(-(((xx - 40) ** 2 + (yy - 40) ** 2) / 200.0))      # soft Gaussian, no sharp rim
    assert mushroom.cap_components(blob, 0.4, 1.0, CFG) == []
