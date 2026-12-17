"""Mold events and global (non-mold) imaging effects."""
import cv2
import numpy as np

from .bed import H, W, fbm, _dist

WHITISH = np.array([0.88, 0.90, 0.84], np.float32)
GREEN = np.array([0.14, 0.42, 0.13], np.float32)
COBWEB = np.array([0.93, 0.93, 0.91], np.float32)
TEAL = np.array([0.10, 0.44, 0.40], np.float32)  # v2: teal-green mold (HF profile hue ~170 deg)


def setup_event(rng, ev, state):
    """Resolve centre (cobweb sits on a mycelium patch) and precompute static fields."""
    ev = dict(ev)
    if ev["type"] == "cobweb" and state["patches"]:
        p = state["patches"][int(ev.get("patch", 0)) % len(state["patches"])]
        ev["centre"] = [p["cx"], p["cy"]]
    else:
        cx, cy = ev["centre"]
        ev["centre"] = [float(cx), float(cy)]
    ev.setdefault("r0", 9.0)
    ev.setdefault("max_radius", 170.0)
    ev.setdefault("whitish_frames", 3)
    ev.setdefault("green_ramp", 4)
    rt = {
        "dist": _dist(*ev["centre"]),
        "shape": fbm(rng, octaves=3, base=3),
        "tex": fbm(rng, octaves=6, base=12, persistence=0.7),
        "fibre": fbm(rng, octaves=5, base=24, persistence=0.8),
    }
    return ev, rt


def event_radius(ev, t):
    if t < ev["start"]:
        return None
    return min(ev["max_radius"], ev["r0"] + ev["growth_rate"] * (t - ev["start"]))


def event_alpha(ev, rt, t):
    """Soft coverage alpha in [0,1]; ground-truth mask is alpha > 0.5."""
    r = event_radius(ev, t)
    if r is None:
        return None, None
    if ev["type"] == "cobweb_soft":  # v3: diffuse halo, irregular outline; truth (alpha > 0.5) is the contour d_eff = r
        d_eff = rt["dist"] * (1 + 0.45 * (rt["shape"] - 0.5)) + 5.0 * (rt["fibre"] - 0.5)
        x = np.clip((r - d_eff) / float(ev["rim_px"]) + 0.5, 0, 1)
        return (x * x * (3 - 2 * x)).astype(np.float32), (d_eff, r)
    d_eff = rt["dist"] * (1 + 0.45 * (rt["shape"] - 0.5))
    alpha = np.clip((r - d_eff) / 3.0, 0, 1).astype(np.float32)
    return alpha, (d_eff, r)


def paint_event(img, ev, rt, t):
    alpha, aux = event_alpha(ev, rt, t)
    if alpha is None:
        return alpha
    d_eff, r = aux
    tex = rt["tex"][..., None]
    if ev["type"] == "green":
        g = np.clip((t - ev["start"] - ev["whitish_frames"]) / ev["green_ramp"], 0, 1)
        g_loc = np.clip(g * (1.4 - 0.8 * d_eff / max(r, 1)), 0, 1)[..., None]
        col = (WHITISH * (1 - g_loc) + GREEN * g_loc) * (0.75 + 0.5 * tex)
        a = alpha[..., None] * 0.92
    elif ev["type"] == "teal":  # v2 addition: teal mold, no whitish stage, texture-modulated
        col = TEAL * (0.75 + 0.5 * tex)
        a = alpha[..., None] * 0.90
    else:  # cobweb (and cobweb_soft): wispy white, fibrous, semi-transparent
        col = COBWEB * (0.88 + 0.12 * rt["fibre"][..., None])
        a = (alpha * (0.45 + 0.45 * rt["fibre"]))[..., None]
    img[:] = img * (1 - a) + col * a
    return alpha


def watering(t, events):
    d = 0.0
    for w in events:
        if t >= w["frame"]:
            d += w["depth"] * np.exp(-(t - w["frame"]) / w["decay"])
    return d


def fog_level(t, events):
    a = 0.0
    for f in events:
        s, e = f["start"], f["end"]
        if s <= t <= e:
            mid = (s + e) / 2
            half = max((e - s) / 2, 1)
            a = max(a, f["peak"] * (1 - abs(t - mid) / half * 0.85))
    return a


def apply_globals(img, t, cfg, fog_map, rng, overlay=None):
    """Watering -> lighting -> fog -> sensor noise. img float RGB [0,1].

    overlay (v2b, optional): callable(img, light_rgb) painting scene objects that are lit like the bed but are not
    wetted by watering (the reference card); called after the lighting step, before fog."""
    d = watering(t, cfg.get("watering", []))
    if d > 0:
        img = img * np.array([1 - 0.55 * d, 1 - 0.50 * d, 1 - 0.40 * d], np.float32)
    L = cfg["light"]
    ph = L.get("phase", 0.0)
    gain = 1 + L["gain_amp"] * np.sin(2 * np.pi * t / L["period"] + ph) + L["drift"] * t
    k = L["temp_amp"] * np.sin(2 * np.pi * t / (L["period"] * 1.7) + ph + 1.0) + L.get("temp_drift", 0.0) * t
    light = gain * np.array([1 + k, 1.0, 1 - k], np.float32)
    img = img * light
    if overlay is not None:
        overlay(img, light)
    a = fog_level(t, cfg.get("fog", []))
    if a > 0.02:
        img = cv2.GaussianBlur(img, (0, 0), 0.5 + 2.5 * a)
        amap = (a * (0.7 + 0.3 * fog_map))[..., None]
        haze = np.array([0.80, 0.82, 0.84], np.float32) * gain
        img = img * (1 - amap) + haze * amap
    sig = cfg.get("noise_sigma", 0.012)
    img = img + rng.normal(0, sig, img.shape).astype(np.float32) \
        + rng.normal(0, sig * 0.5, img.shape[:2]).astype(np.float32)[..., None]
    return np.clip(img, 0, 1)
