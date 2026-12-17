"""Per-camera detector state: an immutable dataclass of arrays and JSON-able values (persisted after every frame)."""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from .geometry import Geometry
from .refstore import Ring, empty_ring


@dataclass(frozen=True)
class AlarmState:
    latched: bool = False
    type: str | None = None
    since: float | None = None
    active: bool = False


@dataclass(frozen=True)
class CamState:
    camera: str
    ring: Ring
    pending: Ring                          # consecutive GLOBAL_EVENT frames waiting for a re-anchor
    green_active: np.ndarray
    white_active: np.ndarray
    white_anchor: np.ndarray               # (SR, SC, 3), valid where white_active
    green_label: np.ndarray                # (SR, SC) int32 machine ids
    white_label: np.ndarray
    white_first_t: np.ndarray              # (SR, SC) first time labelled WATCH/WHITE_ANOMALY, NaN never
    white_last_t: np.ndarray
    casing_collect: np.ndarray             # (K, SR, SC) F_G frames collected for the casing reference
    casing_fg: np.ndarray | None = None
    bm_ref: np.ndarray | None = None       # (3,) bed median at the white anchor epoch
    last_t: float | None = None
    last_ok_t: float | None = None
    prev_mu: np.ndarray | None = None
    install: dict | None = None            # card values at installation (white, chroma, ratio12)
    card_bad_since: float | None = None
    casing_t: float | None = None          # casing event (stage, days since casing)
    ref_t0: float | None = None            # start of the casing-reference collection (event time)
    ref_delay_h: float = 0.0
    pinning_t: float | None = None
    wet_start: float | None = None         # watering suppression period
    wet_pre: list | None = None
    wet_dark: bool = False                 # bed seen darker than the recovery band since the period began
    wet_n: int = 0                         # frames suppressed in the current period
    gross: bool = False                    # cumulative lighting change beyond ln 4 (DEGRADED)
    consec_global: int = 0
    starved_since: float | None = None
    degraded: str = ""
    ack_pending: bool = False
    alarm: AlarmState = AlarmState()
    table_green: dict = field(default_factory=dict)   # machine id -> machine dict
    table_white: dict = field(default_factory=dict)
    next_id: int = 1
    recent: list = field(default_factory=list)        # [[t, status], ...] last 24 h
    reanchors: int = 0
    pauses: list = field(default_factory=list)        # [[start, end], ...] watering-suppressed spans, last 72 h (v2.2 C2)
    card_hist: list = field(default_factory=list)     # [[t, W_r, W_g, W_b, veil, tint], ...] last gate_h hours

    def but(self, **kw) -> "CamState":
        return replace(self, **kw)


def new_state(camera: str, geo: Geometry) -> CamState:
    shape = geo.sub_shape
    z = np.zeros(shape, bool)
    nan = np.full(shape, np.nan)
    return CamState(
        camera=camera, ring=empty_ring(shape), pending=empty_ring(shape), green_active=z, white_active=z.copy(),
        white_anchor=np.zeros((*shape, 3), np.float32), green_label=np.zeros(shape, np.int32),
        white_label=np.zeros(shape, np.int32), white_first_t=nan, white_last_t=nan.copy(),
        casing_collect=np.zeros((0, *shape), np.float32))


def reset_cycle(state: CamState, geo: Geometry) -> CamState:
    """Everything that depends on the bed's reference history (casing, rebaseline, re-anchor of white)."""
    fresh = new_state(state.camera, geo)
    keep = {k: getattr(state, k) for k in ("install", "card_bad_since", "last_t", "last_ok_t", "prev_mu",
                                           "next_id", "casing_t", "pinning_t", "ack_pending", "alarm",
                                           "recent", "reanchors", "card_hist")}
    return replace(fresh, **keep)


def wipe_white(state: CamState, geo: Geometry) -> CamState:
    """Drop every white activation, anchor and white region machine (re-anchor, harvest)."""
    fresh = new_state(state.camera, geo)
    return state.but(white_active=fresh.white_active, white_anchor=fresh.white_anchor,
                     white_label=fresh.white_label, table_white={}, bm_ref=None)
