"""v2b generator: v2 frames plus reference card, casing/pinning events and mushroom truth.

    python -m synth.generate_v2b --scenario list
    python -m synth.generate_v2b --scenario all --cams CAM1,CAM2 --out ROOT [--jobs 4]

Per scenario folder (extra to generate_v2's files): card_rects.yaml, card_truth.json, mushroom_truth.json,
events.csv (start, casing, [pinning], watering), events_no_casing.csv (start and watering only: the casing-missing path).
Seeds default to scenarios_v2b.SEEDS per camera. generate_v2.py renders the frames; its mold ground truth is unchanged.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os

from . import card as sc, scenarios_v2 as sv2, scenarios_v2b as sb
from .bed import H, W
from .generate_v2 import _EV_STAMP, build_state, generate_v2

import numpy as np  # noqa: E402


def _cap_truth(cfg, seed, cam, n):
    state, _, _ = build_state(copy.deepcopy(cfg), seed, cam)
    caps = [{"cx": round(c["cx"], 1), "cy": round(c["cy"], 1), "rmax_px": round(c["rmax"], 2), "t0": int(c["t0"]),
             "grow_px_per_frame": round(c["grow"], 4)} for c in state["caps"]]
    from .bed import cap_radius
    area = [round(float(sum(np.pi * cap_radius(c, t) ** 2 for c in state["caps"])) * sv2.MM2_PER_PX, 1) for t in range(n)]
    return caps, area  # overlap between caps ignored


def generate_v2b(scenario, out_dir, cam="CAM1", seed=None, n_frames=None):
    seed = sb.SEEDS[cam] if seed is None else seed
    cfg = sb.get(scenario, cam)
    if n_frames:
        cfg["n_frames"] = int(n_frames)
        cfg["disturbances"] = sv2.disturbance_schedule(cam, cfg["n_frames"])
        cfg["watering"], cfg["fog"] = cfg["disturbances"]["watering"], cfg["disturbances"]["fog"]
    n = cfg["n_frames"]
    caps, cap_area = _cap_truth(cfg, seed, cam, n)
    log = [{"frame": 0, "event": "casing", "note": "synthetic casing at run start"}]
    pins = [c["t0"] for c in caps if c["t0"] < n]
    if cfg.get("pinning_from_caps") and pins:
        log.append({"frame": min(pins), "event": "pinning", "note": "first pins seen (synthetic)"})
    cfg["log_events"] = log
    gt = generate_v2(scenario, out_dir, cam, seed, None, cfg=cfg)
    t0 = dt.datetime.strptime(sv2.START_TIMESTAMP, _EV_STAMP)
    stamp = lambda i: (t0 + dt.timedelta(hours=sv2.CADENCE_H * i)).strftime(_EV_STAMP)  # noqa: E731
    with open(os.path.join(out_dir, "events_no_casing.csv"), "w") as f:  # the casing-missing path (stage unknown)
        f.write("timestamp,camera,event,note\n")
        f.write(f"{stamp(0)},ALL,start,synthetic run\n")
        for w in cfg["disturbances"]["watering"]:
            f.write(f"{stamp(w['frame'])},ALL,watering,synthetic watering\n")
    sc.write_fragment(os.path.join(out_dir, "card_rects.yaml"), cam)
    with open(os.path.join(out_dir, "card_truth.json"), "w") as f:
        json.dump({"camera": cam, "seed": seed, "rects": sc.card_rects(cam), "board": list(sc.BOARDS[cam]["board"]),
                   "faults": cfg["card"]["faults"], "frames": sc.card_truth(cfg["card"], n)}, f, indent=1)
    with open(os.path.join(out_dir, "mushroom_truth.json"), "w") as f:
        json.dump({"camera": cam, "seed": seed, "caps": caps, "cap_area_mm2_per_frame": cap_area,
                   "note": "sum of pi r^2, overlap ignored; not part of the mold truth"}, f, indent=1)
    return gt


def _job(a):
    scenario, root, cam, seed, nf = a
    generate_v2b(scenario, os.path.join(root, cam, scenario), cam, seed, nf)
    return f"{cam}/{scenario}"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m synth.generate_v2b")
    ap.add_argument("--scenario", required=True, help="name, 'all' or 'list'")
    ap.add_argument("--out")
    ap.add_argument("--cam", default="CAM1")
    ap.add_argument("--cams", help="comma list for --scenario all (default CAM1,CAM2)")
    ap.add_argument("--seed", type=int, help="override the per-camera default seed")
    ap.add_argument("--frames", type=int, help="override frame count (debug)")
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args(argv)
    if a.scenario == "list":
        print("\n".join(sb.names()))
        return
    if not a.out:
        ap.error("--out is required")
    if a.scenario != "all":
        generate_v2b(a.scenario, a.out, a.cam, a.seed, a.frames)
        print(f"{a.cam}/{a.scenario} -> {a.out}")
        return
    cams = (a.cams or "CAM1,CAM2").split(",")
    for c in cams:
        os.makedirs(os.path.join(a.out, c), exist_ok=True)
        sc.write_fragment(os.path.join(a.out, c, "card_rects.yaml"), c)
    jobs = [(n, a.out, c, a.seed, a.frames) for c in cams for n in sb.names()]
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
