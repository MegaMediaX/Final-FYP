"""v2.1 fix plan (05-reports/diagnosis-cobweb-suppression.md section 4, items 1-6 and 8). Written to fail first.

Frames are fed straight to detector.process_frame (no JPEG round trip), so these tests are small and fast."""
import numpy as np
import pytest

from molddet2 import detector, events as ev, gates, refstore as rs, system
from molddet2.analysis import _label
from molddet2.config import load_config
from molddet2.geometry import build_geometry
from molddet2.ingest import Event
from molddet2.state import new_state
from tests.v2_helpers import BED, GREEN, WHITE, disc, frame

H = 3600.0
T0 = 1_780_000_000.0
CFG = load_config()
CARD = CFG.with_values({"card.mode": "card", "card.white_rect": [10, 10, 50, 50], "card.black_rect": [60, 10, 100, 50],
                        "grid.mask_rects": [[0, 0, 112, 64]]})
GEO = build_geometry(CARD)
ALL = np.ones((480, 640), bool)
CASING = [(0.0, "casing")]
FRUIT = [(0.0, "casing"), (0.0, "pinning")]


def drive(cfg, n, patch=None, card=lambda i: (200, 12), events=(), rgb_fn=None, gain=None):
    """Feed n hourly frames; returns (list of FrameResult, final state, per-frame states)."""
    state, out, states = new_state("CAM1", GEO), [], []
    pend = sorted(events)
    for i in range(n):
        t = T0 + i * H
        while pend and T0 + pend[0][0] * H <= t:
            e = pend.pop(0)
            state = ev.apply_event(state, Event(T0 + e[0] * H, "CAM1", e[1], ""), GEO, cfg)
        rgb = frame(i, patch(i) if patch else (), gain(i) if gain else 1.0, card=card(i) if card else None)
        if rgb_fn:
            rgb = rgb_fn(i, rgb)
        state, res = detector.process_frame(state, cfg, GEO, rgb, t, f"f{i}.jpg")
        out.append(res)
        states.append(state)
    return out, state, states


def darken(a0, a1, alpha=0.2):
    return lambda i: [(ALL, (0, 0, 0), alpha)] if a0 <= i < a1 else ()


# ---- item 1: PAUSED_WATERING instead of DEGRADED -------------------------------------------------------------------

def test_expected_watering_pause_is_paused_not_degraded():
    res, _, _ = drive(CARD, 62, darken(30, 46))                      # 16 h suppressed, stale limit is 6 h
    sup = [r for r in res if r.status == "SUPPRESSED_WATERING"]
    assert len(sup) >= 10
    assert {r.system_status for r in sup} == {"PAUSED_WATERING"}
    assert "DEGRADED" not in {r.system_status for r in res}
    assert res[-1].system_status != "PAUSED_WATERING" and res[-1].action == "none"
    assert all(not r.degraded for r in sup)


def test_stale_timer_does_not_fire_inside_the_pause_but_does_after_it():
    st = new_state("CAM1", GEO).but(last_ok_t=T0, wet_start=T0 + 1 * H)
    assert detector._degraded_reason(st, T0 + 20 * H, CFG) == ""     # inside max_hours (24 h)
    assert "no OK frame" in detector._degraded_reason(st, T0 + 26 * H, CFG)
    assert "no OK frame" in detector._degraded_reason(st.but(wet_start=None), T0 + 20 * H, CFG)


def test_camera_status_paused_ranks_below_watch_and_degraded():
    from molddet2.state import AlarmState
    a = AlarmState()
    assert system.camera_status(a, "", False, False, paused=True) == "PAUSED_WATERING"
    assert system.camera_status(a, "", True, False, paused=True) == "WATCH"
    assert system.camera_status(a, "card", False, False, paused=True) == "DEGRADED"
    assert system.combine_status(["PAUSED_WATERING", "OK"]) == "PAUSED_WATERING"
    assert system.combine_status(["PAUSED_WATERING", "DEGRADED"]) == "DEGRADED"
    assert system.recommended_action("PAUSED_WATERING") == "none"


# ---- item 2: one-sided recovery ------------------------------------------------------------------------------------

def test_recovery_is_one_sided():
    m, v = np.full((4, 4, 3), 0.4, np.float32), np.ones((4, 4), bool)
    pre = np.array([0.4] * 3)
    assert gates.watering_recovered(m * 1.30, v, pre, CFG)           # brighter than before: recovered
    assert gates.watering_recovered(m * 0.97, v, pre, CFG)           # within the 5 % band
    assert not gates.watering_recovered(m * 0.90, v, pre, CFG)       # still darker than the band
    assert not gates.watering_recovered(m * np.array([1.3, 0.9, 1.3], np.float32), v, pre, CFG)   # one channel dark


def test_watering_ends_when_the_bed_brightens_past_its_pre_level():
    dark_then_bright = lambda i: ([(ALL, (0, 0, 0), 0.2)] if 30 <= i < 34 else
                                  [(ALL, (255, 255, 255), 0.06)] if i >= 34 else ())
    res, st, _ = drive(CARD, 60, dark_then_bright)
    n_sup = sum(r.status == "SUPPRESSED_WATERING" for r in res)
    assert 2 <= n_sup <= 8 and st.reanchors == 0 and res[-1].status == "OK"      # old rule: 24 h timeout


# ---- item 3: fog before card health; no fallback frames in references ----------------------------------------------

def _foggy_dirty_card(i, rgb):
    if i >= 36:
        rgb[10:50, 10:30] = 120        # half of the white patch much darker: uniformity fails
        rgb[10:50, 60:100] = 70        # black patch lifted: veil about 0.3, far above the fog limit
    return rgb


def test_fog_is_checked_before_card_health():
    res, st, _ = drive(CARD, 40, rgb_fn=_foggy_dirty_card)
    assert [r.status for r in res[36:]] == ["REJECT_FOG"] * 4        # old order: card FAIL -> fallback analysis
    assert st.reanchors == 0


def _dirty_card(i, rgb):
    if 36 <= i < 41:
        rgb[10:50, 10:30] = 60        # non-uniform white patch: card health fails, no fog
    return rgb


def test_fallback_frames_never_enter_the_references():
    res, st, _ = drive(CARD, 46, rgb_fn=_dirty_card)
    fb = [i for i in range(36, 41) if res[i].status == "OK"]
    assert fb and all("fallback" in res[i].card_status for i in fb)  # analysed (WATCH only) ...
    for i in fb:
        assert T0 + i * H not in set(st.ring.t)                      # ... but not stored
    assert not np.isin(st.ring.t, [T0 + i * H for i in range(36, 41)]).any()
    assert np.isfinite(st.ring.card[:, 0]).all()                     # every stored frame had a healthy card


# ---- item 4: gate reference from all valid card readings -----------------------------------------------------------

def test_gate_reference_uses_card_history_not_only_ok_frames():
    hist = [[T0 + i * H, 0.4 + 0.1 * (i % 2), 0.4, 0.4, 0.05, 0.0] for i in range(12)]
    empty = new_state("CAM1", GEO).ring
    ref = rs.gate_reference(empty, T0 + 12 * H, CFG, hist)
    assert ref is not None and ref["white"][0] == pytest.approx(0.45, abs=0.06)
    assert rs.gate_reference(empty, T0 + 12 * H, CFG) is None        # ring alone has nothing
    assert rs.gate_reference(empty, T0 + 80 * H, CFG, hist) is None  # window is 24 h


def test_suppressed_frames_feed_the_card_history():
    res, st, _ = drive(CARD, 50, darken(30, 46))
    n_sup = sum(r.status == "SUPPRESSED_WATERING" for r in res)
    assert n_sup >= 10 and len(st.card_hist) >= 24                   # 24 h of readings
    sup_t = [T0 + i * H for i, r in enumerate(res) if r.status == "SUPPRESSED_WATERING"]
    hist_t = {h[0] for h in st.card_hist}
    assert sum(t in hist_t for t in sup_t) >= 8 and not set(sup_t) & set(st.ring.t)


def test_lighting_swing_during_watering_does_not_reject_lighting():
    """Card white sweeps 230 -> 180 while the bed is dark (no OK frames): a reference built from the OK frames before
    the watering alone sits one phase away from the end of the sweep and would reject it."""
    level = lambda i: 230 if i < 20 else max(230 - 2.5 * (i - 20), 180)
    res, _, _ = drive(CARD, 62, darken(20, 44), card=lambda i: (level(i), 12))
    assert "REJECT_LIGHTING" not in {r.status for r in res}


# ---- item 5: green keeps running during the pause ---------------------------------------------------------------

def _green_in_pause(i):
    dark = [(ALL, (0, 0, 0), 0.2)] if 30 <= i < 54 else []
    return dark + ([] if i < 32 else [(disc(300, 200, 12 + (i - 32)), GREEN, 0.9)])


def test_green_alarm_is_raised_during_a_watering_pause():
    res, st, _ = drive(CARD, 80, _green_in_pause, events=CASING)
    paused_alarm = [r for r in res if r.status == "SUPPRESSED_WATERING" and r.system_status == "ALARM_GREEN"]
    assert paused_alarm, [r.status for r in res[28:60]]
    first = next(i for i, r in enumerate(res) if r.system_status == "ALARM_GREEN")
    assert res[first].status == "SUPPRESSED_WATERING"


def test_pause_does_not_touch_white_state_or_references():
    res, _, states = drive(CARD, 54, _green_in_pause, events=CASING)
    sup = [i for i, r in enumerate(res) if r.status == "SUPPRESSED_WATERING"]
    assert sup
    before = states[sup[0] - 1]
    for i in sup:
        s = states[i]
        assert len(s.ring) == len(before.ring) and (s.white_active == before.white_active).all()
        assert s.table_white == before.table_white


def test_green_during_pause_can_be_switched_off():
    res, _, _ = drive(CARD.with_values({"watering.green_runs": False}), 80, _green_in_pause, events=CASING)
    assert not [r for r in res if r.status == "SUPPRESSED_WATERING" and r.system_status == "ALARM_GREEN"]


# ---- item 6: white is WATCH only -------------------------------------------------------------------------------

def _flagged_white_region():
    from molddet2 import machine as mc
    from molddet2.regions import Region
    z = np.zeros(GEO.sub_shape, bool)
    reg = Region("white", z, z, z.astype(float), 900.0, np.zeros(0), np.zeros(0))
    reg.state = mc.FLAGGED
    return reg


@pytest.mark.parametrize("stage", ["case_run", "fruiting", "unknown"])
def test_flagged_white_is_watch_in_every_stage_by_default(stage):
    st = new_state("CAM1", GEO)
    reg = _flagged_white_region()
    assert _label(reg, stage, st, T0, True, CFG) == "WATCH" and reg.extra.get("white_anomaly")
    alarm_cfg = CFG.with_values({"white.alarm_policy": "alarm"})
    assert _label(_flagged_white_region(), "fruiting", st, T0, True, alarm_cfg) == "WHITE_ANOMALY"


def test_white_policy_is_validated():
    from molddet2.config import ConfigError
    with pytest.raises(ConfigError):
        CFG.with_values({"white.alarm_policy": "sometimes"})


def _white_growth(i):
    return () if i < 40 else [(disc(300, 200, 8 + 1.5 * (i - 40)), WHITE, 0.85)]


def test_growing_white_patch_gives_a_white_anomaly_watch_never_an_alarm():
    res, _, _ = drive(CARD, 100, _white_growth, events=FRUIT)
    assert not any(r.system_status.startswith("ALARM") for r in res)
    assert not any(r.flagged_regions for r in res)
    msgs = [r.message for r in res if "white anomaly" in r.message]
    assert msgs and all(r.system_status in ("WATCH", "DEGRADED") for r in res if "white anomaly" in r.message)
    assert not any("cobweb" in r.message.lower() and r.system_status.startswith("ALARM") for r in res)


# ---- item 8: mushroom guard --------------------------------------------------------------------------------------

def _caps(i):       # the existing synthetic mushrooms: three sharp discs that grow in over 10 frames and stay
    if i < 40:
        return ()
    r = min(6 + 2 * (i - 40), 20)
    return [(disc(x, 240, r), WHITE, 0.85) for x in (200, 260, 320)]


def _round_patch_keeps_growing(i):
    """One round white patch with a sharp rim whose radius never stops growing (cobweb lookalike, about 1 mm/h)."""
    return () if i < 40 else [(disc(300, 240, 14 + 0.9 * (i - 40)), WHITE, 0.85)]


def _labels(res):
    return [{reg.label for reg in r.regions if reg.rule == "white"} for r in res]


def test_real_caps_still_read_as_probable_mushroom():
    res, _, _ = drive(CARD, 80, _caps, events=FRUIT)
    assert "PROBABLE_MUSHROOM" in _labels(res)[-1]
    assert not any(r.system_status.startswith("ALARM") for r in res)


def test_round_sharp_patch_that_keeps_growing_is_not_silently_a_mushroom():
    res, _, _ = drive(CARD, 100, _round_patch_keeps_growing, events=FRUIT)
    lab = _labels(res)
    tail = lab[-30:]
    assert not any("PROBABLE_MUSHROOM" in x for x in tail), tail
    assert any("WATCH" in x for x in tail)
    pm_frames = sum("PROBABLE_MUSHROOM" in x for x in lab)
    assert pm_frames <= 12      # a young small cap-sized patch may still be called a mushroom for a short while


def test_cap_growth_limit_is_in_config():
    assert CFG["mushroom.growth_max"] > 0 and CFG["mushroom.growth_diam_mm"] > 0
