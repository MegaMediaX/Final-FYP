"""v2 generator: ESP32-style JPEG frames, timestamped names, mm2 ground truth, two camera streams.

    python -m synth.generate_v2 --scenario list
    python -m synth.generate_v2 --scenario nomold_17d --cam CAM1 --out DIR --seed 0
    python -m synth.generate_v2 --scenario all --cams CAM1,CAM2 --out ROOT --seed 0 [--jobs 4]

Layout: ROOT/<CAM>/<scenario>/CAMn_YYYYMMDD_HHMMSS.jpg, events.csv, ground_truth.json, masks.npz,
scenario_config.json. Existing v1 code (generate.py, scenarios.py) is unchanged.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os

import numpy as np

from . import scenarios_v2 as sv2
from .bed import H, W, draw_caps, fbm, make_bed, mycelium_alpha, _dist
from .camera import ESP32_JPEG_QUALITY, encode_esp32
from .effects import apply_globals, event_radius, paint_event, setup_event
from .generate import GRID_COLS, GRID_ROWS, PRESENT_THRESHOLD, cell_fractions

SUB = 16
AREA_LEVELS_MM2 = (300, 600, 1200)
WHITE_TINT = np.array([0.86, 0.85, 0.80], np.float32)
_STAMP = "%Y%m%d_%H%M%S"
_EV_STAMP = "%Y-%m-%d %H:%M:%S"


def _v3_cap_hooks(cfg, state, rng):
    """v3 only, no-op (and no rng draw) unless a key is present: cap clusters with stipes, caps under an event, harvest."""
    cl = cfg.get("cap_clusters")
    if cl:
        lo, hi = cfg.get("cap_day_from", 0) * 24, cfg.get("cap_day_to", 1) * 24
        k = 0
        for (ccx, ccy) in cl["centres"]:
            for j in range(cl["per"]):
                c = state["caps"][k]
                k += 1
                ang = 2 * np.pi * j / cl["per"] + 0.4
                rr = 0.0 if j == 0 else 0.9 * c["rmax"] + 4
                c.update(cx=float(ccx + rr * np.cos(ang)), cy=float(ccy + rr * np.sin(ang)), stipe=True,
                         t0=int(rng.integers(lo, hi)))
    near = cfg.get("caps_near")
    if near:
        cx0, cy0 = near["centre"]
        for k in range(near["n"]):
            ang = 2 * np.pi * k / near["n"]
            rr = near["spread"] * (0.35 + 0.65 * k / near["n"])
            state["caps"][k].update(cx=float(cx0 + rr * np.cos(ang)), cy=float(cy0 + rr * np.sin(ang)))
    if cfg.get("harvest"):
        for c in state["caps"]:
            c["t1"] = int(cfg["harvest"]["frame"])


def build_state(cfg, seed, cam):
    """Bed, resolved events and per-sequence extras. Deterministic in (cfg, seed, cam)."""
    rng = np.random.default_rng([seed, 100 + sv2.CAMERAS[cam]])
    state = make_bed(rng, cfg)
    for c in state["caps"]:  # fruiting window: pins appear between cap_day_from and cap_day_to
        lo, hi = cfg.get("cap_day_from", 0) * 24, cfg.get("cap_day_to", 1) * 24
        if hi > lo:
            c["t0"] = int(rng.integers(lo, hi))
    _v3_cap_hooks(cfg, state, rng)
    ev0 = cfg["events"][0] if cfg["events"] else None
    pin = cfg.get("pin_patch")
    if pin is not None:  # mycelium patch forced under the event (green on white / cobweb)
        p = state["patches"][0]
        p.update(cx=float(pin["cx"]), cy=float(pin["cy"]), r0=float(pin["r0"]), growth=float(pin["growth"]),
                 dist=_dist(pin["cx"], pin["cy"]))
    elif ev0 is not None:  # peat scenarios: keep every patch away from the event
        cx, cy = ev0["centre"]
        for p in state["patches"]:
            if np.hypot(p["cx"] - cx, p["cy"] - cy) < sv2.PATCH_FREE_RADIUS:
                p["cx"], p["cy"] = float(rng.uniform(60, 160)), float(rng.uniform(300, 420))
                p["dist"] = _dist(p["cx"], p["cy"])
    fog_map = fbm(rng, octaves=3, base=2)
    white_field = fbm(rng, octaves=4, base=5)
    events = [setup_event(rng, ev, state) for ev in cfg["events"]]
    n = cfg["n_frames"]
    d = cfg["disturbances"]
    # slow white-balance wander (AR(1) in log gain per channel) and short exposure steps (AE)
    wb = np.zeros((n, 3), np.float32)
    x = np.zeros(3)
    s_innov = d["wb_sigma"] * np.sqrt(1 - d["wb_rho"] ** 2)
    for t in range(n):
        x = d["wb_rho"] * x + rng.normal(0, s_innov, 3)
        wb[t] = np.exp(x)
    ae = np.ones(n, np.float32)
    for s in d["ae_steps"]:
        ae[s["frame"]:s["frame"] + s["dur"]] *= 1 + s["gain"]
    return state, events, {"fog_map": fog_map, "white_field": white_field, "wb": wb, "ae": ae}


def _whitening(t, cfg, field):
    mx = cfg.get("whitening_max", 0.0)
    if mx <= 0:
        return None
    p = np.clip((t - cfg["whitening_start"]) / cfg["whitening_len"], 0, 1)
    p = p * p * (3 - 2 * p)
    return (mx * p * np.clip((field - 0.40) / 0.25, 0, 1))[..., None].astype(np.float32)


def render_v2(cfg, seed, cam):
    """Yield (frame_rgb_uint8, truth_mask_bool)."""
    state, events, ex = build_state(cfg, seed, cam)
    cfg["events"] = [e for e, _ in events]
    ci = sv2.CAMERAS[cam]
    for t in range(cfg["n_frames"]):
        img = state["base"].copy()
        m = mycelium_alpha(state, t)[..., None]
        img = img * (1 - m) + WHITE_TINT * m
        wa = _whitening(t, cfg, ex["white_field"])
        if wa is not None:
            img = img * (1 - wa) + WHITE_TINT * wa
        draw_caps(img, state, t)
        truth = np.zeros((H, W), bool)
        for ev, rt in events:
            alpha = paint_event(img, ev, rt, t)
            if alpha is not None:
                truth |= alpha > 0.5
        img = img * (ex["wb"][t] * ex["ae"][t])
        frng = np.random.default_rng([seed, 1000 + t, ci])
        overlay = None
        if cfg.get("card"):  # v2b: reference card, lit and exposed like the bed
            from .card import make_overlay
            overlay = make_overlay(cfg["card"], cam, t, ex["wb"][t] * ex["ae"][t])
        img = apply_globals(img, t, cfg, ex["fog_map"], frng, overlay)
        yield (img * 255 + 0.5).astype(np.uint8), truth


def subcell_coverage(truth):
    return truth.reshape(H // SUB, SUB, W // SUB, SUB).mean(axis=(1, 3)).astype(np.float16)


def _first_at(area, level):
    idx = np.nonzero(area >= level)[0]
    return int(idx[0]) if idx.size else None


def generate_v2(scenario, out_dir, cam="CAM1", seed=0, n_frames=None, qs=ESP32_JPEG_QUALITY, qtables=None,
                subsampling=None, cfg=None):
    """cfg: a prepared config (v2b scenarios); default is the v2 scenario of that name, unchanged."""
    if cfg is None:
        cfg = sv2.get(scenario, cam)
    if n_frames:
        cfg["n_frames"] = int(n_frames)
        cfg["disturbances"] = sv2.disturbance_schedule(cam, cfg["n_frames"])
        cfg["watering"], cfg["fog"] = cfg["disturbances"]["watering"], cfg["disturbances"]["fog"]
    cfg["seed"] = seed
    os.makedirs(out_dir, exist_ok=True)
    t0 = dt.datetime.strptime(sv2.START_TIMESTAMP, _EV_STAMP)
    stamps = [t0 + dt.timedelta(hours=sv2.CADENCE_H * i) for i in range(cfg["n_frames"])]
    kw = {} if subsampling is None else {"subsampling": subsampling}
    frames, covs, cell_mm2, areas = [], [], [], []
    for t, (rgb, truth) in enumerate(render_v2(cfg, seed, cam)):
        fname = f"{cam}_{stamps[t].strftime(_STAMP)}.jpg"
        with open(os.path.join(out_dir, fname), "wb") as fh:
            fh.write(encode_esp32(rgb, qs=qs, qtables=qtables, **kw))
        frac = cell_fractions(truth)
        covs.append(subcell_coverage(truth))
        cell_mm2.append((frac * (80 * 80) * sv2.MM2_PER_PX).astype(np.float32))
        areas.append(float(truth.sum()) * sv2.MM2_PER_PX)
        frames.append({"frame": t, "file": fname, "timestamp": stamps[t].isoformat(), "any_mold": bool((frac >= PRESENT_THRESHOLD).any()),
                       "total_area_fraction": round(float(truth.mean()), 6), "area_mm2": round(areas[-1], 2),
                       "mold_present": (frac >= PRESENT_THRESHOLD).tolist(), "area_fraction": np.round(frac, 5).tolist()})
    areas = np.array(areas)
    events_gt = []
    for ev in cfg["events"]:
        e = {k: ev[k] for k in ("type", "start", "centre", "growth_rate", "r0", "max_radius")}
        e["radius_per_frame"] = [event_radius(ev, t) for t in range(cfg["n_frames"])]
        e.update(substrate=cfg["substrate"], speed_mm_day=cfg["speed_mm_day"], position=cfg["position"],
                 centre_mm=[round(ev["centre"][0] * sv2.MM_PER_PX, 2), round(ev["centre"][1] * sv2.MM_PER_PX, 2)],
                 area_mm2_per_frame=[round(a, 2) for a in areas],
                 onset_frame={str(a): _first_at(areas, a) for a in AREA_LEVELS_MM2})
        events_gt.append(e)
    gt = {"version": 2, "scenario": scenario, "camera": cam, "seed": seed, "no_mold": not events_gt,
          "image_size": {"width": W, "height": H}, "mm_per_px": sv2.MM_PER_PX, "mm2_per_px": sv2.MM2_PER_PX,
          "cadence_h": sv2.CADENCE_H, "start_timestamp": sv2.START_TIMESTAMP,
          "jpeg": {"esp32_qs": qs, "custom_qtables": qtables is not None},
          "grid": {"cols": GRID_COLS, "rows": GRID_ROWS, "cell_px": [W // GRID_COLS, H // GRID_ROWS],
                   "present_threshold": PRESENT_THRESHOLD, "subcell_px": SUB},
          "n_frames": cfg["n_frames"], "events": events_gt, "frames": frames,
          "disturbances": cfg["disturbances"]}
    with open(os.path.join(out_dir, "ground_truth.json"), "w") as f:
        json.dump(gt, f, indent=1)
    with open(os.path.join(out_dir, "scenario_config.json"), "w") as f:
        json.dump(cfg, f, indent=1, default=float)
    np.savez_compressed(os.path.join(out_dir, "masks.npz"), subcell_coverage=np.stack(covs),
                        cell_area_mm2=np.stack(cell_mm2), area_mm2=areas.astype(np.float32))
    with open(os.path.join(out_dir, "events.csv"), "w") as f:  # operator log: real events only, never mold truth
        f.write("timestamp,camera,event,note\n")
        f.write(f"{stamps[0].strftime(_EV_STAMP)},ALL,start,synthetic run\n")
        for e in cfg.get("log_events", []):  # v2b: casing / pinning rows (frame index -> stamp)
            f.write(f"{stamps[e['frame']].strftime(_EV_STAMP)},ALL,{e['event']},{e['note']}\n")
        for w in cfg["disturbances"]["watering"]:
            f.write(f"{stamps[w['frame']].strftime(_EV_STAMP)},ALL,watering,synthetic watering\n")
    return gt


def _job(args):
    scenario, root, cam, seed, nf = args
    generate_v2(scenario, os.path.join(root, cam, scenario), cam, seed, nf)
    return f"{cam}/{scenario}"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m synth.generate_v2")
    ap.add_argument("--scenario", required=True, help="name, 'all', 'mold', or 'list'")
    ap.add_argument("--out")
    ap.add_argument("--cam", default="CAM1")
    ap.add_argument("--cams", help="comma list, with --scenario all/mold (default CAM1,CAM2)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--frames", type=int, help="override frame count (debug)")
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args(argv)
    if a.scenario == "list":
        print("\n".join(sv2.names()))
        return
    if not a.out:
        ap.error("--out is required")
    if a.scenario in ("all", "mold"):
        ns = sv2.names() if a.scenario == "all" else [n for n in sv2.names() if n != "nomold_17d"]
        cams = (a.cams or "CAM1,CAM2").split(",")
        jobs = [(n, a.out, c, a.seed, a.frames) for c in cams for n in ns]
    else:
        generate_v2(a.scenario, a.out, a.cam, a.seed, a.frames)
        print(f"{a.cam}/{a.scenario} -> {a.out}")
        return
    if a.jobs > 1:
        from multiprocessing import Pool
        with Pool(a.jobs) as p:
            for r in p.imap_unordered(_job, jobs):
                print(r, flush=True)
    else:
        for j in jobs:
            print(_job(j), flush=True)


if __name__ == "__main__":
    main()
