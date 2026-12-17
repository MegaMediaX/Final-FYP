"""Linearisation and per-sub-cell colour statistics. RGB only, never grayscale (design 1.3)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import Config


@dataclass(frozen=True)
class SubcellStats:
    mu: np.ndarray    # (SR, SC, 3) mean linear value over valid pixels
    sd: np.ndarray    # (SR, SC, 3) std over valid pixels
    tex: np.ndarray   # (SR, SC)    mean over channels of sd/(mu+eps)
    valid: np.ndarray  # (SR, SC)   bool, before masks


def linearise_lut(gamma: float) -> np.ndarray:
    """256-entry LUT: v = (p/255) ** gamma."""
    return ((np.arange(256) / 255.0) ** gamma).astype(np.float32)


def _blocks(a: np.ndarray, sub: int) -> np.ndarray:
    h, w = a.shape[:2]
    return a.reshape(h // sub, sub, w // sub, sub, *a.shape[2:])


def subcell_stats(rgb: np.ndarray, cfg: Config, roi: tuple[int, int, int, int]) -> SubcellStats:
    """Per sub-cell mean/std of linear RGB over valid (not clipped, not black) pixels."""
    sub = cfg["grid.subcell_px"]
    x0, y0, x1, y1 = roi
    crop = rgb[y0:y1, x0:x1]
    clipped = (crop >= cfg["pixel.clip_level"]).any(axis=2)
    black = (crop <= cfg["pixel.dark_level"]).all(axis=2)
    good = ~(clipped | black)
    lin = linearise_lut(cfg["pixel.gamma"])[crop]
    w = _blocks(good.astype(np.float32), sub)               # (SR, s, SC, s)
    n_good = w.sum(axis=(1, 3))
    lb = _blocks(lin, sub) * w[..., None]
    safe = np.maximum(n_good, 1)[..., None]
    mu = lb.sum(axis=(1, 3)) / safe
    var = (((_blocks(lin, sub) - mu[:, None, :, None, :]) ** 2) * w[..., None]).sum(axis=(1, 3)) / safe
    sd = np.sqrt(var)
    tex = (sd / (mu + cfg["pixel.eps"])).mean(axis=2)
    n_px = float(sub * sub)
    clip_frac = _blocks(clipped.astype(np.float32), sub).sum(axis=(1, 3)) / n_px
    dark_frac = _blocks(black.astype(np.float32), sub).sum(axis=(1, 3)) / n_px
    valid = (clip_frac <= cfg["pixel.max_clip_frac"]) & (dark_frac <= cfg["pixel.max_dark_frac"]) & (n_good > 0)
    return SubcellStats(mu.astype(np.float32), sd.astype(np.float32), tex.astype(np.float32), valid)


def subcell_mask(shape: tuple[int, int], roi: tuple[int, int, int, int],
                 rects: list[list[int]], sub: int) -> np.ndarray:
    """True where a sub-cell touches any masked pixel rectangle (those sub-cells are invalid)."""
    out = np.zeros(shape, bool)
    x0, y0 = roi[0], roi[1]
    for rx0, ry0, rx1, ry1 in rects:
        c0, c1 = max((rx0 - x0) // sub, 0), min((rx1 - 1 - x0) // sub, shape[1] - 1)
        r0, r1 = max((ry0 - y0) // sub, 0), min((ry1 - 1 - y0) // sub, shape[0] - 1)
        if c0 <= c1 and r0 <= r1:
            out[r0:r1 + 1, c0:c1 + 1] = True
    return out


def cell_valid_counts(valid: np.ndarray, k: int) -> np.ndarray:
    """Valid sub-cells per k x k cell; incomplete edge cells are dropped (never partial cells)."""
    nr, nc = valid.shape[0] // k, valid.shape[1] // k
    v = valid[: nr * k, : nc * k].reshape(nr, k, nc, k)
    return v.sum(axis=(1, 3))
