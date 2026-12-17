"""CLI: python -m synth.generate --scenario NAME --out DIR --seed N"""
import argparse
import json
import os

import cv2
import numpy as np

from . import scenarios
from .bed import H, W, draw_caps, fbm, make_bed, mycelium_alpha
from .effects import apply_globals, event_radius, paint_event, setup_event

GRID_COLS, GRID_ROWS = 8, 6
PRESENT_THRESHOLD = 0.003  # cell counts as "mold present" if >=0.3% of its area is mold


def cell_fractions(mask):
    """mask: bool HxW -> (ROWS, COLS) float area fractions."""
    ch, cw = H // GRID_ROWS, W // GRID_COLS
    m = mask.astype(np.float32)[: ch * GRID_ROWS, : cw * GRID_COLS]
    return m.reshape(GRID_ROWS, ch, GRID_COLS, cw).mean(axis=(1, 3))


def render_sequence(cfg, seed):
    """Yield (frame_uint8_BGR, truth_mask_bool) for each frame."""
    rng = np.random.default_rng([seed, 0])
    state = make_bed(rng, cfg)
    fog_map = fbm(rng, octaves=3, base=2)
    events = []
    for ev in cfg["events"]:
        events.append(setup_event(rng, ev, state))
    cfg["events"] = [e for e, _ in events]  # resolved centres
    for t in range(cfg["n_frames"]):
        img = state["base"].copy()
        m = mycelium_alpha(state, t)[..., None]
        img = img * (1 - m) + np.array([0.86, 0.85, 0.80], np.float32) * m
        draw_caps(img, state, t)
        truth = np.zeros((H, W), bool)
        for ev, rt in events:
            alpha = paint_event(img, ev, rt, t)
            if alpha is not None:
                truth |= alpha > 0.5
        frng = np.random.default_rng([seed, 1000 + t])
        img = apply_globals(img, t, cfg, fog_map, frng)
        bgr = cv2.cvtColor((img * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR)
        yield bgr, truth


def generate(scenario, out_dir, seed=0, fmt="jpg", n_frames=None):
    cfg = scenarios.get(scenario)
    if n_frames:
        cfg["n_frames"] = int(n_frames)
    cfg["seed"] = seed
    os.makedirs(out_dir, exist_ok=True)
    frames_gt = []
    params = [cv2.IMWRITE_JPEG_QUALITY, 92] if fmt == "jpg" else []
    for t, (bgr, truth) in enumerate(render_sequence(cfg, seed)):
        fname = f"frame_{t:04d}.{fmt}"
        cv2.imwrite(os.path.join(out_dir, fname), bgr, params)
        frac = cell_fractions(truth)
        frames_gt.append({
            "frame": t, "file": fname,
            "any_mold": bool((frac >= PRESENT_THRESHOLD).any()),
            "total_area_fraction": round(float(truth.mean()), 6),
            "mold_present": (frac >= PRESENT_THRESHOLD).tolist(),
            "area_fraction": np.round(frac, 5).tolist(),
        })
    events_gt = []
    for ev in cfg["events"]:
        e = {k: ev[k] for k in ("type", "start", "centre", "growth_rate", "r0", "max_radius")}
        e["radius_per_frame"] = [event_radius(ev, t) for t in range(cfg["n_frames"])]
        if ev["type"] == "green":
            e["whitish_frames"] = ev["whitish_frames"]
            e["green_ramp"] = ev["green_ramp"]
        events_gt.append(e)
    gt = {
        "scenario": scenario, "seed": seed, "image_size": {"width": W, "height": H},
        "grid": {"cols": GRID_COLS, "rows": GRID_ROWS,
                 "cell_px": [W // GRID_COLS, H // GRID_ROWS],
                 "present_threshold": PRESENT_THRESHOLD},
        "n_frames": cfg["n_frames"], "events": events_gt, "frames": frames_gt,
    }
    with open(os.path.join(out_dir, "ground_truth.json"), "w") as f:
        json.dump(gt, f, indent=1)
    with open(os.path.join(out_dir, "scenario_config.json"), "w") as f:
        json.dump(cfg, f, indent=1)
    return gt


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m synth.generate")
    ap.add_argument("--scenario", required=True, help="name, or 'all', or 'list'")
    ap.add_argument("--out", help="output dir (for 'all': one subdir per scenario)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--format", choices=["jpg", "png"], default="jpg")
    ap.add_argument("--frames", type=int, help="override number of frames")
    a = ap.parse_args(argv)
    if a.scenario == "list":
        print("\n".join(scenarios.names()))
        return
    if not a.out:
        ap.error("--out is required")
    names = scenarios.names() if a.scenario == "all" else [a.scenario]
    for n in names:
        d = os.path.join(a.out, n) if a.scenario == "all" else a.out
        gt = generate(n, d, a.seed, a.format, a.frames)
        print(f"{n}: {gt['n_frames']} frames, {len(gt['events'])} events -> {d}")


if __name__ == "__main__":
    main()
