"""Missing tests listed by code-review-v2 (M9): white rule, card gates, rate starvation, fallback, mushroom split."""
import numpy as np
import pytest

from molddet2 import refstore as rs, rules
from molddet2.config import load_config
from tests.v2_helpers import BED, CARD_CFG, WHITE, disc, run_frames

CFG = load_config()
CARD = CFG.with_values({"card.mode": "card", "card.white_rect": CARD_CFG["card"]["white_rect"],
                        "card.black_rect": CARD_CFG["card"]["black_rect"], "grid.mask_rects": CARD_CFG["grid"]["mask_rects"]})
CARDPX = (200, 12)
SHAPE = (6, 8)


def _ref(level=0.3):
    return np.full((*SHAPE, 3), level, np.float32)


def _white_ev(m, ref=None, sigma=0.02, exclude=None, cfg=CFG):
    ref = _ref() if ref is None else ref
    ok = np.ones(SHAPE, bool)
    return rules.white_evidence(m, ok, ref, np.full(SHAPE, sigma), np.zeros(SHAPE, bool) if exclude is None else exclude, cfg)


# ---- white rule (design 4.2): D, E, k_w sigma, neutrality, anchor latch ---------------------------------------------

def test_white_rule_needs_all_channels_neutrality_and_excess_over_bed():
    m = _ref().copy()
    m[2, 3] = 0.3 * np.exp(0.2)                                   # neutral brightening, all three channels +0.2
    assert _white_ev(m).cand[2, 3] and _white_ev(m).cand.sum() == 1
    one = _ref().copy()
    one[2, 3, 0] = 0.3 * np.exp(0.2)                              # one channel only: D is the min over channels
    assert not _white_ev(one).cand.any()
    tint = _ref().copy()
    tint[2, 3] = [0.3 * np.exp(0.8), 0.3 * np.exp(0.2), 0.3 * np.exp(0.2)]   # bright but saturated (reddish)
    assert not _white_ev(tint).cand[2, 3]
    small = _ref().copy()
    small[2, 3] = 0.3 * np.exp(0.5 * CFG["white.k_w"] * 0.02)     # below k_w sigma
    assert not _white_ev(small).cand.any()
    lit = _ref() * np.exp(0.3)                                    # whole bed brighter: excess over the bed median is 0
    assert not _white_ev(lit).cand.any()


def test_white_anchor_latch_holds_then_releases():
    m = _ref().copy()
    m[2, 3] = 0.3 * np.exp(0.2)
    ev = _white_ev(m)
    ok, none = np.ones(SHAPE, bool), np.zeros(SHAPE, bool)
    act, anchor = rules.white_update(ev, m, ok, _ref(), none, np.zeros((*SHAPE, 3), np.float32), CFG)
    assert act[2, 3] and anchor[2, 3, 0] == pytest.approx(0.3)
    drifted_ref = _ref(0.33)                                      # the reference creeps; the frozen anchor must not
    still = m.copy()
    still[2, 3] = 0.3 * np.exp(0.12)                              # still above k_w/2 sigma against the anchor
    act2, anchor2 = rules.white_update(_white_ev(still, drifted_ref), still, ok, drifted_ref, act, anchor, CFG)
    assert act2[2, 3] and anchor2[2, 3, 0] == pytest.approx(0.3)
    gone = _ref()
    act3, _ = rules.white_update(_white_ev(gone), gone, ok, _ref(), act2, anchor2, CFG)
    assert not act3.any()


def test_noise_sigma_floor_and_measurement():
    ring = rs.empty_ring(SHAPE)
    ok, zero = np.ones(SHAPE, bool), np.zeros(SHAPE, np.float32)
    rng = np.random.default_rng(1)
    for h in range(30):
        m = (_ref() * np.exp(rng.normal(0, 0.1, (*SHAPE, 3)))).astype(np.float32)
        ring = rs.append(ring, h * 3600.0, m, ok, zero, zero, rs.card_row(None, None, None), CFG)
    sig = rules.noise_sigma(ring, _ref(), 29 * 3600.0, CFG)
    assert sig.min() >= CFG["white.sigma_floor"] and sig.mean() > 0.05          # measured noise replaces the floor
    assert (rules.noise_sigma(rs.empty_ring(SHAPE), _ref(), 0.0, CFG) == CFG["white.sigma_floor"]).all()


# ---- card gates in the pipeline (card mode only) ---------------------------------------------------------------------

def test_fog_tint_and_lighting_gates_reject_single_frames(tmp_path):
    def card(i):
        return {20: (200, 90), 26: ((200, 235, 200), 12)}.get(i, CARDPX)
    gain = lambda i: 0.45 if i == 32 else 1.0
    _, run = run_frames(tmp_path, 40, CARD, card=card, gain_fn=gain)
    st = [r.status for r in run.results["CAM1"]]
    assert (st[20], st[26], st[32]) == ("REJECT_FOG", "REJECT_TINT", "REJECT_LIGHTING")
    assert st[21] == st[27] == st[33] == "OK" and st[-1] == "OK"


def test_awb_style_chroma_shift_does_not_fail_the_card(tmp_path):
    shift = lambda i: ((200, 207, 200), 12) if i >= 15 else CARDPX        # about 3 % green gain step, AWB on
    _, run = run_frames(tmp_path, 30, CARD, card=shift)
    assert all(r.card_status.startswith("OK") for r in run.results["CAM1"] if r.status == "OK")


# ---- rate starvation -------------------------------------------------------------------------------------------------

def test_rate_starvation_goes_degraded(tmp_path):
    gain = lambda i: 1.0 if i % 5 == 0 else 0.02             # one OK frame in five
    _, run = run_frames(tmp_path, 75, CARD, card=CARDPX, gain_fn=gain)
    last_ok = [r for r in run.results["CAM1"] if r.status == "OK"][-1]
    assert last_ok.system_status == "DEGRADED" and "RATE_STARVED" in last_ok.message
    early = [r for r in run.results["CAM1"] if r.status == "OK"][2]
    assert "RATE_STARVED" not in early.message                # needs 24 h of starvation first


# ---- fallback: card fails, alarms downgrade to WATCH -----------------------------------------------------------------

def test_failed_card_falls_back_and_never_alarms(tmp_path):
    from PIL import Image
    import pathlib
    patch = lambda i: [(disc(300, 200, 12 + max(i - 55, 0)), (60, 140, 55), 0.9)] if i >= 55 else ()
    fr, _ = run_frames(tmp_path, 90, CARD, patch, card=CARDPX)
    dirty = tmp_path / "dirty"
    dirty.mkdir()
    for k, p in enumerate(sorted(fr.glob("*.jpg"))):
        a = np.array(Image.open(p))
        if k >= 40:
            a[10:50, 10:30] = 60                                   # half of the white patch soiled
        Image.fromarray(a).save(dirty / p.name, quality=95)
    from molddet2.pipeline import run_pipeline
    run = run_pipeline(CARD, dirty, tmp_path / "dout", write_images=False)
    res = run.results["CAM1"]
    assert "FAIL" in res[50].card_status and any("fallback" in r.card_status for r in res if r.status == "OK")
    assert not any(r.flagged_regions for r in res[40:]) and not any(r.system_status.startswith("ALARM") for r in res[40:])


# ---- mushroom split in the pipeline -----------------------------------------------------------------------------------

FRUIT = [("2026-01-01 00:00:00", "casing"), ("2026-01-01 00:00:00", "pinning")]


def _caps(i):
    """Three compact, sharp-edged caps (radius 20 px) that grow in over 10 frames and then stay."""
    if i < 40:
        return ()
    r = min(6 + 2 * (i - 40), 20)
    return [(disc(x, 240, r), WHITE, 0.85) for x in (200, 260, 320)]


@pytest.mark.parametrize("cfg,card", [(CARD, CARDPX), (CFG, None)])
def test_sharp_caps_are_probable_mushrooms_not_alarms(tmp_path, cfg, card):
    _, run = run_frames(tmp_path, 80, cfg, _caps, events=FRUIT, card=card)
    last = run.results["CAM1"][-1]
    assert last.status == "OK" and last.stage == "fruiting"
    assert any(r.label == "PROBABLE_MUSHROOM" for r in last.regions)
    assert not any(r.system_status.startswith("ALARM") for r in run.results["CAM1"])


def test_diffuse_halo_around_caps_still_flags(tmp_path):
    def halo(i):
        base = list(_caps(i))
        if i >= 45:
            base.append((disc(260, 240, 40 + 3 * (i - 45)), WHITE, 0.45))     # soft, growing white mat around the caps
        return base
    _, run = run_frames(tmp_path, 110, CARD.with_values({"white.alarm_policy": "alarm"}), halo, events=FRUIT, card=CARDPX)
    assert run.results["CAM1"][-1].system_status == "ALARM_WHITE"


def test_fallback_pixel_image_is_in_the_same_units_as_subcell_values(tmp_path):
    """Review H3: outside card mode the pixel image used for the mushroom mask must share the scale of `m`."""
    from molddet2 import detector, pixels as px
    from molddet2.geometry import build_geometry
    from tests.v2_helpers import frame
    _, run = run_frames(tmp_path, 60, CFG)
    state, geo = run.states["CAM1"], build_geometry(CFG)
    stats = px.subcell_stats(frame(999), CFG, geo.roi)
    t = float(state.ring.t[-1]) + 3600.0
    m, m_pix, m_green, ref_ok = detector._normalise(stats, state, t, None, False, stats.valid, CFG)
    assert ref_ok
    block_mean = px.blocks(m_pix, geo.sub).mean(axis=(1, 3))
    assert np.allclose(block_mean, m, rtol=0.05)
    assert not np.allclose(m_green, m_pix, rtol=0.2)         # the green hue test keeps its own gray-world image
