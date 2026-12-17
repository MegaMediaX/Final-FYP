"""v2b scenario library: v2 scenarios plus a reference card, card faults, casing/pinning events and mushrooms.

Added on top of scenarios_v2 (which is not modified). Names do not collide with the v2 names.
  nomold_card_17d              the v2 no-mold run with a healthy card
  nomold_card_dirty_17d        card yellows and gets blotches from day 6 (needs cleaning), stays dirty
  nomold_card_shadow_17d       card half shadowed for 6 h (day 4) and for 30 h (day 10)
  nomold_card_removed_17d      card removed for 30 h from day 8
  moldmush_<sub>_<v>mm_<pos>   a v2 mold run with 10 mushroom pins appearing while the mold grows (days 1-3 for 10 mm/day,
                               days 2-5 for 3 mm/day), card present
"""
from __future__ import annotations

import copy

from . import scenarios_v2 as sv2

SEEDS = {"CAM1": 101, "CAM2": 202}     # fresh: the delivered v2 data used seed 0 for both cameras
MOLD_SUBSTRATES = ("green_peat", "green_mycelium", "cobweb")
MOLD_SPEEDS = (3, 10)
MOLD_POSITIONS = ("centre", "edge")
MUSH_CAPS = 10
MUSH_WINDOW_DAYS = {3: (2, 5), 10: (1, 3)}   # integer days, cap_day_from..cap_day_to

NOMOLD = {
    "nomold_card_17d": [],
    "nomold_card_dirty_17d": [{"kind": "dirty", "start": 6 * 24, "ramp": 72}],
    "nomold_card_shadow_17d": [{"kind": "shadow", "start": 4 * 24 + 10, "dur": 6, "depth": 0.45},
                               {"kind": "shadow", "start": 10 * 24 + 8, "dur": 30, "depth": 0.45}],
    "nomold_card_removed_17d": [{"kind": "removed", "start": 8 * 24 + 6, "dur": 30}],
}


def _mold_name(sub, speed, pos):
    return f"moldmush_{sub}_{speed}mm_{pos}"


_MOLD = {_mold_name(s, v, p): (s, v, p) for s in MOLD_SUBSTRATES for v in MOLD_SPEEDS for p in MOLD_POSITIONS}


def names():
    return list(NOMOLD) + list(_MOLD)


def get(name: str, cam: str = "CAM1") -> dict:
    if name not in names():
        raise KeyError(f"unknown v2b scenario {name!r}")
    if name in NOMOLD:
        cfg = sv2.get("nomold_17d", cam)
        faults = copy.deepcopy(NOMOLD[name])
        cfg["pinning_from_caps"] = True
    else:
        sub, speed, pos = _MOLD[name]
        cfg = sv2.get(f"mold_{sub}_{speed}mm_{pos}", cam)
        lo, hi = MUSH_WINDOW_DAYS[speed]
        cfg.update({"caps": MUSH_CAPS, "cap_growth": 0.3, "cap_day_from": lo, "cap_day_to": hi,
                    "pinning_from_caps": True})
        faults = []
    cfg["name"] = name
    cfg["card"] = {"faults": faults}
    cfg["casing_at_start"] = True
    return cfg
