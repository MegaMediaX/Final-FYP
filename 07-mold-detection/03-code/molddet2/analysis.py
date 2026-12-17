"""OK-frame analysis: rules -> regions -> state machines -> labels -> cell report (design 4-5, 7)."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import machine as mc
from . import mushroom as mush
from . import refstore as rs
from . import regions as rg
from . import rules
from .config import Config
from .geometry import Geometry, cell_sum
from .refstore import HOUR, Ring
from .results import CellOutput
from .state import CamState

DAY = 86400.0
ALARM_REGION_LABELS = ("GREEN_MOLD", "GREEN_AFTER_WHITE", "WHITE_ANOMALY")


@dataclass(frozen=True)
class FrameData:
    t: float
    m: np.ndarray            # (SR, SC, 3) card units
    valid: np.ndarray
    fg: np.ndarray
    m_pix: np.ndarray        # (H, W, 3) per-pixel card units over the ROI
    card_row: np.ndarray
    card_ok: bool            # False in card mode with a failed card (fallback): alarms become WATCH


def stage_of(state: CamState, t: float, cfg: Config) -> tuple[str, float | None]:
    days = None if state.casing_t is None else (t - state.casing_t) / DAY
    if state.pinning_t is not None and t >= state.pinning_t:
        return "fruiting", days
    if days is None:
        return "unknown", None
    return ("fruiting" if days >= cfg["stage.pinning_day"] else "case_run"), days


def update_casing_reference(state: CamState, fd: FrameData, cfg: Config) -> CamState:
    """Median F_G of the first casing_frames OK frames starting ref_delay_h after the reference event."""
    ref_t0, delay = state.ref_t0, state.ref_delay_h
    if ref_t0 is None:          # no event at all: implicit start at the first OK frame (design is silent)
        ref_t0, delay = fd.t, cfg["references.start_delay_h"]
        state = state.but(ref_t0=ref_t0, ref_delay_h=delay)
    if state.casing_fg is not None or fd.t < ref_t0 + delay * HOUR:
        return state
    col = np.concatenate([state.casing_collect, fd.fg[None]])
    if len(col) >= cfg["references.casing_frames"]:
        return state.but(casing_collect=col[:0], casing_fg=np.median(col, axis=0).astype(np.float32))
    return state.but(casing_collect=col)


def _caps_for_region(reg: rg.Region, fd: FrameData, geo: Geometry, anchor_eff: np.ndarray, bm_ref: np.ndarray,
                     ring: Ring, cfg: Config) -> tuple[np.ndarray, int]:
    gain = bm_ref / np.maximum(ring.bm[-1], 1e-6)
    pmin = (fd.m_pix * gain).min(axis=-1)
    ys, xs = np.nonzero(reg.mask)
    sr, sc = geo.sub_shape
    box = (max(ys.min() - 1, 0), min(ys.max() + 2, sr), max(xs.min() - 1, 0), min(xs.max() + 2, sc))
    bg = float(np.median(anchor_eff[reg.mask].min(axis=-1)))
    thresh = 0.5 * (float(reg.w.min()) + bg)
    mm_px = float(geo.mm_per_px[box[0]:box[1], box[2]:box[3]].mean())
    return mush.cap_cover(pmin, box, thresh, mm_px, geo.sub, geo.sub_shape, cfg)


def _spreading(diam: float, g1: float, g2: float, cfg: Config) -> bool:
    """Growth part of the mushroom guard (v2.1 item 8): wider than any young cap and growing at >= mushroom.growth_max."""
    lim = cfg["mushroom.growth_max"]
    if diam > cfg["mushroom.growth_diam_hard_mm"]:          # beyond any cap size: the recent window alone is enough
        return bool(np.isfinite(g2) and g2 >= lim)
    return diam > cfg["mushroom.growth_diam_mm"] and rg.sustained(g1, g2, lim)


def _cap_outgrows_limit(reg: rg.Region, cover: np.ndarray, ring: Ring, geo: Geometry, t: float, cfg: Config,
                        pauses=()) -> bool:
    """Mushroom guard (v2.1 item 8, v2.2 C6b): a cap-like patch is a spreading round patch (cobweb, mycelium), not a
    cap, when its cap-like coverage grows (see `_spreading`) OR, since the cap history only starts when the patch is
    first seen, when the white region itself grows the same way (so a new patch is not a cap for its first day)."""
    idx = np.nonzero(np.isin(ring.t, reg.ts))[0]
    stack = ring.cap[idx].copy()
    stack[-1] = cover
    hist = rg._area_series(stack, reg.support, geo.area)
    diam = 2.0 * float(np.sqrt(max(hist[-1], 0.0) / np.pi))
    g1, g2, _ = rg.growth(reg.ts, hist, t, cfg, pauses)
    if _spreading(diam, g1, g2, cfg):
        return True
    return _spreading(2.0 * float(np.sqrt(max(reg.area, 0.0) / np.pi)), reg.g1, reg.g2, cfg)


def _cap_persistent(reg: rg.Region, cover: np.ndarray, ring: Ring, cfg: Config) -> bool:
    """v2.2 C6b: cap-like coverage inside the region in each of the last mushroom.persist_frames frames (this one
    included). A transient cap-like blob stays WATCH; a real cap persists for days."""
    n = int(cfg["mushroom.persist_frames"])
    stack = ring.cap[-n:].copy()
    if len(stack) < n:
        return False
    stack[-1] = cover
    return bool(((stack * reg.support[None]).reshape(n, -1).sum(axis=1) > 0).all())


def _white_regions(state: CamState, fd: FrameData, ring: Ring, geo: Geometry, ref, stage: str, cfg: Config):
    """Returns (regions, active, anchor, bm_ref, ring, ev). `ref` is the rolling reference array or None."""
    if ref is None:
        return [], state.white_active, state.white_anchor, state.bm_ref, ring, None
    prev_cap = state.ring.cap[-1] > 0 if len(state.ring) else np.zeros(geo.sub_shape, bool)
    sigma = rules.noise_sigma(ring, ref, fd.t, cfg)
    ev = rules.white_evidence(fd.m, fd.valid, ref, sigma, state.white_active | prev_cap, cfg)
    active, anchor = rules.white_update(ev, fd.m, fd.valid, ref, state.white_active, state.white_anchor, cfg)
    finite = np.isfinite(ref).all(axis=-1)
    bm_ref = state.bm_ref if (state.white_active.any() and state.bm_ref is not None) else rs.bed_median(ref, finite)
    # sub-cells without a reference (valid in under half of its frames): background = bed colour, so coverage is
    # about zero there instead of inflated by a black background (review M3)
    anchor_eff = np.where(active[..., None], anchor, np.where(finite[..., None], ref, bm_ref))
    fruiting = stage == "fruiting"
    regs = rg.build_white_regions(active, ev.cand if fruiting else np.zeros_like(active), ring, anchor_eff,
                                  bm_ref, ev.d, geo.area, fd.t, cfg,
                                  min_area=cfg["region.A_min"] * cfg["region.off_factor"], pauses=state.pauses)
    cap_now = np.zeros(geo.sub_shape, np.float32)
    if fruiting:
        rejected = []
        for reg in regs:
            cover, reg.n_caps = _caps_for_region(reg, fd, geo, anchor_eff, bm_ref, ring, cfg)
            if reg.n_caps and (_cap_outgrows_limit(reg, cover, ring, geo, fd.t, cfg, state.pauses)
                               or not _cap_persistent(reg, cover, ring, cfg)):
                rejected.append(reg)                     # a spreading or transient patch, not a cap: not subtracted
                reg.n_caps = 0
            cap_now = np.maximum(cap_now, cover)
        cap = ring.cap.copy()
        cap[-1] = cap_now                                # the raw cap-like measurement stays in the ring (guard stays sticky)
        ring = replace(ring, cap=cap)
        for reg in regs:
            use = ring
            if any(reg is r for r in rejected):          # identity: Region holds arrays, == would be ambiguous
                use = replace(ring, cap=np.where(reg.support[None], 0.0, ring.cap).astype(ring.cap.dtype))
            rg.set_diffuse(reg, use, geo.area, fd.t, cfg, state.pauses)
    return [r for r in regs if (r.mask & active).any()], active, anchor, bm_ref, ring, ev


def _evidence(reg: rg.Region, fruiting: bool, cfg: Config) -> tuple[bool, bool]:
    a_min, g_on = cfg["region.A_min"], cfg["white.g_on"]
    off_lim = a_min * cfg["region.off_factor"]
    if reg.rule == "green":
        return reg.area >= a_min, reg.area < off_lim
    if fruiting and reg.diffuse is not None:
        q, g = reg.diffuse, reg.diffuse_g
    else:
        q, g = reg.area, (reg.g1, reg.g2)
    return bool(q >= a_min and rg.sustained(g[0], g[1], g_on)), bool(q < off_lim)


def _label(reg: rg.Region, stage: str, state: CamState, t: float, card_ok: bool, cfg: Config) -> str:
    a_min = cfg["region.A_min"]
    if reg.rule == "green":
        if reg.state == mc.FLAGGED:
            first, last = state.white_first_t[reg.support], state.white_last_t[reg.support]
            seen = np.isfinite(first) & (first <= t - cfg["region.green_after_white_min_d"] * DAY) \
                & (last >= t - cfg["region.green_after_white_max_d"] * DAY)
            lab = "GREEN_AFTER_WHITE" if seen.any() else "GREEN_MOLD"
        else:
            lab = "WATCH" if reg.state == mc.WATCH else "CLEAR"
    elif reg.state == mc.FLAGGED:
        # unknown stage (no casing event logged) gets the same WATCH-only policy as the case run (review H2)
        if cfg["white.alarm_policy"] == "watch_only":      # v2.1 item 6: colour and shape cannot name a white cause
            reg.extra["white_anomaly"] = True
            lab = "WATCH"
        else:
            lab = "WATCH" if (stage in ("case_run", "unknown") and not cfg["white.alarm_in_case_run"]) else "WHITE_ANOMALY"
    elif stage == "fruiting" and reg.diffuse is not None and reg.area >= a_min and reg.diffuse < a_min:
        lab = "PROBABLE_MUSHROOM"
    else:
        lab = "WATCH" if (reg.state == mc.WATCH or reg.area >= a_min) else "CLEAR"
    return "WATCH" if (lab in ALARM_REGION_LABELS and not card_ok) else lab


def _cell_report(regs: list[rg.Region], fd: FrameData, geo: Geometry, cfg: Config) -> CellOutput:
    k, shape = geo.k, geo.cell_shape
    area = {"white": np.zeros(geo.sub_shape), "green": np.zeros(geo.sub_shape)}
    rate = {"white": np.zeros(geo.sub_shape), "green": np.zeros(geo.sub_shape)}
    rank = {"CLEAR": 0, "WATCH": 1, "PROBABLE_MUSHROOM": 2, "WHITE_ANOMALY": 3, "GREEN_AFTER_WHITE": 4, "GREEN_MOLD": 4}
    labels = np.full(shape, "CLEAR", dtype=object)
    for reg in regs:
        per = reg.cover * geo.area
        area[reg.rule] += per
        if np.isfinite(reg.g24) and reg.area > 0:
            rate[reg.rule] += per * (reg.g24 / reg.area)
        for r, c in {(y // k, x // k) for y, x in zip(*np.nonzero(reg.mask))}:
            if rank[reg.label] > rank[labels[r, c]]:
                labels[r, c] = reg.label
    n_valid = cell_sum(fd.valid.astype(int), k)
    for r in range(shape[0]):
        for c in range(shape[1]):
            if geo.excluded[r, c]:
                labels[r, c] = "MASKED"
            elif n_valid[r, c] < cfg["cell.min_valid_frac"] * k * k and labels[r, c] == "CLEAR":
                labels[r, c] = "UNKNOWN"
    mean = np.full((*shape, 3), np.nan)
    for r in range(shape[0]):
        for c in range(shape[1]):
            v = fd.valid[r * k:(r + 1) * k, c * k:(c + 1) * k]
            if v.any():
                mean[r, c] = np.median(fd.m[r * k:(r + 1) * k, c * k:(c + 1) * k][v], axis=0)
    return CellOutput(n_valid, mean, cell_sum(area["white"], k), cell_sum(area["green"], k),
                      cell_sum(rate["white"], k), cell_sum(rate["green"], k), labels)


def analyse(state: CamState, fd: FrameData, geo: Geometry, cfg: Config) -> tuple[CamState, list[rg.Region], CellOutput, dict]:
    """Run the rules on an OK frame. Returns the new state, labelled regions, the cell report and info."""
    ref_pair = rs.rolling_reference(state.ring, fd.t, cfg)
    ref, age = (None, None) if ref_pair is None else ref_pair
    stage, days = stage_of(state, fd.t, cfg)
    ring = rs.append(state.ring, fd.t, fd.m, fd.valid, fd.fg, np.zeros(geo.sub_shape, np.float32), fd.card_row, cfg)
    state = update_casing_reference(state, fd, cfg)
    g_active = rules.green_active(fd.fg, fd.valid, state.green_active, state.casing_fg, cfg)
    wregs, w_active, w_anchor, bm_ref, ring, _ = _white_regions(state, fd, ring, geo, ref, stage, cfg)
    gregs = rg.build_green_regions(g_active, ring, geo.area, fd.t, cfg, state.pauses)
    fruiting = stage == "fruiting"
    new_tables, labs = {}, {}
    nid = state.next_id
    for rule, regs, table, prev in (("white", wregs, state.table_white, state.white_label),
                                    ("green", gregs, state.table_green, state.green_label)):
        if rule == "white" and ref is None:
            new_tables[rule], labs[rule] = table, prev
            continue
        ev = [_evidence(r, fruiting, cfg) for r in regs]
        new_tables[rule], labs[rule], nid = mc.match_and_step(table, prev, regs, ev, fd.t, nid, cfg)
    regions = wregs + gregs
    for reg in regions:
        reg.label = _label(reg, stage, state, fd.t, fd.card_ok, cfg)
    first, last = state.white_first_t.copy(), state.white_last_t.copy()
    for reg in wregs:
        if reg.label in ("WATCH", "WHITE_ANOMALY"):
            first[reg.mask] = np.where(np.isfinite(first[reg.mask]), first[reg.mask], fd.t)
            last[reg.mask] = fd.t
    new = state.but(ring=ring, green_active=g_active, white_active=w_active, white_anchor=w_anchor, bm_ref=bm_ref,
                    green_label=labs["green"], white_label=labs["white"], table_green=new_tables["green"],
                    table_white=new_tables["white"], next_id=nid, white_first_t=first, white_last_t=last)
    info = {"ref_age_h": age, "stage": stage, "days": days, "ref_ok": ref is not None}
    return new, regions, _cell_report(regions, fd, geo, cfg), info


def analyse_green_only(state: CamState, fd: FrameData, geo: Geometry, cfg: Config) -> tuple[CamState, list[rg.Region]]:
    """Watering pause (v2.1 item 5): only the green rule runs. Wetting darkens casing, mycelium and caps but cannot
    produce green pixels (hue 80-200 deg with g > r in card units), so the green rule stays valid on a wet bed.
    White evidence, the ring, the casing reference and every white machine are left untouched: wet frames never
    become reference history. The frame is a temporary ring entry only, so the area history has the current point."""
    ring = rs.append(state.ring, fd.t, fd.m, fd.valid, fd.fg, np.zeros(geo.sub_shape, np.float32), fd.card_row, cfg)
    g_active = rules.green_active(fd.fg, fd.valid, state.green_active, state.casing_fg, cfg)
    regs = rg.build_green_regions(g_active, ring, geo.area, fd.t, cfg, state.pauses)
    ev = [_evidence(r, False, cfg) for r in regs]
    table, lab, nid = mc.match_and_step(state.table_green, state.green_label, regs, ev, fd.t, state.next_id, cfg)
    for reg in regs:
        reg.label = _label(reg, "unknown", state, fd.t, fd.card_ok, cfg)
    return state.but(green_active=g_active, green_label=lab, table_green=table, next_id=nid), regs
