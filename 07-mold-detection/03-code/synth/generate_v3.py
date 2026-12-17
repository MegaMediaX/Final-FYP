"""v3 generator: the fresh CAM3 evaluation stream (CAM3 full matrix, CAM4/CAM5 no-mold beds).

    python -m synth.generate_v3 --scenario list [--cam CAM3]
    python -m synth.generate_v3 --scenario all --cams CAM3,CAM4,CAM5 --out ROOT [--jobs 8]

Same per-scenario files as generate_v2b (frames, ground_truth.json in mm2, masks.npz, events.csv with start/casing/
[pinning]/watering rows, events_no_casing.csv, card_rects.yaml, card_truth.json, mushroom_truth.json) plus
scenario_config.json carrying the "v3" labels (edge, ground, watering model, light variant, set). ROOT/<CAM>/card_rects.yaml
and ROOT/manifest.csv are written for 'all'. Existing generate_v2/v2b are unchanged.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os

from . import card as sc, scenarios_v2 as sv2, scenarios_v3 as s3
from .generate_v2 import _EV_STAMP, generate_v2
from .generate_v2b import _cap_truth


def generate_v3(scenario, out_dir, cam="CAM3", seed=None, n_frames=None):
    seed = s3.SEEDS[cam] if seed is None else seed
    cfg = s3.get(scenario, cam)
    if n_frames:   # debug: truncate; disturbances are clipped, not redrawn (timeline stays identical)
        cfg["n_frames"] = int(n_frames)
        for k in ("watering", "fog", "ae_steps"):
            key = "frame" if k != "fog" else "start"
            cfg["disturbances"][k] = [d for d in cfg["disturbances"][k] if d[key] < n_frames]
        cfg["watering"], cfg["fog"] = cfg["disturbances"]["watering"], cfg["disturbances"]["fog"]
    n = cfg["n_frames"]
    caps, cap_area = _cap_truth(cfg, seed, cam, n)
    log = [{"frame": 0, "event": "casing", "note": "synthetic casing at run start"}]
    pins = [c["t0"] for c in caps if c["t0"] < n]
    if cfg.get("pinning_from_caps") and pins:
        log.append({"frame": min(pins), "event": "pinning", "note": "first pins seen (synthetic)"})
    if cfg.get("harvest") and cfg["harvest"]["frame"] < n:
        log.append({"frame": cfg["harvest"]["frame"], "event": "harvest", "note": "caps picked (synthetic)"})
    cfg["log_events"] = log
    gt = generate_v2(scenario, out_dir, cam, seed, None, cfg=cfg)
    t0 = dt.datetime.strptime(sv2.START_TIMESTAMP, _EV_STAMP)
    stamp = lambda i: (t0 + dt.timedelta(hours=sv2.CADENCE_H * i)).strftime(_EV_STAMP)  # noqa: E731
    with open(os.path.join(out_dir, "events_no_casing.csv"), "w") as f:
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
    generate_v3(scenario, os.path.join(root, cam, scenario), cam, seed, nf)
    return f"{cam}/{scenario}"


def write_manifest(root, cams):
    rows = []
    for cam in cams:
        for n in s3.names(cam):
            v = s3.get(n, cam)
            ev = v["events"][0] if v["events"] else {}
            rows.append({"camera": cam, "scenario": n, "seed": s3.SEEDS[cam], "n_frames": v["n_frames"],
                         "set": v["v3"]["set"], "watering_model": v["v3"]["watering_model"],
                         "light_variant": v["v3"]["light_variant"], "light_swing_x": v["v3"]["light_swing_x"],
                         "edge": v["v3"]["edge"] or "", "ground": v["v3"]["ground"] or "",
                         "rim_mm": v["v3"].get("rim_mm") or "", "speed_mm_day": v.get("speed_mm_day") or "",
                         "position": v.get("position") or "", "event_type": ev.get("type", ""),
                         "event_start_frame": ev.get("start", ""), "card_faults": ";".join(f["kind"] for f in v["card"]["faults"])})
    with open(os.path.join(root, "manifest.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m synth.generate_v3")
    ap.add_argument("--scenario", required=True, help="name, 'all' or 'list'")
    ap.add_argument("--out")
    ap.add_argument("--cam", default="CAM3")
    ap.add_argument("--cams", help="comma list for --scenario all (default CAM3,CAM4,CAM5)")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--frames", type=int)
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args(argv)
    if a.scenario == "list":
        print("\n".join(s3.names(a.cam)))
        return
    if not a.out:
        ap.error("--out is required")
    if a.scenario != "all":
        generate_v3(a.scenario, a.out, a.cam, a.seed, a.frames)
        print(f"{a.cam}/{a.scenario} -> {a.out}")
        return
    cams = (a.cams or ",".join(s3.STREAMS)).split(",")
    for c in cams:
        os.makedirs(os.path.join(a.out, c), exist_ok=True)
        sc.write_fragment(os.path.join(a.out, c, "card_rects.yaml"), c)
    write_manifest(a.out, cams)
    jobs = [(n, a.out, c, a.seed, a.frames) for c in cams for n in s3.names(c)]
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
