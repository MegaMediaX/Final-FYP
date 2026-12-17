"""v3 scenario library: the fresh CAM3 evaluation stream (diagnosis-cobweb-suppression.md section 6).

Three independent no-mold beds/rigs (CAM3, CAM4, CAM5; own bed seed, own disturbance timeline, own light phase and
card position). Only CAM3 carries the mold, cobweb and white-control matrix; CAM4 and CAM5 carry the no-mold runs
(false-alarm camera-weeks). Parameters below were fixed from physical reasoning before any detector was run.

Disturbance models (watering "A" / "B", light variants):
  A  the v2/v2b timeline model (watering every 2nd day, 25-40 % depth, 8-14 h decay, fog on 70 % of days), comparability
  B  "light, frequent": watering daily, 5-12 % red-channel darkening (depth 0.09-0.22 in effects.watering terms,
     red factor 1 - 0.55 d), 10-18 h decay (longer drying); fog and AE steps as in A.
  light  v2 (old, "harsh": amplitude 0.08, drift -0.0004/h, colour term), gentle (amp 0.05, no drift: AE-locked LED
         chamber, 1.1x), moderate (amp 0.17, no drift: daylit room, 1.4x).

Scenario names (CAM3 unless noted; "_wB" suffix = watering model B + gentle light, a sensitivity repeat):
  nomold_A_17d / nomold_B_17d       no-mold, card healthy (every camera)
  nomold_C_17d  nomold_D_17d  nomold_E_17d   CAM3 light/watering contrast runs (B+1.4x, B+old harsh light, A+gentle)
  nomold_card_17d  nomold_card_{dirty,shadow,removed}_17d   model A, card healthy / faulted (v2b card faults)
  green_<sub>_<v>mm_<pos>           green/teal, event from day 3, caps (pins) while it grows
  cobweb_<bare|myc>_<soft|sharp>_<v>mm_<pos>   cobweb from day 10-14 of a 17-day run (mature references, cropping phase)
  cobweb_bare_soft_10mm_centre_capcover        cobweb over a cluster of caps
  white_breakthrough / white_fruiting / white_pinclumps / white_harvest   white negative controls
"""
from __future__ import annotations

import copy
import zlib

import numpy as np

from . import scenarios_v2 as sv2

SEEDS = {"CAM3": 303, "CAM4": 404, "CAM5": 505}      # bed + frame-noise seeds (v2b used 101 and 202)
STREAMS = tuple(SEEDS)
DAYS = sv2.CYCLE_DAYS
N17 = DAYS * sv2.FRAMES_PER_DAY
NOISE_SIGMA = {"CAM3": 0.014, "CAM4": 0.016, "CAM5": 0.013}

COBWEB_SPEEDS = (5, 10, 20, 40)                      # mm/day radial (design 8.2 S5)
SHARP_SET = (("bare", 5, "centre"), ("bare", 20, "centre"), ("myc", 5, "centre"), ("myc", 20, "centre"))
SENS_COBWEB = (("bare", "soft", 5, "centre"), ("bare", "soft", 10, "centre"), ("bare", "soft", 40, "centre"))
GREEN_SUBS = ("green_peat", "green_mycelium", "teal_peat")
GREEN_SPEEDS = (3, 10)
GREEN_START_DAY = 3
GREEN_TOTAL_DAYS = {3: 13, 10: 9}                    # start day 3 + the v2 duration (7 d at 3 mm, 4 d at 10 mm) + 3 d
POSITIONS = tuple(sv2.POSITIONS)
MUSH_CAPS = 10
CARD_FAULTS = {
    "nomold_card_17d": [],
    "nomold_card_dirty_17d": [{"kind": "dirty", "start": 6 * 24, "ramp": 72}],
    "nomold_card_shadow_17d": [{"kind": "shadow", "start": 4 * 24 + 10, "dur": 6, "depth": 0.45},
                               {"kind": "shadow", "start": 10 * 24 + 8, "dur": 30, "depth": 0.45}],
    "nomold_card_removed_17d": [{"kind": "removed", "start": 8 * 24 + 6, "dur": 30}],
}
WHITE_CONTROLS = ("white_breakthrough", "white_fruiting", "white_pinclumps", "white_harvest")
_VARIANT_NOMOLD = {"nomold_C_17d": ("B", "moderate"), "nomold_D_17d": ("B", "v2"), "nomold_E_17d": ("A", "gentle")}


def _cobweb_name(ground, edge, speed, pos, suffix=""):
    return f"cobweb_{ground}_{edge}_{speed}mm_{pos}{suffix}"


_GREEN_SHORT = {"green_peat": "peat", "green_mycelium": "mycelium", "teal_peat": "teal"}


def _green_name(sub, speed, pos, suffix=""):
    return f"green_{_GREEN_SHORT[sub]}_{speed}mm_{pos}{suffix}"


def _cobweb_table():
    t = {}
    for ground in ("bare", "myc"):
        for sp in COBWEB_SPEEDS:
            for pos in POSITIONS:
                t[_cobweb_name(ground, "soft", sp, pos)] = (ground, "soft", sp, pos, "A")
    for ground, sp, pos in SHARP_SET:
        t[_cobweb_name(ground, "sharp", sp, pos)] = (ground, "sharp", sp, pos, "A")
    for ground, edge, sp, pos in SENS_COBWEB:
        t[_cobweb_name(ground, edge, sp, pos, "_wB")] = (ground, edge, sp, pos, "B")
    t["cobweb_bare_soft_10mm_centre_capcover"] = ("bare", "soft", 10, "centre", "A")
    return t


def _green_table():
    t = {}
    for sub in GREEN_SUBS:
        for sp in GREEN_SPEEDS:
            for pos in POSITIONS:
                t[_green_name(sub, sp, pos)] = (sub, sp, pos, "A")
    t[_green_name("green_peat", 3, "centre", "_wB")] = ("green_peat", 3, "centre", "B")
    t[_green_name("green_peat", 10, "centre", "_wB")] = ("green_peat", 10, "centre", "B")
    return t


_COBWEB, _GREEN = _cobweb_table(), _green_table()


def names(cam: str = "CAM3") -> list[str]:
    if cam not in SEEDS:
        raise KeyError(f"unknown v3 camera {cam!r}")
    if cam != "CAM3":
        return ["nomold_A_17d", "nomold_B_17d"]
    return (["nomold_A_17d", "nomold_B_17d"] + list(_VARIANT_NOMOLD) + list(CARD_FAULTS) + list(WHITE_CONTROLS)
            + list(_GREEN) + list(_COBWEB))


# ---- disturbance and light models -------------------------------------------------------------------------------------
def watering_mild(cam: str, n_frames: int) -> list[dict]:
    rng = np.random.default_rng([888, sv2.CAMERAS[cam]])
    out = []
    for day in range(DAYS):
        out.append({"frame": day * 24 + int(rng.integers(6, 11)), "depth": round(float(rng.uniform(0.09, 0.22)), 3),
                    "decay": round(float(rng.uniform(10.0, 18.0)), 2)})
    return [w for w in out if w["frame"] < n_frames]


def disturbances(cam: str, n_frames: int, model: str) -> dict:
    d = sv2.disturbance_schedule(cam, n_frames)        # model A: the v2/v2b generator, independent timeline per camera
    if model == "B":
        d["watering"] = watering_mild(cam, n_frames)
    return d


def v2_light(cam: str) -> dict:
    """The old (v2/v2b) light model with its CAM1 amplitude, phase drawn per camera."""
    rng = np.random.default_rng([555, sv2.CAMERAS[cam]])
    return {"gain_amp": 0.08, "period": 24.0, "drift": -0.0004, "temp_amp": 0.05, "temp_drift": 0.00015,
            "phase": round(float(rng.uniform(0, 2 * np.pi)), 3)}


def light(cam: str, variant: str) -> dict:
    ph = v2_light(cam)["phase"]
    if variant == "v2":
        return v2_light(cam)
    if variant == "gentle":
        return {"gain_amp": 0.05, "period": 24.0, "drift": 0.0, "temp_amp": 0.01, "temp_drift": 0.0, "phase": ph}
    if variant == "moderate":
        return {"gain_amp": 0.17, "period": 24.0, "drift": 0.0, "temp_amp": 0.03, "temp_drift": 0.0, "phase": ph}
    raise KeyError(variant)


def light_swing(L: dict) -> float:
    """Per-day peak-to-peak gain ratio of the cycle alone (max/min), without the slow drift."""
    a = L["gain_amp"]
    return (1 + a) / (1 - a)


def _base(cam: str, model: str, light_variant: str, n_frames: int) -> dict:
    cfg = sv2.get("nomold_17d", cam)                   # v2 no-mold backdrop (12 caps from day 8, whitening, patches)
    cfg.update({"noise_sigma": NOISE_SIGMA[cam], "light": light(cam, light_variant), "n_frames": n_frames,
                "pinning_from_caps": True, "casing_at_start": True})
    cfg["disturbances"] = disturbances(cam, n_frames, model)
    cfg["watering"], cfg["fog"] = cfg["disturbances"]["watering"], cfg["disturbances"]["fog"]
    cfg["card"] = {"faults": []}
    cfg["v3"] = {"stream": cam, "seed": SEEDS[cam], "watering_model": model, "light_variant": light_variant,
                 "light_swing_x": round(light_swing(cfg["light"]), 3), "light_drift_per_h": cfg["light"]["drift"],
                 "set": "primary", "edge": None, "ground": None}
    return cfg


def _sens_set(name):
    return "sensitivity" if name.endswith("_wB") or name in _VARIANT_NOMOLD else "primary"


def get(name: str, cam: str = "CAM3") -> dict:
    if name not in names(cam):
        raise KeyError(f"unknown v3 scenario {name!r} for {cam}")
    if name == "nomold_A_17d":
        cfg = _base(cam, "A", "v2", N17)
    elif name == "nomold_B_17d":
        cfg = _base(cam, "B", "gentle", N17)
        cfg["v3"]["set"] = "sensitivity"
    elif name in _VARIANT_NOMOLD:
        m, lv = _VARIANT_NOMOLD[name]
        cfg = _base(cam, m, lv, N17)
        cfg["v3"]["set"] = "contrast" if lv == "v2" or lv == "moderate" else "sensitivity"
    elif name in CARD_FAULTS:
        cfg = _base(cam, "A", "v2", N17)
        cfg["card"] = {"faults": copy.deepcopy(CARD_FAULTS[name])}
    elif name in WHITE_CONTROLS:
        cfg = _white(name, cam)
    elif name in _GREEN:
        cfg = _green(name, cam)
    else:
        cfg = _cobweb(name, cam)
    cfg["name"] = name
    cfg["v3"]["scenario"] = name
    return cfg


def _white(name, cam):
    cfg = _base(cam, "A", "v2", N17)
    cfg["v3"]["set"] = "white_control"
    if name == "white_breakthrough":
        cfg.update({"mycelium_patches": 6, "mycelium_growth": 0.6})
    elif name == "white_fruiting":
        cfg.update({"whitening_max": 0.9, "whitening_start": 6 * 24, "whitening_len": 168})
    elif name == "white_pinclumps":
        cfg.update({"caps": 15, "cap_growth": 0.25, "cap_day_from": 8, "cap_day_to": 12,
                    "cap_clusters": {"centres": [[150, 120], [470, 330], [250, 350]], "per": 5}})
    else:  # white_harvest: caps picked on day 15
        cfg.update({"caps": 14, "cap_growth": 0.25, "cap_day_from": 8, "cap_day_to": 12,
                    "harvest": {"frame": 15 * 24}})
    return cfg


def _green(name, cam):
    sub, speed, pos, model = _GREEN[name]
    cfg = sv2.get(f"mold_{sub}_{speed}mm_{pos}", cam)    # v2 event definition; re-timed below
    n = GREEN_TOTAL_DAYS[speed] * 24
    start = GREEN_START_DAY * 24
    cfg["events"][0]["start"] = start
    lv = "gentle" if model == "B" else "v2"
    cfg.update({"n_frames": n, "noise_sigma": NOISE_SIGMA[cam], "light": light(cam, lv), "caps": MUSH_CAPS,
                "cap_growth": 0.3, "cap_day_from": GREEN_START_DAY + (1 if speed == 10 else 2),
                "cap_day_to": GREEN_START_DAY + (3 if speed == 10 else 5), "pinning_from_caps": True,
                "casing_at_start": True, "card": {"faults": []}})
    cfg["disturbances"] = disturbances(cam, n, model)
    cfg["watering"], cfg["fog"] = cfg["disturbances"]["watering"], cfg["disturbances"]["fog"]
    cfg["v3"] = {"stream": cam, "seed": SEEDS[cam], "watering_model": model, "light_variant": lv,
                 "light_swing_x": round(light_swing(cfg["light"]), 3), "light_drift_per_h": cfg["light"]["drift"],
                 "set": _sens_set(name), "edge": None, "ground": "mycelium" if sub == "green_mycelium" else "bare",
                 "speed_mm_day": speed, "event_start_day": GREEN_START_DAY}
    return cfg


def _cobweb(name, cam):
    ground, edge, speed, pos, model = _COBWEB[name]
    lv = "gentle" if model == "B" else "v2"
    cfg = _base(cam, model, lv, N17)
    r = np.random.default_rng([4242, zlib.crc32(name.encode())])
    day = int(r.integers(10, 15))                      # start day 10-14 after casing
    rim_mm = round(float(r.uniform(5.0, 15.0)), 1)
    cx, cy = sv2.POSITIONS[pos]
    ev = {"type": "cobweb_soft" if edge == "soft" else "cobweb", "start": day * 24 + int(r.integers(0, 24)),
          "centre": [cx, cy], "r0": sv2.EVENT_R0_PX, "growth_rate": speed / sv2.MM_PER_PX / sv2.FRAMES_PER_DAY,
          "max_radius": 170.0, "whitish_frames": 12, "green_ramp": 24}
    if edge == "soft":
        ev["rim_px"] = round(rim_mm / sv2.MM_PER_PX, 2)
    elif ground == "myc":
        ev["patch"] = 0                                 # sharp cobweb: setup_event centres it on patch 0 (pinned below)
    cfg.update({"events": [ev], "substrate": "cobweb", "speed_mm_day": speed, "position": pos,
                "pin_patch": {"cx": cx, "cy": cy, "r0": 95.0, "growth": 0.0} if ground == "myc" else None})
    if edge == "sharp" and ground == "bare":
        # the sharp type snaps to a mycelium patch; for bare casing use the soft type's placement with a sharp edge
        ev["type"] = "cobweb_sharp_free"
    cfg["v3"].update({"edge": edge, "ground": "mycelium" if ground == "myc" else ground, "speed_mm_day": speed, "event_start_day": day,
                      "rim_mm": rim_mm if edge == "soft" else None, "set": "contrast" if edge == "sharp" else _sens_set(name)})
    if name.endswith("_capcover"):
        cfg["caps_near"] = {"centre": [cx, cy], "n": 6, "spread": 40.0}
        cfg["v3"]["set"] = "primary"
    return cfg
