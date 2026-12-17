"""Illumination handling: reference card (preferred) or bed-median fallback (design 1.4)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import Config
from .features import linearise_lut


@dataclass(frozen=True)
class CardReading:
    white: np.ndarray   # (3,) trimmed mean linear
    black: np.ndarray   # (3,)
    gains: np.ndarray   # (3,) g_c = 1 / W_c
    veil: float         # V = mean_c K_c / W_c
    tint: float         # tau from the white patch


def patch_mean(rgb: np.ndarray, rect: tuple[int, int, int, int] | list[int], trim: float,
               cfg: Config) -> np.ndarray:
    """Per-channel trimmed mean (drop top and bottom `trim` fraction) in linear light."""
    x0, y0, x1, y1 = rect
    lin = linearise_lut(cfg["pixel.gamma"])[rgb[y0:y1, x0:x1]].reshape(-1, 3)
    lin = np.sort(lin, axis=0)
    k = int(len(lin) * trim)
    kept = lin[k: len(lin) - k] if len(lin) - 2 * k > 0 else lin
    return kept.mean(axis=0).astype(np.float64)


def tint_index(white: np.ndarray) -> float:
    """tau = ln(W_G / ((W_R + W_B) / 2)). Zero for a neutral white."""
    return float(np.log(white[1] / ((white[0] + white[2]) / 2.0)))


def read_card(rgb: np.ndarray, cfg: Config) -> CardReading:
    trim = cfg["reference.trim"]
    w = patch_mean(rgb, cfg["reference.white_rect"], trim, cfg)
    k = patch_mean(rgb, cfg["reference.black_rect"], trim, cfg)
    w_safe = np.maximum(w, 1e-6)
    return CardReading(w, k, 1.0 / w_safe, float(np.mean(k / w_safe)), tint_index(w_safe))


def bed_median(mu: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Per-channel median of sub-cell means over valid sub-cells."""
    return np.median(mu[valid], axis=0) if valid.any() else np.zeros(3)


def global_offsets(L: np.ndarray, valid: np.ndarray, active: np.ndarray) -> np.ndarray:
    """o_c: robust per-channel median of L over valid, non-active sub-cells (global mode)."""
    use = valid & ~active
    use = use if use.any() else valid
    return np.median(L[use], axis=0) if use.any() else np.zeros(3)
