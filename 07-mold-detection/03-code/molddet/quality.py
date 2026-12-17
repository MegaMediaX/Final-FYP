"""Frame quality gates (design 1.6, 1.7). Each returns a status string or None when passed."""
from __future__ import annotations

import datetime as dt
import math

import numpy as np

from .config import Config


def check_dark(mu: np.ndarray, valid: np.ndarray, white_patch: np.ndarray | None, cfg: Config) -> str | None:
    total = mu.sum(axis=-1)
    level = np.median(total[valid]) if valid.any() else np.median(total)
    if level < cfg["quality.dark_frame_level"]:
        return "REJECT_DARK"
    if white_patch is not None and white_patch.mean() < cfg["quality.dark_white_patch"]:
        return "REJECT_DARK"
    return None


def check_duplicate(mu: np.ndarray, prev_mu: np.ndarray | None, cfg: Config) -> str | None:
    if prev_mu is None or prev_mu.shape != mu.shape:
        return None
    diff = np.abs(mu - prev_mu).reshape(-1, 3).mean(axis=0)
    return "REJECT_DUPLICATE" if (diff < cfg["quality.duplicate_eps"]).all() else None


def check_tint(tau: float, tau_base: float, cfg: Config) -> str | None:
    return "REJECT_TINT" if abs(tau - tau_base) > cfg["quality.tint_max"] else None


def check_lighting(log_gains: np.ndarray, cfg: Config) -> str | None:
    limit = math.log(cfg["reference.gain_max_ratio"])
    return "REJECT_LIGHTING" if (np.abs(log_gains) > limit).any() else None


def check_fog(veil_delta: float | None, tex_shift: float, cfg: Config) -> str | None:
    if veil_delta is not None and veil_delta > cfg["quality.fog_veil_delta"]:
        return "REJECT_FOG"
    return "REJECT_FOG" if tex_shift < -cfg["quality.fog_contrast_drop"] else None


def check_lowvalid(valid_frac: float, cfg: Config) -> str | None:
    return "REJECT_LOWVALID" if valid_frac < cfg["quality.min_valid_frac"] else None


def check_watering(ts: dt.datetime, suppress_until: dt.datetime | None) -> str | None:
    return "SUPPRESSED_WATERING" if suppress_until is not None and ts < suppress_until else None


def global_jump_fraction(L: np.ndarray, prev_L: np.ndarray | None, valid: np.ndarray, cfg: Config) -> float:
    """Fraction of valid sub-cells with J = max_c |L_c(t) - L_c(t_prev)| above `global_jump`."""
    if prev_L is None or not valid.any():
        return 0.0
    jump = np.abs(L - prev_L).max(axis=-1)
    return float((jump[valid] > cfg["quality.global_jump"]).mean())
