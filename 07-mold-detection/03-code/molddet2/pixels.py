"""Linearisation, sub-cell statistics and the per-pixel green rule (design 2.1, 4.1). RGB only, never grayscale."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import Config


def linearise_lut(gamma: float) -> np.ndarray:
    """256-entry LUT: v = (p/255) ** gamma."""
    return ((np.arange(256) / 255.0) ** gamma).astype(np.float32)


def blocks(a: np.ndarray, sub: int) -> np.ndarray:
    h, w = a.shape[:2]
    return a.reshape(h // sub, sub, w // sub, sub, *a.shape[2:])


def crop_roi(rgb: np.ndarray, roi: tuple[int, int, int, int]) -> np.ndarray:
    x0, y0, x1, y1 = roi
    return rgb[y0:y1, x0:x1]


@dataclass(frozen=True)
class SubStats:
    mu: np.ndarray       # (SR, SC, 3) mean linear value over good pixels
    valid: np.ndarray    # (SR, SC) bool
    good: np.ndarray     # (H, W) bool pixel mask: not clipped, not black
    lin: np.ndarray      # (H, W, 3) linear ROI pixels


def subcell_stats(rgb: np.ndarray, cfg: Config, roi: tuple[int, int, int, int]) -> SubStats:
    """Per sub-cell mean linear RGB over good pixels; valid when clip and dark shares are low."""
    sub = cfg["grid.subcell_px"]
    crop = crop_roi(rgb, roi)
    clipped = (crop >= cfg["pixel.clip_level"]).any(axis=2)
    black = (crop <= cfg["pixel.dark_level"]).all(axis=2)
    good = ~(clipped | black)
    lin = linearise_lut(cfg["pixel.gamma"])[crop]
    w = blocks(good.astype(np.float32), sub)
    n_good = w.sum(axis=(1, 3))
    mu = (blocks(lin, sub) * w[..., None]).sum(axis=(1, 3)) / np.maximum(n_good, 1)[..., None]
    n_px = float(sub * sub)
    clip_frac = blocks(clipped.astype(np.float32), sub).sum(axis=(1, 3)) / n_px
    dark_frac = blocks(black.astype(np.float32), sub).sum(axis=(1, 3)) / n_px
    valid = (clip_frac <= cfg["pixel.max_clip_frac"]) & (dark_frac <= cfg["pixel.max_dark_frac"]) & (n_good > 0)
    return SubStats(mu.astype(np.float32), valid, good, lin)


def normalise_pixels(lin: np.ndarray, black: np.ndarray, white: np.ndarray, floor: float) -> np.ndarray:
    """Card units per pixel: (lin - K) / (W - K) per channel, clamped below (design 2.1)."""
    span = np.maximum(white - black, 1e-6)
    return np.maximum((lin - black) / span, floor).astype(np.float32)


def grayworld_gains(lin: np.ndarray, good: np.ndarray) -> np.ndarray:
    """Per-channel gains that equalise the channel means over good pixels (fallback, HF profile section 5)."""
    means = lin[good].mean(axis=0) if good.any() else np.ones(3, np.float32)
    means = np.maximum(means, 1e-6)
    return (means.mean() / means).astype(np.float32)


def hue_sat_val(p: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Hue (degrees), saturation (max-min)/max and value max of an (..., 3) RGB array."""
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    mx, mn = p.max(axis=-1), p.min(axis=-1)
    d = mx - mn
    safe = np.where(d > 0, d, 1.0)
    h = np.where(mx == r, ((g - b) / safe) % 6.0, np.where(mx == g, (b - r) / safe + 2.0, (r - g) / safe + 4.0)) * 60.0
    h = np.where(d > 0, h, 0.0)
    s = np.where(mx > 0, d / np.where(mx > 0, mx, 1.0), 0.0)
    return h, s, mx


def green_pixel_mask(m: np.ndarray, cfg: Config) -> np.ndarray:
    """HF Rule B per pixel on re-encoded card units p = m^(1/gamma) (design 4.1)."""
    p = np.power(m, 1.0 / cfg["pixel.gamma"])
    h, s, v = hue_sat_val(p)
    return ((p[..., 1] > p[..., 0]) & (h >= cfg["green.hue_lo"]) & (h <= cfg["green.hue_hi"])
            & (s >= cfg["green.s_min"]) & (v >= cfg["green.v_lo"]) & (v <= cfg["green.v_hi"]))


def green_fraction(green: np.ndarray, good: np.ndarray, sub: int) -> np.ndarray:
    """F_G per sub-cell: share of good pixels that are green-coloured (0..1)."""
    n_good = blocks(good.astype(np.float32), sub).sum(axis=(1, 3))
    n_green = blocks((green & good).astype(np.float32), sub).sum(axis=(1, 3))
    return (n_green / np.maximum(n_good, 1)).astype(np.float32)


def reencode(m: np.ndarray, gamma: float) -> np.ndarray:
    return np.power(np.maximum(m, 0.0), 1.0 / gamma)


def saturation(m: np.ndarray, gamma: float) -> np.ndarray:
    """Saturation of sub-cell mean colour in re-encoded card units (white neutrality, design 4.2)."""
    return hue_sat_val(reencode(m, gamma))[1]
