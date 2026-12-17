"""Sub-cell evidence rules (design 4): green by absolute pixel colour, white by neutral brightening."""
from __future__ import annotations

from dataclasses import dataclass

import warnings

import numpy as np

from .config import Config
from .pixels import saturation
from .refstore import HOUR, Ring, window


def green_active(fg: np.ndarray, valid: np.ndarray, prev: np.ndarray, casing_fg: np.ndarray | None,
                 cfg: Config) -> np.ndarray:
    """Hysteresis: on at F_G >= f_G for a sub-cell that was not green at casing; off below f_G/2."""
    if casing_fg is None:      # casing reference not built yet: green newness unknown, nothing activates
        return prev & (fg >= cfg["green.f_G"] * cfg["green.off_factor"])
    on_lim = cfg["green.f_G"]
    off_lim = on_lim * cfg["green.off_factor"]
    turn_on = valid & (fg >= on_lim) & (casing_fg < off_lim)
    stay = prev & ((fg >= off_lim) | ~valid)       # invalid (clipped) sub-cells hold their state
    return turn_on | stay


def log_rise(m: np.ndarray, ref: np.ndarray) -> np.ndarray:
    """D = min over channels of ln m_c - ln ref_c: a surface whitens only if all three channels rise."""
    return (np.log(np.maximum(m, 1e-6)) - np.log(np.maximum(ref, 1e-6))).min(axis=-1)


def noise_sigma(ring: Ring, ref: np.ndarray, t: float, cfg: Config) -> np.ndarray:
    """Per sub-cell noise of D: 1.4826 * MAD of frame-to-frame differences / sqrt(2), floored (design 4.2)."""
    floor = cfg["white.sigma_floor"]
    sigma = np.full(ref.shape[:2], floor, np.float64)
    idx = window(ring, t - cfg["white.sigma_window_h"] * HOUR, t)
    if len(idx) < 3:
        return sigma
    d = log_rise(ring.m[idx], ref[None])
    d = np.where(ring.valid[idx], d, np.nan)
    diff = np.diff(d, axis=0)
    n = np.isfinite(diff).sum(axis=0)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)   # all-NaN sub-cells give NaN, handled below
        med = np.nanmedian(diff, axis=0)
        mad = np.nanmedian(np.abs(diff - med), axis=0)
    est = 1.4826 * mad / np.sqrt(2.0)
    use = (n >= cfg["white.sigma_min_diffs"]) & np.isfinite(est)
    return np.maximum(np.where(use, est, floor), floor)


@dataclass(frozen=True)
class WhiteEvidence:
    d: np.ndarray        # (SR, SC) rise over the rolling reference, NaN where not evaluable
    e: np.ndarray        # excess over the bed
    sigma: np.ndarray
    cand: np.ndarray     # activation conditions met (before latch)


def white_evidence(m: np.ndarray, valid: np.ndarray, ref: np.ndarray, sigma: np.ndarray,
                   exclude: np.ndarray, cfg: Config) -> WhiteEvidence:
    ok = valid & np.isfinite(ref).all(axis=-1)
    d = np.where(ok, log_rise(m, ref), np.nan)
    use = ok & ~exclude
    use = use if use.any() else ok
    bed = np.median(d[use]) if use.any() else 0.0
    e = d - bed
    k = cfg["white.k_w"]
    neutral = saturation(m, cfg["pixel.gamma"]) < cfg["green.s_min"]
    with np.errstate(invalid="ignore"):
        cand = ok & (d >= k * sigma) & (e >= k * sigma) & neutral
    return WhiteEvidence(d, e, sigma, cand)


def white_update(ev: WhiteEvidence, m: np.ndarray, valid: np.ndarray, ref: np.ndarray, active: np.ndarray,
                 anchor: np.ndarray, cfg: Config) -> tuple[np.ndarray, np.ndarray]:
    """Latch with frozen anchors. Active stays on while D against its anchor >= (k_w/2) sigma (design 4.2)."""
    d_anchor = log_rise(m, np.where(active[..., None], anchor, ref))
    with np.errstate(invalid="ignore"):
        stay = active & (~valid | (d_anchor >= cfg["white.k_w"] * cfg["white.off_factor"] * ev.sigma))
    turn_on = ev.cand & ~active
    new_active = turn_on | stay
    new_anchor = np.where(turn_on[..., None], ref, anchor)
    return new_active, np.where(new_active[..., None], new_anchor, 0.0).astype(np.float32)
