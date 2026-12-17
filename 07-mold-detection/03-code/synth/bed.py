"""Procedural clean bed: compost + casing soil, white mycelium patches, mushroom caps."""
import cv2
import numpy as np

W, H = 640, 480


def fbm(rng, h=H, w=W, octaves=5, base=3, persistence=0.55):
    """Fractal value noise normalised to [0, 1]."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh = base * 2 ** o + 1
        gw = int(base * 2 ** o * w / h) + 1
        g = rng.random((gh, gw)).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= persistence
    lo, hi = out.min(), out.max()
    return (out - lo) / (hi - lo + 1e-9)


def _dist(cx, cy):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.hypot(xs - cx, ys - cy)


def make_bed(rng, cfg):
    """Return a state dict with the static base image and benign-growth objects."""
    compost = np.array([0.30, 0.20, 0.12], np.float32)
    casing = np.array([0.46, 0.36, 0.25], np.float32)
    n1, n2, n3 = fbm(rng), fbm(rng, octaves=6, base=6), fbm(rng, octaves=3, base=2)
    mix = np.clip((n3 - 0.40) / 0.2, 0, 1)[..., None]
    tex_a = (0.65 + 0.7 * n1)[..., None]
    tex_b = (0.75 + 0.5 * n2)[..., None]
    base = (1 - mix) * compost * tex_a + mix * casing * tex_b
    grain = cv2.GaussianBlur(rng.normal(0, 0.05, (H, W)).astype(np.float32), (0, 0), 0.8)
    base = np.clip(base + grain[..., None], 0, 1).astype(np.float32)

    margin = 90
    patches = []
    for _ in range(int(cfg.get("mycelium_patches", 0))):
        cx = float(rng.uniform(margin, W - margin))
        cy = float(rng.uniform(margin, H - margin))
        patches.append({
            "cx": cx, "cy": cy,
            "r0": float(rng.uniform(18, 32)),
            "growth": float(cfg.get("mycelium_growth", 0.8)) * float(rng.uniform(0.7, 1.3)),
            "dist": _dist(cx, cy),
            "noise": fbm(rng, octaves=4, base=4),
        })
    fibre = fbm(rng, octaves=6, base=10, persistence=0.7)

    caps = []
    for _ in range(int(cfg.get("caps", 0))):
        caps.append({
            "cx": float(rng.uniform(40, W - 40)), "cy": float(rng.uniform(40, H - 40)),
            "rmax": float(rng.uniform(9, 17)),
            "t0": int(rng.integers(0, max(1, int(cfg["n_frames"]) // 3))),
            "grow": float(cfg.get("cap_growth", 0.5)) * float(rng.uniform(0.7, 1.3)),
            "tint": float(rng.uniform(0.0, 1.0)),
        })
    return {"base": base, "patches": patches, "fibre": fibre, "caps": caps}


def mycelium_alpha(state, t):
    field = np.zeros((H, W), np.float32)
    for p in state["patches"]:
        r = p["r0"] + p["growth"] * t
        v = np.clip((r + 26 * (p["noise"] - 0.5) * 2 - p["dist"]) / 12.0, 0, 1)
        field = np.maximum(field, v)
    return field * (0.30 + 0.55 * state["fibre"])


def cap_radius(c, t):
    if t < c["t0"] or ("t1" in c and t >= c["t1"]):   # t1: harvest (v3 only)
        return 0.0
    return min(c["rmax"], 1.5 + c["grow"] * (t - c["t0"]))


def draw_caps(img, state, t):
    for c in state["caps"]:
        r = cap_radius(c, t)
        if r < 1.0:
            continue
        x0, x1 = max(0, int(c["cx"] - r - 6)), min(W, int(c["cx"] + r + 7))
        y0, y1 = max(0, int(c["cy"] - r - 6)), min(H, int(c["cy"] + r + 7))
        ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot(xs - c["cx"], ys - c["cy"])
        shadow = np.clip((r + 4 - np.hypot(xs - c["cx"] - 2.5, ys - c["cy"] - 2.5)) / 4, 0, 1)
        a = np.clip((r - d) / 1.2, 0, 1)
        shade = 0.78 + 0.35 * np.clip(1 - d / max(r, 1), 0, 1)
        col = np.array([0.86, 0.78, 0.64], np.float32) * (1 - 0.35 * c["tint"]) + \
            np.array([0.55, 0.38, 0.25], np.float32) * 0.35 * c["tint"]
        if c.get("stipe"):  # v3: pale stipe below the cap
            sa = np.clip(1 - np.abs(xs - c["cx"]) / (0.28 * r + 0.5), 0, 1) * np.clip((ys - c["cy"]) / max(r, 1), 0, 1) \
                * np.clip((1.9 * r - (ys - c["cy"])) / 2.0, 0, 1)
            sp = img[y0:y1, x0:x1]
            sp[:] = sp * (1 - 0.8 * sa[..., None]) + np.array([0.88, 0.84, 0.76], np.float32) * 0.8 * sa[..., None]
        patch = img[y0:y1, x0:x1]
        patch *= (1 - 0.35 * shadow)[..., None]
        patch[:] = patch * (1 - a[..., None]) + col * shade[..., None] * a[..., None]
    return img
