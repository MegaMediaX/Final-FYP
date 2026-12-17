"""Two-point reference card: reading, health check, fallback offsets (design 2.1, 2.2)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import Config
from .pixels import linearise_lut


@dataclass(frozen=True)
class CardReading:
    white: np.ndarray            # (3,) trimmed mean, linear
    black: np.ndarray            # (3,)
    cv_white: float              # max over channels of std/mean inside the white patch
    spread_black: float          # max over channels of std(black) / (W - K): noise relative to the card range
    veil: float                  # V = mean_c K_c / W_c
    tint: float                  # ln(W_G / ((W_R + W_B) / 2))
    white2: np.ndarray | None = None   # second card, optional
    black2: np.ndarray | None = None


@dataclass(frozen=True)
class Install:
    """Card values at installation (first healthy reading), used by the drift checks."""
    white: np.ndarray
    chroma: tuple[float, float]       # ln(W_G/W_R), ln(W_B/W_G)
    ratio12: np.ndarray | None        # per-channel W1/W2 when a second card exists


def _patch(rgb: np.ndarray, rect: list[int], trim: float, lut: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    x0, y0, x1, y1 = rect
    lin = np.sort(lut[rgb[y0:y1, x0:x1]].reshape(-1, 3).astype(np.float64), axis=0)
    k = int(len(lin) * trim)
    kept = lin[k: len(lin) - k] if len(lin) - 2 * k > 0 else lin
    return kept.mean(axis=0), lin.std(axis=0) / np.maximum(lin.mean(axis=0), 1e-9)


def chroma(white: np.ndarray) -> tuple[float, float]:
    w = np.maximum(white, 1e-9)
    return float(np.log(w[1] / w[0])), float(np.log(w[2] / w[1]))


def read_card(rgb: np.ndarray, cfg: Config) -> CardReading:
    lut, trim = linearise_lut(cfg["pixel.gamma"]), cfg["card.trim"]
    w, cv_w = _patch(rgb, cfg["card.white_rect"], trim, lut)
    k, _ = _patch(rgb, cfg["card.black_rect"], trim, lut)
    x0, y0, x1, y1 = cfg["card.black_rect"]
    black_px = lut[rgb[y0:y1, x0:x1]].reshape(-1, 3).astype(np.float64)
    spread = float((black_px.std(axis=0) / np.maximum(w - k, 1e-9)).max())
    ws = np.maximum(w, 1e-6)
    w2 = k2 = None
    if cfg["card.white2_rect"] is not None and cfg["card.black2_rect"] is not None:
        w2, _ = _patch(rgb, cfg["card.white2_rect"], trim, lut)
        k2, _ = _patch(rgb, cfg["card.black2_rect"], trim, lut)
    return CardReading(w, k, float(cv_w.max()), spread, float(np.mean(k / ws)),
                       float(np.log(ws[1] / ((ws[0] + ws[2]) / 2.0))), w2, k2)


def make_install(r: CardReading) -> Install:
    ratio = None if r.white2 is None else r.white / np.maximum(r.white2, 1e-9)
    return Install(r.white.copy(), chroma(r.white), ratio)


def health_failures(r: CardReading, install: Install | None, cfg: Config) -> list[str]:
    """Names of failed checks (empty = healthy). Limits are design 2.2 judgement values."""
    fails = []
    if r.cv_white > cfg["card.cv_max"] or r.spread_black > cfg["card.cv_max"]:
        fails.append("uniformity")
    if float(np.min(r.white / np.maximum(r.black, 1e-9))) < cfg["card.contrast_min"]:
        fails.append("contrast")
    if install is None:
        return fails
    c = chroma(r.white)
    # Card chroma moves with every auto-white-balance change, so it can only be compared with installation when
    # AE/AWB is locked; otherwise the tint gate (vs the 24 h reference) is the guard (review H5).
    if cfg["card.ae_locked"] and max(abs(c[0] - install.chroma[0]),
                                     abs(c[1] - install.chroma[1])) > cfg["card.chroma_drift_max"]:
        fails.append("chroma_drift")
    if install.ratio12 is not None and r.white2 is not None:
        ratio = r.white / np.maximum(r.white2, 1e-9)
        if float(np.max(np.abs(ratio / install.ratio12 - 1.0))) > cfg["card.second_card_max"]:
            fails.append("second_card")
    if cfg["card.ae_locked"]:
        rel = r.white / np.maximum(install.white, 1e-9)
        if float(rel.max()) > cfg["card.abs_level_ratio"] or float(rel.min()) < 1.0 / cfg["card.abs_level_ratio"]:
            fails.append("absolute_level")
    return fails


def to_card_units(mu: np.ndarray, r: CardReading, floor: float) -> np.ndarray:
    """m_c = (mu_c - K_c) / (W_c - K_c), clamped below (design 2.1). mu is (..., 3) linear."""
    span = np.maximum(r.white - r.black, 1e-6)
    return np.maximum((mu - r.black) / span, floor).astype(np.float32)


def fallback_offsets(mu: np.ndarray, ref: np.ndarray, use: np.ndarray, floor: float) -> np.ndarray:
    """o_c: median over `use` sub-cells of ln mu_c - ln ref_c (bed-referenced fallback, design 2.2)."""
    ok = use & np.isfinite(ref).all(axis=-1)
    if not ok.any():
        return np.zeros(3)
    return np.median(np.log(np.maximum(mu[ok], floor)) - np.log(np.maximum(ref[ok], floor)), axis=0)
