"""Frame processing: ingest checks, card, gates (design 3), then the OK-frame analysis. One call per frame."""
from __future__ import annotations

import logging

import numpy as np

from . import card as cd
from . import gates as gt
from . import pixels as px
from . import refstore as rs
from .analysis import FrameData, analyse, analyse_green_only
from .config import Config
from .geometry import Geometry
from .refstore import HOUR
from .regions import valid_axis
from .framegates import card_gates, card_health, dynamic_gates, fog_gate
from .results import FrameResult
from .state import CamState
from .system import camera_status, recommended_action, update_alarm


NOTE_GLOBAL = "no card (global mode): alarms are WATCH only"
NOTE_NO_CASING = "no casing event logged: white alarms are WATCH only"
NOTE_PAUSED = "paused for watering (expected, not a fault)"
NOTE_WHITE = "white anomaly: inspect (cobweb, mycelium, pins or early Trichoderma cannot be told apart); not an alarm"


def _paused(state: CamState, t: float, cfg: Config) -> bool:
    """Inside a logged or auto-detected watering period that has not outlived watering.max_hours (v2.1 item 1)."""
    return state.wet_start is not None and t - state.wet_start <= cfg["watering.max_hours"] * HOUR


def _ok_share(state: CamState, t: float) -> float | None:
    recent = [s for x, s in state.recent if t - x <= 24 * HOUR]
    return None if not recent else sum(s == "OK" for s in recent) / len(recent)


LOG = logging.getLogger("molddet2")
PAUSE_KEEP_H = 72.0                    # the ring horizon: older pauses cannot matter to a rate window


def _track_pauses(state: CamState, t: float, status: str) -> list:
    """Watering-suppressed spans [prev frame, this frame], merged and pruned (v2.2 C2)."""
    keep = [[a, b] for a, b in state.pauses if b >= t - PAUSE_KEEP_H * HOUR]
    if status != "SUPPRESSED_WATERING":
        return keep
    a = t if state.last_t is None else state.last_t
    if keep and keep[-1][1] >= a - 1e-6:
        keep[-1] = [keep[-1][0], t]
    else:
        keep.append([a, t])
    return keep


def _starvation(state: CamState, t: float, cfg: Config) -> CamState:
    """Rate windows are 12 h of analysable time: expected watering pauses are skipped (v2.2 C2), so daily watering
    cannot starve them. Real starvation (fog, lighting, dark, card faults) still counts. Under 24 h of analysable
    history there is no verdict yet (warm-up)."""
    half, n = cfg["region.half_window_h"] * HOUR, cfg["starvation.min_points"]
    ts, tn = valid_axis(state.ring.t, state.pauses), float(valid_axis(t, state.pauses))
    if len(ts) == 0 or tn - ts[0] < 2 * half:
        return state.but(starved_since=None)
    starved = ((ts >= tn - 2 * half) & (ts < tn - half)).sum() < n or ((ts >= tn - half) & (ts <= tn)).sum() < n
    if not starved:
        return state.but(starved_since=None)
    return state.but(starved_since=t if state.starved_since is None else state.starved_since)


def _degraded_reason(state: CamState, t: float, cfg: Config) -> str:
    reasons = []
    if state.card_bad_since is not None and t - state.card_bad_since >= cfg["card.degraded_hours"] * HOUR:
        reasons.append("clean or replace reference card")
    if state.gross:
        reasons.append("gross lighting change since installation: check camera/lighting")
    if state.consec_global >= cfg["gates.degraded_global_frames"]:
        reasons.append("persistent global change: check camera/lighting")
    if state.starved_since is not None and t - state.starved_since > cfg["starvation.degraded_hours"] * HOUR:
        reasons.append("RATE_STARVED: too few OK frames for growth rates")
    if state.last_ok_t is not None and not _paused(state, t, cfg) and t - state.last_ok_t > cfg["alarm.stale_hours"] * HOUR:
        reasons.append(f"no OK frame for {(t - state.last_ok_t) / HOUR:.1f} h")
    return "; ".join(reasons)


def _finish(state: CamState, cfg: Config, geo: Geometry, t: float, name: str, status: str, *, ok: bool = False,
            regions=(), cells=None, info=None, card_status="NONE", cardr: cd.CardReading | None = None,
            reanchored: bool = False, mu: np.ndarray | None = None, valid_n: int = 0,
            fault: str = "") -> tuple[CamState, FrameResult]:
    """Common bookkeeping: recent list, last_ok, degraded reason, alarm and system status.
    `fault` (v2.2 C0) is a one-frame DEGRADED reason such as FRAME_ERROR; a latched alarm still outranks it."""
    info = info or {}
    recent = [[x, s] for x, s in state.recent if t - x <= 24 * HOUR] + [[t, status]]
    state = state.but(recent=recent, pauses=_track_pauses(state, t, status), last_t=t,
                      prev_mu=state.prev_mu if mu is None else mu,
                      last_ok_t=t if ok else state.last_ok_t, ack_pending=False if ok else state.ack_pending)
    state = _starvation(state, t, cfg) if ok else state
    degraded = "; ".join(x for x in (_degraded_reason(state, t, cfg), fault) if x)
    state = state.but(degraded=degraded)
    watch = any(r.label in ("WATCH", "PROBABLE_MUSHROOM") for r in regions)
    building = state.casing_fg is None or not info.get("ref_ok", len(state.ring) > 0)
    paused = _paused(state, t, cfg)
    system = camera_status(state.alarm, degraded, watch, building, paused)
    glob = cfg["card.mode"] == "global"
    if glob and card_status == "NONE":
        card_status = "GLOBAL_NO_CARD"
    notes = ([NOTE_GLOBAL] if glob else []) + ([NOTE_NO_CASING] if ok and info.get("stage") == "unknown" else [])
    notes += ([NOTE_PAUSED] if paused and not degraded else []) + (
        [NOTE_WHITE] if any(r.extra.get("white_anomaly") for r in regions) else [])
    message = "; ".join(x for x in [degraded, *notes] if x)
    res = FrameResult(
        state.camera, t, name, status, system, message, recommended_action(system, degraded), card_status,
        info.get("stage", "unknown"), info.get("days"), None if cardr is None else cardr.white,
        None if cardr is None else cardr.black, None if cardr is None else cardr.veil, info.get("ref_age_h"),
        reanchored, _ok_share(state, t), valid_n, int(state.green_active.sum()), int(state.white_active.sum()),
        tuple(regions), cells, state.alarm, geo.cell_shape, bool(degraded))
    return state, res


def _reject_early(state, cfg, geo, t, name, status):
    if status == "REJECT_ORDER":   # not processed: leaves last_t and all state untouched
        return state, FrameResult(state.camera, t, name, status, "OK", "", "none", cell_shape=geo.cell_shape)
    return _finish(state, cfg, geo, t, name, status)


def _normalise(stats: px.SubStats, state: CamState, t: float, cardr, card_ok: bool, valid: np.ndarray, cfg: Config):
    """Returns (m, m_pix, m_green, reference available). Card units when the card is usable, else the bed-referenced
    fallback: m = mu * exp(-o) with o the median offset to the rolling (else short) reference (design 2.2).
    `m_pix` is on the same scale as `m` (mushroom mask, review H3); `m_green` is gray-world scaled outside card mode
    and is used only for the absolute green hue test."""
    floor = cfg["pixel.card_unit_floor"]
    if card_ok:
        m_pix = px.normalise_pixels(stats.lin, cardr.black, cardr.white, floor)
        return cd.to_card_units(stats.mu, cardr, floor), m_pix, m_pix, True
    pair = rs.rolling_reference(state.ring, t, cfg)
    ref = pair[0] if pair is not None else rs.short_reference(state.ring, t, cfg)
    gw = px.grayworld_gains(stats.lin, stats.good)
    m_green = np.maximum(stats.lin * gw, floor)
    if ref is None:
        return stats.mu, np.maximum(stats.lin, floor), m_green, False
    o = cd.fallback_offsets(stats.mu, ref, valid & ~state.white_active, floor)
    scale = np.exp(-o).astype(np.float32)
    return np.maximum(stats.mu * scale, floor).astype(np.float32), np.maximum(stats.lin * scale, floor), m_green, True


def process_frame(state: CamState, cfg: Config, geo: Geometry, rgb: np.ndarray | None, t: float,
                  name: str) -> tuple[CamState, FrameResult]:
    """Process one frame; returns the new state and the result. Never raises (v2.2 C0): an exception in one frame is
    logged loudly with its traceback, the frame becomes REJECT_ERROR with a DEGRADED FRAME_ERROR reason, the state of
    the previous frame is kept (time advances so the frame is not retried), and the run continues."""
    try:
        return _process_frame(state, cfg, geo, rgb, t, name)
    except Exception as exc:        # noqa: BLE001 - the whole point is that nothing may kill the run
        LOG.exception("FRAME_ERROR %s %s: %s: %s", state.camera, name, type(exc).__name__, exc)
        return _finish(state, cfg, geo, t, name, "REJECT_ERROR", fault=f"FRAME_ERROR: {type(exc).__name__}: {exc}")


def _process_frame(state: CamState, cfg: Config, geo: Geometry, rgb: np.ndarray | None, t: float,
                   name: str) -> tuple[CamState, FrameResult]:
    if rgb is None:
        return _reject_early(state, cfg, geo, t, name, "REJECT_CORRUPT")
    if state.last_t is not None and t <= state.last_t:
        return _reject_early(state, cfg, geo, t, name, "REJECT_ORDER")
    stats = px.subcell_stats(rgb, cfg, geo.roi)
    valid = stats.valid & geo.static_valid
    mu = stats.mu
    if gt.check_duplicate(mu, state.prev_mu, cfg):
        return _finish(state, cfg, geo, t, name, "REJECT_DUPLICATE")
    cardr = cd.read_card(rgb, cfg) if cfg["card.mode"] == "card" else None
    white = None if cardr is None else cardr.white
    if gt.check_dark(mu, valid, white, cfg):
        return _finish(state, cfg, geo, t, name, "REJECT_DARK", mu=mu, cardr=cardr)
    if cardr is not None and fog_gate(state, cardr, t, cfg):       # before the health check (v2.1 item 3)
        return _finish(state, cfg, geo, t, name, "REJECT_FOG", mu=mu, cardr=cardr, card_status="FOG")
    state, card_ok, card_status = card_health(state, cardr, t, cfg)
    if card_ok:
        status, state = card_gates(state, cardr, t, cfg)
        if status:
            return _finish(state, cfg, geo, t, name, status, mu=mu, cardr=cardr, card_status=card_status)
        # every healthy-card reading feeds the gate reference, also frames suppressed later (v2.1 item 4)
        state = state.but(card_hist=rs.hist_add(state.card_hist, t, rs.card_row(cardr.white, cardr.veil, cardr.tint), cfg))
    m, m_pix, m_green, ref_ok = _normalise(stats, state, t, cardr, card_ok, valid, cfg)
    fallback = cfg["card.mode"] == "card" and not card_ok
    if fallback and not ref_ok:
        return _finish(state, cfg, geo, t, name, "REJECT_NOCARD", mu=mu, cardr=cardr, card_status=card_status)
    if gt.check_lowvalid(valid, geo.static_valid, cfg):
        return _finish(state, cfg, geo, t, name, "REJECT_LOWVALID", mu=mu, cardr=cardr, card_status=card_status)
    fg = px.green_fraction(px.green_pixel_mask(m_green, cfg), stats.good, geo.sub)
    fd = FrameData(t, m, valid, fg, m_pix, rs.card_row(white if card_ok else None,
                                                       None if cardr is None else cardr.veil,
                                                       None if cardr is None else cardr.tint),
                   card_ok)
    status, state, reanchored = dynamic_gates(state, fd, cfg, geo)
    if status != "OK":
        regions = ()
        if status == "SUPPRESSED_WATERING" and cfg["watering.green_runs"]:
            state, regions = analyse_green_only(state, fd, geo, cfg)       # v2.1 item 5
            state = state.but(alarm=update_alarm(state.alarm, [r.label for r in regions], t, state.ack_pending, cfg))
        return _finish(state, cfg, geo, t, name, status, mu=mu, cardr=cardr, card_status=card_status,
                       reanchored=reanchored, valid_n=int(valid.sum()), regions=regions)
    ring_before = state.ring
    state, regions, cells, info = analyse(state, fd, geo, cfg)
    if fallback:        # WATCH-only analysis, but a fallback frame never becomes reference history (v2.1 item 3)
        state = state.but(ring=ring_before)
    state = state.but(consec_global=0)
    labels = [r.label for r in regions]
    alarm = update_alarm(state.alarm, labels, t, state.ack_pending, cfg)
    state = state.but(alarm=alarm)
    return _finish(state, cfg, geo, t, name, "OK", ok=True, regions=regions, cells=cells, info=info,
                   card_status=card_status + (" (fallback)" if fallback else ""), cardr=cardr, mu=mu,
                   valid_n=int(valid.sum()))
