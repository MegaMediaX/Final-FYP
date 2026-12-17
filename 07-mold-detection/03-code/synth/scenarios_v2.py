"""v2 scenario library (design-v2 8.2): a 17-day no-mold run plus a matrix of mold events.

Time base: one frame per hour. Speeds are RADIAL growth in mm/day; MM_PER_PX is the wide-lens assumption of
design-v2 1.2 (about 680 mm across 640 px). v1 scenarios in scenarios.py are not touched.
"""
from __future__ import annotations

import copy

import numpy as np

from .scenarios import DEFAULT

MM_PER_PX = 680.0 / 640.0
MM2_PER_PX = MM_PER_PX ** 2
CADENCE_H = 1.0
FRAMES_PER_DAY = int(24 / CADENCE_H)
CYCLE_DAYS = 17
START_TIMESTAMP = "2026-03-01 00:00:00"
CAMERAS = {"CAM1": 0, "CAM2": 1, "CAM3": 2, "CAM4": 3, "CAM5": 4}   # CAM3-5: v3 streams (scenarios_v3)

SUBSTRATES = {  # name -> (event type, pinned mycelium patch radius px or None)
    "green_peat": ("green", None),
    "green_mycelium": ("green", 95.0),
    "teal_peat": ("teal", None),
    "cobweb": ("cobweb", 30.0),
}
SPEEDS = (1, 3, 10)                       # mm/day radial
DURATION_DAYS = {1: 14, 3: 7, 10: 4}      # long enough for 1 mm/day to reach ~600 mm2 and a slope window
EVENT_START_FRAME = 24                    # day 1
EVENT_R0_PX = 8.0                         # about 8.5 mm radius, 240 mm2: below any A_min in the design range
# Cell (row 2, col 4) of the 80 px grid occupies x 320-400, y 160-240; 80 px = 5 sub-cells of 16 px.
POSITIONS = {"centre": (360.0, 200.0), "edge": (400.0, 200.0), "corner": (400.0, 240.0)}
PATCH_FREE_RADIUS = 170.0                 # peat scenarios: no mycelium patch within this distance of the event


def _name(substrate, speed, pos):
    return f"mold_{substrate}_{speed}mm_{pos}"


_MOLD = {_name(s, v, p): (s, v, p) for s in SUBSTRATES for v in SPEEDS for p in POSITIONS}


def names():
    return ["nomold_17d"] + list(_MOLD)


def disturbance_schedule(cam: str, n_frames: int) -> dict:
    """Watering, fog, exposure steps and WB walk parameters, identical for every scenario of a camera
    (clipped to n_frames), so mold runs see the same kind of disturbance as the no-mold run."""
    ci = CAMERAS[cam]
    rng = np.random.default_rng([777, ci])
    n_all = CYCLE_DAYS * FRAMES_PER_DAY
    watering = []
    for day in range(1, CYCLE_DAYS, 2):
        watering.append({"frame": day * 24 + int(rng.integers(6, 11)), "depth": round(float(rng.uniform(0.25, 0.40)), 3),
                         "decay": round(float(rng.uniform(8.0, 14.0)), 2)})
    fog = []
    for day in range(CYCLE_DAYS):
        if rng.random() < 0.7:
            s = day * 24 + int(rng.integers(4, 8))
            fog.append({"start": s, "end": s + int(rng.integers(3, 6)), "peak": round(float(rng.uniform(0.25, 0.5)), 3)})
    fog.append({"start": 5 * 24 + 12, "end": 5 * 24 + 22, "peak": 0.45})
    ae = []
    for _ in range(4):
        ae.append({"frame": int(rng.integers(12, n_all - 12)), "dur": int(rng.integers(1, 5)),
                   "gain": round(float(rng.choice([-1, 1]) * rng.uniform(0.06, 0.10)), 3)})
    keep = lambda lst, key: [d for d in lst if d[key] < n_frames]  # noqa: E731
    return {"watering": keep(watering, "frame"), "fog": keep(fog, "start"), "ae_steps": keep(ae, "frame"),
            "wb_sigma": 0.03, "wb_rho": 0.98}


def _light(cam: str) -> dict:
    rng = np.random.default_rng([555, CAMERAS[cam]])
    return {"gain_amp": round(0.07 + 0.02 * CAMERAS[cam], 3), "period": 24.0, "drift": -0.0004,
            "temp_amp": 0.05, "temp_drift": 0.00015, "phase": round(float(rng.uniform(0, 2 * np.pi)), 3)}


def get(name: str, cam: str = "CAM1") -> dict:
    if name not in names():
        raise KeyError(f"unknown v2 scenario {name!r}")
    if cam not in CAMERAS:
        raise KeyError(f"unknown camera {cam!r}")
    cfg = copy.deepcopy(DEFAULT)
    ci = CAMERAS[cam]
    cfg.update({"name": name, "cam": cam, "camera_index": ci, "version": 2,
                "noise_sigma": 0.012 + 0.004 * ci, "light": _light(cam), "events": [],
                "mycelium_patches": 4, "mycelium_growth": 0.12, "caps": 0, "whitening_max": 0.0,
                "substrate": None, "speed_mm_day": None, "position": None, "pin_patch": None})
    if name == "nomold_17d":
        cfg.update({"n_frames": CYCLE_DAYS * FRAMES_PER_DAY, "caps": 12, "cap_growth": 0.2, "cap_day_from": 8,
                    "cap_day_to": 14, "whitening_max": 0.5, "whitening_start": 24, "whitening_len": 168,
                    "mycelium_growth": 0.25})
    else:
        sub, speed, pos = _MOLD[name]
        etype, pin_r = SUBSTRATES[sub]
        n = DURATION_DAYS[speed] * FRAMES_PER_DAY
        cx, cy = POSITIONS[pos]
        ev = {"type": etype, "start": EVENT_START_FRAME, "centre": [cx, cy], "r0": EVENT_R0_PX,
              "growth_rate": speed / MM_PER_PX / FRAMES_PER_DAY, "max_radius": 170.0,
              "whitish_frames": 12, "green_ramp": 24}
        if etype == "cobweb":
            ev["patch"] = 0
        cfg.update({"n_frames": n, "events": [ev], "substrate": sub, "speed_mm_day": speed, "position": pos,
                    "pin_patch": None if pin_r is None else {"cx": cx, "cy": cy, "r0": pin_r, "growth": 0.0}})
    cfg["disturbances"] = disturbance_schedule(cam, cfg["n_frames"])
    cfg["watering"] = cfg["disturbances"]["watering"]
    cfg["fog"] = cfg["disturbances"]["fog"]
    return cfg
