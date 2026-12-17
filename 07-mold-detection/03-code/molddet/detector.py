"""Per-frame pipeline (design 1.1): gates, baseline, scores, cells, state machines."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, replace
from typing import Iterator

import numpy as np

from . import quality as q
from .baseline import Baseline, Sample, build_baseline
from .cellreport import cell_max, cell_median
from .cells import CLEAR, FLAGGED, WATCH, aggregate, combined_labels, step
from .config import Config
from .features import SubcellStats, cell_valid_counts, subcell_stats
from .reference import bed_median, global_offsets, read_card, tint_index
from .results import CellOutput, FrameResult
from .scoring import (green_score, log_ratio, texture_change, theil_sen, white_excess,
                      white_score)
from .state import CameraState, HistPoint
from .subcells import effective_e_on, mushroom_mask, stage_factor, update_green, update_white
from .system import camera_status, update_alarm


@dataclass(frozen=True)
class Prepared:
    stats: SubcellStats
    valid: np.ndarray
    m: np.ndarray
    tau: float
    veil: float
    gains: np.ndarray | None
    white_patch: np.ndarray | None


@dataclass(frozen=True)
class Related:
    L: np.ndarray
    valid: np.ndarray
    log_gains: np.ndarray
    dT: np.ndarray
    tex_shift: float
    veil_delta: float | None


def prepare(rgb: np.ndarray, cfg: Config, state: CameraState) -> Prepared:
    stats = subcell_stats(rgb, cfg, state.grid.roi)
    valid = stats.valid & state.grid.static_valid
    if cfg["reference.mode"] == "card":
        card = read_card(rgb, cfg)
        return Prepared(stats, valid, stats.mu * card.gains, card.tint, card.veil, card.gains, card.white)
    med = np.maximum(bed_median(stats.mu, valid), 1e-6)
    return Prepared(stats, valid, stats.mu, tint_index(med), 0.0, None, None)


def relate(state: CameraState, cfg: Config, prep: Prepared) -> Related:
    base = state.baseline
    eps = cfg["pixel.eps"]
    valid = prep.valid & base.valid
    L = log_ratio(prep.m, base.B, eps)
    if cfg["reference.mode"] == "global":
        o = global_offsets(L, valid, state.green | state.white)
        L, log_gains, veil_delta = L - o, o, None
    else:
        log_gains, veil_delta = np.log(prep.gains / base.gains), prep.veil - base.veil
    dT = texture_change(prep.stats.tex, base.tex, eps)
    shift = float(np.median(dT[valid])) if valid.any() else 0.0
    return Related(L, valid, log_gains, dT, shift, veil_delta)


def _days_since_casing(state: CameraState, ts: dt.datetime) -> float | None:
    if state.casing_ts is None:
        return None
    return (ts - state.casing_ts).total_seconds() / 86400.0


def _gate_status(state: CameraState, cfg: Config, prep: Prepared, rel: Related | None,
                 ts: dt.datetime, jump_frac: float) -> str | None:
    """First failing gate in design order, or None. Baseline-dependent gates need `rel`."""
    tau_ref = state.baseline.tau if state.baseline else (
        float(np.median([s.tau for s in state.samples])) if state.samples else None)
    n_static = max(int(state.grid.static_valid.sum()), 1)
    checks: Iterator[str | None] = iter((
        q.check_duplicate(prep.stats.mu, state.prev_mu, cfg),
        q.check_dark(prep.stats.mu, prep.valid, prep.white_patch, cfg),
        q.check_tint(prep.tau, tau_ref, cfg) if tau_ref is not None else None,
        q.check_lighting(rel.log_gains, cfg) if rel else None,
        q.check_fog(rel.veil_delta, rel.tex_shift, cfg) if rel else None,
        q.check_lowvalid(float(prep.valid.sum()) / n_static, cfg),
        q.check_watering(ts, state.suppress_until),
        "GLOBAL_EVENT" if rel and jump_frac > cfg["quality.global_frac"] else None,
    ))
    return next((s for s in checks if s), None)


def _trim(hist: tuple[HistPoint, ...], t_now: float, window_days: float) -> tuple[HistPoint, ...]:
    return tuple(h for h in hist if h.t >= t_now - window_days - 1e-9)


def _detect(state: CameraState, cfg: Config, prep: Prepared, rel: Related, ts: dt.datetime):
    """Scores, sub-cell states, cell aggregation, state machines. Returns (state, aux dict)."""
    grid, k, base = state.grid, state.grid.k, state.baseline
    t = ts.timestamp() / 86400.0
    window = cfg["rate.window_hours"] / 24.0
    days = _days_since_casing(state, ts)
    gs, ws = green_score(rel.L), white_score(rel.L)
    e = white_excess(ws, rel.valid)
    hist = _trim(state.history, t, window)
    t_arr = np.array([h.t for h in hist] + [t])
    min_pts, min_span = cfg["rate.min_points"], window / 2.0
    re = theil_sen(t_arr, np.stack([h.e for h in hist] + [e]), min_pts, min_span)

    card = cfg["reference.mode"] == "card"
    m = prep.m
    abs_g = (m[..., 1] >= (1 + cfg["green.abs_margin"]) * np.maximum(m[..., 0], m[..., 2])) if card else True
    abs_w = (m.min(axis=-1) >= cfg["white.abs_min"]) if card else True
    sf = stage_factor(days, cfg)
    green = update_green(state.green, gs, abs_g, rel.valid, cfg)
    white = update_white(state.white, e, re, effective_e_on(base.noise, sf, cfg), abs_w, rel.valid, cfg, sf)
    mush = mushroom_mask(white, rel.dT, days, cfg)

    area_g, _, known = aggregate(green, rel.valid, k, cfg["cell.min_valid_frac"])
    area_w, _, _ = aggregate(white & ~mush, rel.valid, k, cfg["cell.min_valid_frac"])
    known = known & ~grid.excluded
    area_g, area_w = np.where(known, area_g, np.nan), np.where(known, area_w, np.nan)
    rates = theil_sen(t_arr, np.stack([np.stack([h.area_g, h.area_w]) for h in hist]
                                       + [np.stack([area_g, area_w])]), min_pts, min_span)
    rate_g, rate_w = rates[0], rates[1]

    with np.errstate(invalid="ignore"):
        on_w = (area_w >= cfg["white.cell_area_on"]) & (rate_w >= cfg["white.cell_growth_on"])
        off_w = area_w < cfg["white.cell_area_off"]
        on_g = area_g >= cfg["green.cell_area_on"]
        off_g = area_g < cfg["green.cell_area_off"]
    th = ts.timestamp() / 3600.0
    mw = step(state.m_white, on_w, off_w, known, th, cfg["white.n_on"], cfg["white.n_off"],
              cfg["persistence.min_on_hours"])
    mg = step(state.m_green, on_g, off_g, known, th, cfg["green.n_on"], cfg["green.n_off"],
              cfg["persistence.min_on_hours"])
    new = replace(state, green=green, white=white, mushroom=mush, m_green=mg, m_white=mw,
                  white_ever=state.white_ever | (mw.state == FLAGGED),
                  history=hist + (HistPoint(t, e, area_w, area_g),))
    n_mush = cell_valid_counts(mush, k)
    cells = CellOutput(
        n_valid=cell_valid_counts(rel.valid, k), mean=cell_median(m, rel.valid, k),
        L=cell_median(rel.L, rel.valid, k), gs_max=cell_max(gs, rel.valid, k),
        e_max=cell_max(e, rel.valid, k), area_g=area_g, area_w=area_w, rate_g=rate_g,
        rate_w=rate_w, n_mushroom=n_mush, state_g=mg.state, state_w=mw.state,
        count_on_w=mw.k, count_off_w=mw.m, count_on_g=mg.k, count_off_g=mg.m, known=known)
    return new, cells, float(np.median(ws[rel.valid])) if rel.valid.any() else None


def _collect(state: CameraState, cfg: Config, prep: Prepared, ts: dt.datetime) -> CameraState:
    sample = Sample(prep.m, prep.stats.tex, prep.valid, prep.tau,
                    prep.gains if prep.gains is not None else np.ones(3), prep.veil)
    samples = state.samples + (sample,)
    if len(samples) < cfg["baseline.n_frames"]:
        return replace(state, samples=samples)
    base = build_baseline(samples, cfg, cfg["reference.mode"], ts)
    return replace(state, samples=(), baseline=base)


def _degraded(state: CameraState, cfg: Config, ts: dt.datetime) -> str:
    if state.baseline is None and state.trigger_ts is not None:
        if (ts - state.trigger_ts).total_seconds() / 3600 > cfg["baseline.max_hours"]:
            return "baseline incomplete"
    if state.consec_global >= cfg["quality.max_consecutive_global"]:
        return "persistent global change: check camera/lighting, consider rebaseline"
    if state.baseline is not None:
        ref = state.last_ok or state.baseline.set_at
        if (ts - ref).total_seconds() / 3600 > cfg["alarm.stale_hours"]:
            return f"no OK frame for more than {cfg['alarm.stale_hours']} h"
    return ""


def _finish(state: CameraState, cfg: Config, ts: dt.datetime, name: str, status: str,
            prep: Prepared | None, rel: Related | None, jump: float | None,
            cells: CellOutput | None, bed_ws: float | None) -> tuple[CameraState, FrameResult]:
    n_g = int((state.m_green.state == FLAGGED).sum())
    n_w = int((state.m_white.state == FLAGGED).sum())
    alarm = update_alarm(state.alarm, n_g, n_w, ts, state.ack_pending, cfg)
    recent = tuple((a, b) for a, b in state.recent + ((ts, status),) if (ts - a).total_seconds() <= 86400)
    state = replace(state, alarm=alarm, ack_pending=False, last_ts=ts, recent=recent,
                    last_ok=ts if status == "OK" else state.last_ok)
    msg = _degraded(state, cfg, ts)
    watch = bool(((state.m_green.state == WATCH) | (state.m_white.state == WATCH)).any())
    system = camera_status(alarm, bool(msg), watch, state.baseline is None)
    known = np.ones(state.grid.cell_shape, bool) if cells is None else cells.known
    labels = combined_labels(state.m_green.state, state.m_white.state, state.white_ever,
                             known & ~state.grid.excluded, cell_valid_counts(state.mushroom, state.grid.k))
    labels = np.where(state.grid.excluded, "MASKED", labels)
    days = _days_since_casing(state, ts)
    gains = None
    if prep is not None and prep.gains is not None:
        gains = prep.gains
    elif rel is not None:
        gains = np.exp(rel.log_gains)
    res = FrameResult(
        camera=state.camera, timestamp=ts, file=name, status=status, system_status=system, message=msg,
        days_since_casing=days, gains=gains, tint=None if prep is None or state.baseline is None else float(prep.tau - state.baseline.tau),
        veil=None if rel is None else rel.veil_delta, texture_shift=None if rel is None else rel.tex_shift,
        bed_white_shift=bed_ws, valid_subcells=0 if prep is None else int(prep.valid.sum()),
        global_jump_frac=jump, n_green_active=int(state.green.sum()), n_white_active=int(state.white.sum()),
        n_mushroom=int(state.mushroom.sum()), state_green=state.m_green.state,
        state_white=state.m_white.state, labels=labels, alarm=alarm, cells=cells)
    return state, res


def process_frame(state: CameraState, cfg: Config, rgb: np.ndarray | None, ts: dt.datetime,
                  name: str) -> tuple[CameraState, FrameResult]:
    """Process one frame; returns the new state and the result. Inputs are never mutated."""
    if state.trigger is None:  # implicit `start` at the first frame
        state = replace(state, trigger="start", trigger_ts=ts)
    if rgb is None:
        return _finish(state, cfg, ts, name, "REJECT_CORRUPT", None, None, None, None, None)
    prep = prepare(rgb, cfg, state)
    rel = relate(state, cfg, prep) if state.baseline else None
    jump = q.global_jump_fraction(rel.L, state.prev_L, rel.valid, cfg) if rel else None
    status = _gate_status(state, cfg, prep, rel, ts, jump or 0.0)
    state = replace(state, prev_mu=prep.stats.mu)
    if status == "GLOBAL_EVENT":
        state = replace(state, consec_global=state.consec_global + 1)
    if status is not None:
        return _finish(state, cfg, ts, name, status, prep, rel, jump, None, None)
    if rel is None:
        return _finish(_collect(state, cfg, prep, ts), cfg, ts, name, "BASELINE_BUILDING", prep, None, None, None, None)
    state = replace(state, consec_global=0, prev_L=rel.L)
    state, cells, bed_ws = _detect(state, cfg, prep, rel, ts)
    return _finish(state, cfg, ts, name, "OK", prep, rel, jump, cells, bed_ws)
