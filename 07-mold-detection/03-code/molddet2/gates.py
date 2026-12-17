"""Fast-change frame gates (design 3). Pure functions; each returns a status string or None when passed."""
from __future__ import annotations

import math

import numpy as np

from .config import Config


def check_dark(mu: np.ndarray, valid: np.ndarray, white: np.ndarray | None, cfg: Config) -> str | None:
    """REJECT_DARK: all three channel medians below the level (not their sum), or any card W_c too low."""
    use = valid if valid.any() else np.ones(valid.shape, bool)
    med = np.median(mu[use], axis=0)
    if (med < cfg["gates.dark_level"]).all():
        return "REJECT_DARK"
    if white is not None and (white < cfg["gates.dark_white"]).any():
        return "REJECT_DARK"
    return None


def check_duplicate(mu: np.ndarray, prev_mu: np.ndarray | None, cfg: Config) -> str | None:
    if prev_mu is None or prev_mu.shape != mu.shape:
        return None
    return "REJECT_DUPLICATE" if float(np.abs(mu - prev_mu).max()) < cfg["gates.duplicate_eps"] else None


def check_tint(tint: float, ref_tint: float, cfg: Config) -> str | None:
    return "REJECT_TINT" if abs(tint - ref_tint) > cfg["gates.tint_max"] else None


def check_lighting(white: np.ndarray, ref_white: np.ndarray, cfg: Config) -> str | None:
    jump = np.abs(np.log(np.maximum(white, 1e-9) / np.maximum(ref_white, 1e-9)))
    return "REJECT_LIGHTING" if (jump > math.log(cfg["gates.lighting_ratio"])).any() else None


def gross_lighting(white: np.ndarray, install_white: np.ndarray, cfg: Config) -> bool:
    """Cumulative change against installation: a gross fault (DEGRADED), not a reject."""
    rel = np.abs(np.log(np.maximum(white, 1e-9) / np.maximum(install_white, 1e-9)))
    return bool((rel > math.log(cfg["gates.gross_ratio"])).any())


def check_fog(veil: float, ref_veil: float | None, cfg: Config) -> str | None:
    if veil > cfg["gates.veil_abs"] or (ref_veil is not None and veil - ref_veil > cfg["gates.veil_delta"]):
        return "REJECT_FOG"
    return None


def check_lowvalid(valid: np.ndarray, static_valid: np.ndarray, cfg: Config) -> str | None:
    share = valid.sum() / max(int(static_valid.sum()), 1)
    return "REJECT_LOWVALID" if share < cfg["gates.min_valid_frac"] else None


def log_jump(m: np.ndarray, ref: np.ndarray) -> np.ndarray:
    """J(s) = median over channels of |ln m_c - ln ref_c| (median, not max: one noisy channel cannot trigger)."""
    return np.median(np.abs(np.log(np.maximum(m, 1e-6)) - np.log(np.maximum(ref, 1e-6))), axis=-1)


def global_event_fraction(m: np.ndarray, ref: np.ndarray, valid: np.ndarray, cfg: Config) -> float:
    ok = valid & np.isfinite(ref).all(axis=-1)
    if not ok.any():
        return 0.0
    return float((log_jump(m, ref)[ok] > cfg["gates.global_jump"]).mean())


def frames_agree(m_a: np.ndarray, m_b: np.ndarray, valid: np.ndarray, cfg: Config) -> bool:
    """Two frames agree when the median J between them is below gates.reanchor_agree."""
    return bool(valid.any() and np.median(log_jump(m_a, m_b)[valid]) < cfg["gates.reanchor_agree"])


def watering_onset(m: np.ndarray, short: np.ndarray, valid: np.ndarray, cfg: Config) -> bool:
    """Every channel of the bed median down by `drop` AND at least `frac` of valid sub-cells darker (design 3.1)."""
    ok = valid & np.isfinite(short).all(axis=-1)
    if not ok.any():
        return False
    lim = 1.0 - cfg["watering.drop"]
    bed = np.median(m[ok], axis=0) < lim * np.median(short[ok], axis=0)
    darker = (m[ok] < lim * short[ok]).all(axis=-1).mean() >= cfg["watering.frac"]
    return bool(bed.all() and darker)


def watering_recovered(m: np.ndarray, valid: np.ndarray, pre_bed: np.ndarray, cfg: Config) -> bool:
    if not valid.any():
        return False
    # v2.1 item 2: one-sided. The bed may be brighter than before (colonisation brightens it during the case run);
    # only a bed still darker than (1 - recover) x pre in some channel keeps the pause going.
    rel = np.median(m[valid], axis=0) / np.maximum(pre_bed, 1e-9) - 1.0
    return bool((rel >= -cfg["watering.recover"]).all())
