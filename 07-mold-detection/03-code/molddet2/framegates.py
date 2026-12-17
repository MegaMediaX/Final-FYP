"""Gates that need detector state: card health and card gates, watering periods, global events and re-anchor."""
from __future__ import annotations

import numpy as np

from . import card as cd
from . import gates as gt
from . import refstore as rs
from .analysis import FrameData
from .config import Config
from .geometry import Geometry
from .refstore import HOUR, empty_ring
from .state import CamState, wipe_white


def install_obj(d: dict | None) -> cd.Install | None:
    if d is None:
        return None
    return cd.Install(np.array(d["white"]), tuple(d["chroma"]),
                      None if d["ratio12"] is None else np.array(d["ratio12"]))


def card_health(state: CamState, r: cd.CardReading | None, t: float, cfg: Config) -> tuple[CamState, bool, str]:
    """Health check (design 2.2). Returns (state, card usable, status text)."""
    if r is None:
        return state, False, "NONE"
    fails = cd.health_failures(r, install_obj(state.install), cfg)
    if fails:
        return state.but(card_bad_since=t if state.card_bad_since is None else state.card_bad_since), False, \
            "FAIL:" + ",".join(fails)
    state = state.but(card_bad_since=None)
    if state.install is None:
        i = cd.make_install(r)
        state = state.but(install={"white": i.white.tolist(), "chroma": list(i.chroma),
                                   "ratio12": None if i.ratio12 is None else i.ratio12.tolist()})
    return state, True, "OK"


def fog_gate(state: CamState, r: cd.CardReading, t: float, cfg: Config) -> str | None:
    """REJECT_FOG, run before the card health check (v2.1 item 3): fog also breaks patch uniformity, so a health
    check first hid every fogged frame as a card fault. Needs only the veil, which is valid on a non-uniform card."""
    ref = rs.gate_reference(state.ring, t, cfg, state.card_hist)
    return gt.check_fog(r.veil, None if ref is None else ref["veil"], cfg)


def card_gates(state: CamState, r: cd.CardReading, t: float, cfg: Config) -> tuple[str | None, CamState]:
    """TINT and LIGHTING against the 24 h gate reference (fog: see fog_gate); gross drift sets the DEGRADED flag."""
    inst = install_obj(state.install)
    state = state.but(gross=bool(inst is not None and gt.gross_lighting(r.white, inst.white, cfg)))
    ref = rs.gate_reference(state.ring, t, cfg, state.card_hist)
    status = None
    if ref is not None:
        status = gt.check_tint(r.tint, ref["tint"], cfg) or gt.check_lighting(r.white, ref["white"], cfg)
    return status, state


def _reanchor(state: CamState, geo: Geometry, ring=None) -> CamState:
    """Wipe white state and counters. `ring` is the new history (always built from valid frames); never empty-by-default."""
    s = wipe_white(state, geo)
    return s.but(ring=state.ring if ring is None else ring, pending=empty_ring(geo.sub_shape),
                 consec_global=0, starved_since=None, reanchors=state.reanchors + 1)


def _end_wet(state: CamState) -> CamState:
    return state.but(wet_start=None, wet_pre=None, wet_dark=False, wet_n=0)


def _watering(state: CamState, fd: FrameData, cfg: Config, geo: Geometry) -> tuple[str | None, CamState]:
    """Suppression period: logged or auto-detected; bounded (design 3.1, review C2). It ends on recovery after the
    bed was seen dark, after max_hours, or after confirm_frames when no darkening is visible / no pre level exists.
    A timeout keeps the stored history (no empty ring)."""
    t, m, valid = fd.t, fd.m, fd.valid
    if state.wet_start is not None:
        pre = None if state.wet_pre is None else np.array(state.wet_pre)
        rec = pre is not None and gt.watering_recovered(m, valid, pre, cfg)
        timeout = t - state.wet_start >= cfg["watering.max_hours"] * HOUR
        dark = state.wet_dark or (pre is not None and not rec)
        # Global mode has no card: the bed-referenced normalisation absorbs the darkening, so the bed is never seen
        # dark and a logged period ends at the first recovered frame (card modes wait to see the dip first).
        seen = state.wet_dark or cfg["card.mode"] == "global"
        if timeout:
            return None, _end_wet(_reanchor(state, geo) if not rec else state)
        if rec and seen:
            return None, _end_wet(state)
        if state.wet_n >= cfg["watering.confirm_frames"] and (pre is None or not (dark or seen)):
            return None, _end_wet(state)           # not a visible wetting: do not blind the detector
        return "SUPPRESSED_WATERING", state.but(wet_dark=dark, wet_n=state.wet_n + 1)
    short = rs.short_reference(state.ring, t, cfg)
    if short is not None and gt.watering_onset(m, short, valid, cfg):
        pre = rs.bed_median(short, np.isfinite(short).all(axis=-1)).tolist()
        return "SUPPRESSED_WATERING", state.but(wet_start=t, wet_pre=pre, wet_dark=True, wet_n=1)
    return None, state


def _global_event(state: CamState, fd: FrameData, cfg: Config, geo: Geometry) -> tuple[str | None, CamState, bool]:
    if cfg["card.mode"] == "card" and not fd.card_ok:
        # v2.1 item 3: fallback frames never enter a reference window (a re-anchor would seed the ring with them)
        return None, state.but(pending=empty_ring(geo.sub_shape), consec_global=0), False
    short = rs.short_reference(state.ring, fd.t, cfg)
    if short is None or gt.global_event_fraction(fd.m, short, fd.valid, cfg) <= cfg["gates.global_frac"]:
        return None, state.but(pending=empty_ring(geo.sub_shape), consec_global=0), False
    n = cfg["gates.reanchor_frames"]
    pend = rs.append(state.pending, fd.t, fd.m, fd.valid, fd.fg, np.zeros(geo.sub_shape, np.float32), fd.card_row, cfg)
    pend = type(pend)(*(a[-n:] for a in (pend.t, pend.m, pend.valid, pend.fg, pend.cap, pend.bm, pend.card)))
    agree = len(pend) >= n and all(
        gt.frames_agree(pend.m[i], pend.m[i + 1], pend.valid[i] & pend.valid[i + 1], cfg) for i in range(n - 1))
    if agree:
        return "GLOBAL_EVENT", _reanchor(state, geo, ring=pend), True
    return "GLOBAL_EVENT", state.but(pending=pend, consec_global=state.consec_global + 1), False


def dynamic_gates(state: CamState, fd: FrameData, cfg: Config, geo: Geometry) -> tuple[str, CamState, bool]:
    """WATERING then GLOBAL_EVENT. Returns (status, state, reanchored); status 'OK' means the frame proceeds."""
    status, state = _watering(state, fd, cfg, geo)
    if status:
        return status, state, False
    status, state, reanchored = _global_event(state, fd, cfg, geo)
    return status or "OK", state, reanchored
