"""Dev/held-out evaluation of the single-photo check (molddet2.photocheck).

Splits (fixed before any scoring):
  HF Trichoderma (mold photos, AI labels): by SCENE (dup_group of labels-clean.csv), dev when
      sha256("photocheck-v1|" + group)[0] is even, else held-out. Every non-excluded photo is used.
  M18K healthy Agaricus sample (assumed healthy, NOT checked photo by photo): files sorted by name, blocks of 15
      consecutive files alternate dev (even block) / held-out (odd block), so neighbouring shots of one bed stay together.
Commands:
  tune  : grid over a few thresholds on DEV only, pre-registered objective, writes the frozen config + sha256.
  score : verifies the sha256, scores the HELD-OUT photos ONCE (refuses a second run), also reports dev as a reference.
Run with the venv python from 03-code:  python -I photocheck_eval.py tune   (the -I is for safety: data is untrusted).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import pathlib
import sys
from typing import Mapping

import numpy as np
import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hf_check import clopper_pearson, fires, green_fraction_map  # noqa: E402
from molddet2 import photocheck as pc  # noqa: E402
from molddet2.config import load_config  # noqa: E402
from molddet2.geometry import build_geometry  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
LABELS = ROOT / "04-tests-and-results" / "hf-labels" / "labels-clean.csv"
HF_DIR = ROOT / "01-sample-data" / "downloads" / "hf-trichoderma"
M18K_DIR = ROOT / "01-sample-data" / "downloads" / "m18k-growth-sample"
RES = ROOT / "04-tests-and-results" / "photocheck"
FROZEN = pathlib.Path(__file__).resolve().parent / "configs" / "photocheck-v1.yaml"
BLOCK = 15
NORMAL_RATIO = 0.25          # normal_frac = suspect_frac * this (fixed, not tuned)
MAX_FALSE_M18K = 0.05        # tuning constraint: dev false-SUSPECT on healthy M18K
MAX_FALSE_HF = 0.15          # tuning constraint: dev false-SUSPECT on HF no_mold photos
GRID = {"evidence.s_min": (0.08, 0.10, 0.15), "decision.suspect_frac": (0.005, 0.010, 0.015, 0.030),
        "dark.policy": ("suspect", "watch"), "dark.min_area_frac": (0.04, 0.08)}


def hf_split(group: str) -> str:
    return "dev" if hashlib.sha256(f"photocheck-v1|{group}".encode()).digest()[0] % 2 == 0 else "held"


def m18k_split(files: list[str]) -> dict[str, str]:
    return {f: ("dev" if (i // BLOCK) % 2 == 0 else "held") for i, f in enumerate(sorted(files))}


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_items(labels: pathlib.Path = LABELS, hf_dir: pathlib.Path = HF_DIR, m18k_dir: pathlib.Path = M18K_DIR) -> list[dict]:
    items = []
    for r in csv.DictReader(open(labels)):
        if r["final_label"] == "excluded":
            continue
        cls = "hf_mold_" + ("green" if r["colour_class"] == "green" else "dark") if r["final_label"] == "mold" else "hf_no_mold"
        items.append({"path": hf_dir / r["file"], "set": cls, "scene": r["dup_group"], "split": hf_split(r["dup_group"])})
    if m18k_dir.is_dir():
        files = [p.name for p in m18k_dir.iterdir() if p.suffix.lower() == ".jpg"]
        for f, s in m18k_split(files).items():
            items.append({"path": m18k_dir / f, "set": "m18k_healthy", "scene": "M18K", "split": s})
    return items


def with_overrides(cfg: Mapping, values: Mapping[str, object]) -> dict:
    nested: dict = {}
    for dotted, v in values.items():
        a, b = dotted.split(".")
        nested.setdefault(a, {})[b] = v
    if "decision" in nested and "suspect_frac" in nested["decision"]:
        nested["decision"]["normal_frac"] = round(nested["decision"]["suspect_frac"] * NORMAL_RATIO, 6)
    return pc.load_photo_config(overrides=nested)


def rate(k: int, n: int) -> dict:
    lo, hi = clopper_pearson(k, n)
    return {"k": k, "n": n, "rate": (k / n if n else None), "ci": [round(lo, 3), round(hi, 3)]}


def summarise(rows: list[dict]) -> dict:
    """rows: dicts with set, scene, status. Rates per set and per-scene recall for mold sets."""
    out: dict = {}
    for s in sorted({r["set"] for r in rows}):
        sel = [r for r in rows if r["set"] == s]
        n = len(sel)
        e = {"n": n, **{st: rate(sum(r["status"] == st for r in sel), n) for st in pc.STATUSES}}
        if s.startswith("hf_mold"):
            scenes = {}
            for sc in sorted({r["scene"] for r in sel}):
                ss = [r for r in sel if r["scene"] == sc]
                scenes[sc] = {"n": len(ss), "suspect": sum(r["status"] == pc.SUSPECT for r in ss),
                              "cannot_judge": sum(r["status"] == pc.CANNOT_JUDGE for r in ss)}
                scenes[sc]["recall"] = scenes[sc]["suspect"] / len(ss)
            e["scenes"] = scenes
            e["mean_scene_recall"] = float(np.mean([v["recall"] for v in scenes.values()])) if scenes else None
            e["scenes_with_any_suspect"] = sum(v["suspect"] > 0 for v in scenes.values())
        out[s] = e
    return out


def pick_best(candidates: list[dict]) -> dict | None:
    """Pre-registered rule: feasible = dev false-SUSPECT constraints met; best = max mean scene recall (green mold
    scenes), then fewest CANNOT_JUDGE on healthy, then larger suspect_frac. None when nothing is feasible."""
    ok = [c for c in candidates if c["fs_m18k"] <= MAX_FALSE_M18K and c["fs_hf"] <= MAX_FALSE_HF]
    if not ok:
        return None
    return max(ok, key=lambda c: (c["recall"], -c["cj_healthy"], c["values"]["decision.suspect_frac"]))


class Runner:
    """Loads each photo once (resized), then checks it under any config."""

    def __init__(self, items: list[dict]):
        self.items = items
        self.frames: dict[pathlib.Path, np.ndarray | None] = {}

    def frame(self, path: pathlib.Path):
        if path not in self.frames:
            try:
                self.frames[path] = pc.load_photo(path)
            except (OSError, ValueError, SyntaxError):
                self.frames[path] = None
        return self.frames[path]

    def run(self, cfg: Mapping, split: str) -> list[dict]:
        out = []
        for it in self.items:
            if it["split"] != split:
                continue
            fr = self.frame(it["path"])
            res = pc.check_photo(fr, cfg) if fr is not None else pc._cannot(["unreadable"], {})
            out.append({**{k: it[k] for k in ("set", "scene", "split")}, "file": it["path"].name, "status": res.status,
                        "reasons": ";".join(res.reasons), "kinds": ";".join(r.kind for r in res.regions),
                        "flagged_frac": res.metrics.get("flagged_frac", ""), "watch": ";".join(res.watch)})
        return out


def tune(runner: Runner) -> tuple[dict, list[dict]]:
    base = pc.load_photo_config()
    cands = []
    keys = list(GRID)
    for combo in itertools.product(*GRID.values()):
        values = dict(zip(keys, combo))
        rows = runner.run(with_overrides(base, values), "dev")
        s = summarise(rows)
        sus = lambda name, st=pc.SUSPECT: s[name][st]["rate"] if name in s and s[name]["n"] else 0.0  # noqa: E731
        cands.append({"values": values, "fs_m18k": sus("m18k_healthy"), "fs_hf": sus("hf_no_mold"),
                      "recall": s["hf_mold_green"]["mean_scene_recall"] or 0.0,
                      "cj_healthy": sus("m18k_healthy", pc.CANNOT_JUDGE)})
    return pick_best(cands), cands


def old_rule(path: pathlib.Path, cfg, area) -> bool:
    fg, valid = green_fraction_map(pc.load_photo(path), cfg)
    return fires(fg, valid, cfg, area)[0]


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    if rows:
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("tune", "score"))
    args = ap.parse_args(argv)
    RES.mkdir(parents=True, exist_ok=True)
    runner = Runner(build_items())
    if args.cmd == "tune":
        best, cands = tune(runner)
        (RES / "tuning-dev.json").write_text(json.dumps(cands, indent=1))
        if best is None:
            print("no feasible dev configuration: nothing frozen", file=sys.stderr)
            return 1
        cfg = with_overrides(pc.load_photo_config(), best["values"])
        FROZEN.write_text("# FROZEN photo-check config v1 (tuned on the dev split only)\n" + yaml.safe_dump(cfg, sort_keys=False))
        (RES / "FROZEN.txt").write_text(f"{sha256_file(FROZEN)}  {FROZEN.name}\nchosen: {json.dumps(best)}\n")
        print("frozen", best)
        return 0
    frozen_line = (RES / "FROZEN.txt").read_text().split()[0]
    if sha256_file(FROZEN) != frozen_line:
        print("frozen config changed since tuning: refusing to score", file=sys.stderr)
        return 1
    if (RES / "held-out-summary.json").exists():
        print("held-out already scored once: refusing to score again", file=sys.stderr)
        return 1
    cfg = pc.load_photo_config(FROZEN)
    base, area = load_config(), build_geometry(load_config()).area
    summary = {"frozen_sha256": frozen_line}
    for split in ("held", "dev"):
        rows = runner.run(cfg, split)
        for r in rows:
            src = next(i["path"] for i in runner.items if i["path"].name == r["file"] and i["set"] == r["set"])
            r["old_green_rule"] = old_rule(src, base, area)
        write_csv(RES / f"per-photo-{split}.csv", rows)
        s = summarise(rows)
        s["old_green_rule_fired"] = {name: rate(sum(r["old_green_rule"] for r in rows if r["set"] == name),
                                                sum(r["set"] == name for r in rows)) for name in {r["set"] for r in rows}}
        summary[split] = s
    (RES / "held-out-summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary["held"].items() if k != "old_green_rule_fired"}, indent=1)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
