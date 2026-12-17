"""Pure numeric scores: log ratios, green score, white excess, texture change, Theil-Sen."""
from __future__ import annotations

import warnings

import numpy as np


def log_ratio(m: np.ndarray, base: np.ndarray, eps: float) -> np.ndarray:
    """L_c = ln(m_c + eps) - ln(B_c + eps). Channel gains become an additive offset."""
    return np.log(m + eps) - np.log(base + eps)


def green_score(L: np.ndarray) -> np.ndarray:
    """GS = L_G - max(L_R, L_B)."""
    return L[..., 1] - np.maximum(L[..., 0], L[..., 2])


def white_score(L: np.ndarray) -> np.ndarray:
    """WS = min over channels: a surface whitens only if R, G and B all rise."""
    return L.min(axis=-1)


def white_excess(ws: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """E = WS minus the bed median WS; NaN where the sub-cell is invalid."""
    med = np.median(ws[valid]) if valid.any() else 0.0
    return np.where(valid, ws - med, np.nan)


def texture_change(tex: np.ndarray, tex_base: np.ndarray, eps: float) -> np.ndarray:
    """dT = ln(T / T_B)."""
    return np.log((tex + eps) / (tex_base + eps))


def theil_sen(t: np.ndarray, y: np.ndarray, min_points: int, min_span: float) -> np.ndarray:
    """Median of all pairwise slopes along axis 0; vectorised over trailing axes.

    NaN points are ignored. A series with fewer than `min_points` finite points, or whose
    finite points span less than `min_span` (same unit as t), gives NaN.
    """
    t = np.asarray(t, float)
    y = np.asarray(y, float)
    n = t.shape[0]
    tail = (1,) * (y.ndim - 1)
    finite = ~np.isnan(y)
    tt = t.reshape(n, *tail)
    span = (np.where(finite, tt, -np.inf).max(axis=0) - np.where(finite, tt, np.inf).min(axis=0))
    ok = (finite.sum(axis=0) >= min_points) & (span >= min_span)
    if n < 2:
        return np.where(ok, 0.0, np.nan)
    i, j = np.triu_indices(n, 1)
    dt = (t[j] - t[i]).reshape(-1, *tail)
    with np.errstate(divide="ignore", invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        slopes = (y[j] - y[i]) / dt
        med = np.nanmedian(np.where(np.isfinite(slopes), slopes, np.nan), axis=0)
    return np.where(ok, med, np.nan)
