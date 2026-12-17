"""v2.2 fixes (v2-bugs-v3.md): C0 guard crash and per-frame isolation, C2 watering gaps vs rate windows, C6b soft cobweb.
Written to fail first. Frames go straight to detector.process_frame (small hand-made frames, no CAM data)."""
import logging

import numpy as np
import pytest

from molddet2 import analysis, detector, regions as rg, system
from molddet2.state import AlarmState
from tests.test_v21_fixes import ALL, CARD, CFG, FRUIT, GEO, H, T0, _caps, drive
from tests.v2_helpers import GREEN, WHITE, disc


# ---- C0: guard crash ------------------------------------------------------------------------------------------------

def _two_patches(i):
    """A fast growing round patch (rejected by the guard) next to a second, small white patch."""
    if i < 40:
        return ()
    return [(disc(300, 240, 14 + 0.9 * (i - 40)), WHITE, 0.85), (disc(110, 400, 24), WHITE, 0.85)]


def _two_patches_swapped(i):
    if i < 40:
        return ()
    return [(disc(120, 100, 14 + 0.9 * (i - 40)), WHITE, 0.85), (disc(530, 400, 24), WHITE, 0.85)]


@pytest.mark.parametrize("patch", [_two_patches, _two_patches_swapped])
def test_guard_handles_a_rejected_region_next_to_another_region(patch):
    res, _, _ = drive(CARD, 100, patch, events=FRUIT)
    assert len(res) == 100
    assert not any(r.status == "REJECT_ERROR" for r in res), [r.message for r in res if r.status == "REJECT_ERROR"]


# ---- C0: one bad frame never kills the run ---------------------------------------------------------------------------

def test_exception_in_one_frame_is_degraded_logged_and_the_run_continues(monkeypatch, caplog):
    real = analysis.analyse
    calls = {"n": 0}

    def flaky(state, fd, geo, cfg):
        calls["n"] += 1
        if calls["n"] == 5:
            raise ValueError("boom")
        return real(state, fd, geo, cfg)

    monkeypatch.setattr(detector, "analyse", flaky)
    with caplog.at_level(logging.ERROR):
        res, state, _ = drive(CARD, 12)
    assert len(res) == 12
    bad = [r for r in res if r.status == "REJECT_ERROR"]
    assert len(bad) == 1
    assert bad[0].system_status == "DEGRADED" and bad[0].degraded
    assert "FRAME_ERROR" in bad[0].message and "ValueError" in bad[0].message and "boom" in bad[0].message
    assert any("boom" in r.getMessage() or "boom" in str(r.exc_info) for r in caplog.records)
    assert res[-1].status == "OK" and state.last_t == T0 + 11 * H      # the later frames were still processed


def test_frame_error_never_hides_a_latched_alarm(monkeypatch):
    patch = lambda i: [(disc(300, 200, 6 + 0.5 * max(i - 20, 0)), GREEN, 0.9)] if i >= 20 else ()
    res, state, _ = drive(CARD, 70, patch, events=FRUIT)
    assert state.alarm.latched
    monkeypatch.setattr(detector, "analyse", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")))
    res2, _, _ = drive(CARD, 3)       # fresh state: sanity that errors do not escape
    assert all(r.status in ("REJECT_ERROR", "REJECT_DUPLICATE") or r.status for r in res2)
    # the latched state itself: an error frame on a latched state keeps the alarm status
    st, r = detector.process_frame(state, CARD, GEO, np.zeros((480, 640, 3), np.uint8) + 100, state.last_t + H, "e.jpg")
    assert st.alarm.latched and r.system_status.startswith("ALARM")


# ---- C2: watering gaps do not starve the rate windows ----------------------------------------------------------------

def _daily(first_wet_hour):
    return lambda i: [(ALL, (0, 0, 0), 0.2)] if (i % 24) >= first_wet_hour else ()


def test_daily_watering_does_not_raise_rate_starved():
    res, _, _ = drive(CARD, 150, _daily(6), events=FRUIT)           # 6 OK frames, 18 h paused, every day
    assert sum(r.status == "SUPPRESSED_WATERING" for r in res) > 60
    assert not any("RATE_STARVED" in r.message for r in res)


def test_real_starvation_still_goes_degraded():
    from tests.v2_helpers import frame
    from molddet2.state import new_state
    state, out = new_state("CAM1", GEO), []
    for i in range(80):
        gain = 1.0 if i % 5 == 0 else 0.02                           # lighting rejects 4 of 5 frames: no watering pause
        state, r = detector.process_frame(state, CARD, GEO, frame(i, (), gain, card=(200, 12)), T0 + i * H, f"f{i}")
        out.append(r)
    assert any("RATE_STARVED" in r.message for r in out[-10:])


def test_growth_windows_span_watering_pauses():
    ts = np.array([0, 1, 2, 3, 4, 5, 24, 25, 26, 27, 28, 29, 48, 49, 50, 51, 52, 53.0]) * 3600.0
    a = ts / 3600.0 * 10.0                                          # linear growth 240 per day
    t = ts[-1]
    g1, g2, _ = rg.growth(ts, a, t, CFG)
    assert not np.isfinite(g1)                                      # wall clock: 6 h of data per 12 h half window...
    pauses = [[6 * 3600.0, 24 * 3600.0], [30 * 3600.0, 48 * 3600.0]]
    g1, g2, g24 = rg.growth(ts, a, t, CFG, pauses)
    assert np.isclose(g1, 240.0) and np.isclose(g2, 240.0) and np.isclose(g24, 240.0)   # slopes still per real day


def test_pause_axis_is_identity_without_pauses():
    ts = np.arange(30) * 3600.0
    a = np.arange(30) * 3.0
    assert rg.growth(ts, a, ts[-1], CFG) == rg.growth(ts, a, ts[-1], CFG, ())


def test_alarm_outranks_starved_degraded():
    alarm = AlarmState(True, "green", T0, True)
    assert system.camera_status(alarm, "RATE_STARVED: too few OK frames for growth rates", False, False) == "ALARM_GREEN"


def test_green_alarm_is_raised_while_rate_starved_under_daily_watering():
    patch = lambda i: ([(ALL, (0, 0, 0), 0.2)] if (i % 24) >= 6 else []) + (
        [(disc(300, 200, 6 + 0.5 * max(i - 80, 0)), GREEN, 0.9)] if i >= 80 else [])
    res, state, _ = drive(CARD, 140, patch, events=FRUIT)
    assert state.alarm.latched
    assert any(r.system_status.startswith("ALARM") for r in res)


# ---- C6b: soft-edged cobweb ------------------------------------------------------------------------------------------

YY, XX = np.mgrid[:480, :640]


def _soft_halo(ramp_px, grow, start=40):
    """Round white halo, smooth edge ramp `ramp_px`, radius growing `grow` px per frame (cobweb lookalike)."""
    def fn(i, rgb):
        if i < start:
            return rgb
        a = np.clip((10 + grow * (i - start) - np.hypot(XX - 300, YY - 240)) / ramp_px + 0.5, 0, 1) * 0.85
        out = rgb * (1 - a[..., None]) + np.array(WHITE) * a[..., None]
        out[:64, :112] = rgb[:64, :112]            # the card rectangles stay untouched
        return np.clip(out, 0, 255).astype(np.uint8)
    return fn


def _pm_frames(res):
    return [i for i, r in enumerate(res) if any(g.label == "PROBABLE_MUSHROOM" for g in r.regions)]


def test_softest_edge_below_the_synth_range_is_at_most_transient():
    """A 4 px ramp (4.2 mm) is sharper than any synthetic soft cobweb (5-15 mm): it may read as a cap for a few frames
    until its growth is measurable, but never in the last 30 frames."""
    res, _, _ = drive(CARD, 100, None, events=FRUIT, rgb_fn=_soft_halo(4, 0.7))
    pm = _pm_frames(res)
    assert len(pm) <= 6 and not [i for i in pm if i >= 70]


@pytest.mark.parametrize("ramp,grow", [(5, 0.7), (6, 0.7), (5, 0.3), (14, 0.7), (24, 0.7)])
def test_soft_cobweb_halo_is_never_probable_mushroom(ramp, grow):
    res, _, _ = drive(CARD, 100, None, events=FRUIT, rgb_fn=_soft_halo(ramp, grow))
    assert any(r.regions for r in res)                       # it is seen (WATCH), not lost
    assert _pm_frames(res) == []


def _synth_pins(i, rgb):
    """Pins with the synth generator's own cap geometry (synth.bed.cap_radius schedule, 1.2 px edge ramp, rmax 9-17 px),
    drawn in the white colour of the other fixtures (the generator's tan caps carry too much chroma for the white
    rule on this flat test bed): three caps at frame 40."""
    from synth.bed import cap_radius
    out = rgb.astype(np.float32)
    for x, rmax in ((200.0, 17.0), (300.0, 13.0), (400.0, 9.0)):
        r = cap_radius({"rmax": rmax, "t0": 40, "grow": 0.9}, i)
        if r >= 1.0:
            a = np.clip((r - np.hypot(XX - x, YY - 240.0)) / 1.2, 0, 1)[..., None] * 0.85
            out = out * (1 - a) + np.array(WHITE, np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


def test_synth_mushroom_pins_are_still_probable_mushroom():
    res, _, _ = drive(CARD, 90, None, events=FRUIT, rgb_fn=_synth_pins)
    pm = _pm_frames(res)
    # same frames as with the guard additions switched off, apart from the persistence delay (3 frames)
    assert len(pm) >= 20 and list(range(75, 90)) == pm[-15:]
    assert not any(r.system_status.startswith("ALARM") for r in res)


def test_real_caps_are_still_suppressed_after_the_mushroom_tightening():
    res, _, _ = drive(CARD, 80, _caps, events=FRUIT)
    assert 79 in _pm_frames(res)


def test_new_keys_are_in_config():
    assert CFG["mushroom.soft_rim_mm"] > 0 and CFG["mushroom.persist_frames"] >= 1
