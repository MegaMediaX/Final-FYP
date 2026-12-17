"""Sub-cell states with hysteresis (design 1.9): green, white, mushroom-like clusters."""
from __future__ import annotations

import cv2
import numpy as np

from .config import Config


def stage_factor(days_since_casing: float | None, cfg: Config) -> float:
    """Stricter white thresholds during the case run."""
    if days_since_casing is not None and days_since_casing < cfg["stage.case_run_days"]:
        return float(cfg["stage.case_run_factor"])
    return 1.0


def effective_e_on(noise: np.ndarray, factor: float, cfg: Config) -> np.ndarray:
    """e_on_eff(s) = max(white.e_on * stage_factor, white.noise_k * nB(s))."""
    return np.maximum(cfg["white.e_on"] * factor, cfg["white.noise_k"] * noise)


def update_green(prev: np.ndarray, gs: np.ndarray, abs_ok: np.ndarray, valid: np.ndarray,
                 cfg: Config) -> np.ndarray:
    with np.errstate(invalid="ignore"):
        turn_on = (gs >= cfg["green.gs_on"]) & abs_ok
        stay_on = prev & (gs >= cfg["green.gs_off"])
    return valid & (turn_on | stay_on)


def update_white(prev: np.ndarray, e: np.ndarray, re: np.ndarray, e_on_eff: np.ndarray,
                 abs_ok: np.ndarray, valid: np.ndarray, cfg: Config, factor: float = 1.0) -> np.ndarray:
    """On: E >= e_on_eff and slope >= rate_on * factor (slope needed only to switch on)."""
    with np.errstate(invalid="ignore"):
        turn_on = (e >= e_on_eff) & (re >= cfg["white.rate_on"] * factor) & abs_ok
        stay_on = prev & (e >= cfg["white.e_off"])
    return valid & (turn_on | stay_on)


def mushroom_mask(white_active: np.ndarray, dT: np.ndarray, days_since_casing: float | None,
                  cfg: Config) -> np.ndarray:
    """Small textured white clusters (4-connected) after the pinning day are mushroom-like."""
    out = np.zeros_like(white_active, dtype=bool)
    if days_since_casing is None or days_since_casing < cfg["stage.pinning_day"] or not white_active.any():
        return out
    n, labels = cv2.connectedComponents(white_active.astype(np.uint8), connectivity=4)
    textured = np.nan_to_num(dT, nan=-np.inf) >= cfg["mushroom.dT_min"]
    for lab in range(1, n):
        blob = labels == lab
        size = int(blob.sum())
        if size <= cfg["mushroom.blob_max_subcells"] and textured[blob].mean() >= 0.5:
            out = out | blob
    return out
