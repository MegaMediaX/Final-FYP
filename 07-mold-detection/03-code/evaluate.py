"""Evaluate molddet on the synthetic scenarios and write synthetic-evaluation.md.

    python evaluate.py [--config CFG] [--analysis FILE.md] [--images]

Ground truth and generator are read only. Per-scenario pipeline outputs go to
04-tests-and-results/synthetic-run/<scenario>/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

import numpy as np

from molddet.config import DEFAULTS, load_config
from molddet.metrics import (confusion, delay_hours, event_delays, false_alarm_transitions, onset_frames,
                             percentile, prf)
from molddet.pipeline import run_pipeline

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE.parent / "04-tests-and-results"
NO_MOLD = ("clean_baseline", "lighting_drift_only", "fog_only", "watering_only", "mushroom_growth_only")
MOLD = ("green_slow", "green_fast", "cobweb", "mixed")
TRUTH_AREA = 0.10      # design 5.1: truly positive if >= 10 % of the cell is mold


def _event_present(ev: dict, shape: tuple[int, int, int], cell_px: int, present: np.ndarray) -> np.ndarray:
    """(T, R, C) cells touched by one event: box-circle overlap with the event radius, and mold present."""
    t, nr, nc = shape
    out = np.zeros(shape, bool)
    cx, cy = ev["centre"]
    for f, rad in enumerate(ev["radius_per_frame"][:t]):
        if rad is None:
            continue
        for r in range(nr):
            for c in range(nc):
                x0, y0 = c * cell_px, r * cell_px
                dx = max(x0 - cx, 0, cx - (x0 + cell_px))
                dy = max(y0 - cy, 0, cy - (y0 + cell_px))
                out[f, r, c] = dx * dx + dy * dy <= rad * rad
    return out & present


def evaluate_scenario(cfg, name: str, scen_dir: pathlib.Path, out_dir: pathlib.Path, images: bool) -> dict:
    gt = json.loads((scen_dir / "ground_truth.json").read_text())
    run = run_pipeline(cfg, scen_dir, out_dir, write_images=images)
    results = run.results["CAM1"]
    assert [r.file for r in results] == [f["file"] for f in gt["frames"]], "frame order mismatch"
    area = np.array([f["area_fraction"] for f in gt["frames"]], float)
    present = np.array([f["mold_present"] for f in gt["frames"]], bool)
    truth = area >= TRUTH_AREA
    pred = np.stack([r.flagged for r in results])
    pred_g = np.stack([r.flag_green for r in results])
    pred_w = np.stack([r.flag_white for r in results])
    ok = np.array([r.status == "OK" for r in results])
    times_h = np.array([(r.timestamp - results[0].timestamp).total_seconds() / 3600 for r in results])
    grace = max(cfg["white.n_on"], cfg["green.n_on"])
    strict, graced = confusion(pred, truth, ok, 0), confusion(pred, truth, ok, grace)
    never = ~present.any(axis=0)
    onset = onset_frames(truth)
    delays = delay_hours(pred, onset, times_h)
    cell_px = gt["grid"]["cell_px"][0]
    ev_rows = []
    for ev in gt["events"]:
        ep = _event_present(ev, truth.shape, cell_px, present)
        d = event_delays(pred, ep, ev["start"], times_h)
        ev_rows.append({"type": ev["type"], "start": ev["start"], "growth_px_per_frame": ev["growth_rate"],
                        "delay_h": d})
    statuses: dict[str, int] = {}
    for r in results:
        statuses[r.status] = statuses.get(r.status, 0) + 1
    ok_hours = float(ok.sum())
    far = false_alarm_transitions(pred, never, ok)
    p_g, r_g, f_g = prf(graced["tp"], graced["fp"], graced["fn"])
    first_hit = next((i for i in range(len(results)) if pred[i].any()), None)
    return {
        "scenario": name, "frames": len(results), "statuses": statuses, "truth_cell_frames": int((truth & ok[:, None, None]).sum()),
        "flagged_cell_frames": int(pred.sum()), "flagged_cells_distinct": int(pred.any(axis=0).sum()),
        "strict": strict, "graced": graced, "prf": [p_g, r_g, f_g], "prf_strict": list(prf(**strict)),
        "delay_median_h": percentile(delays, 50), "delay_p90_h": percentile(delays, 90),
        "cells_positive": int((onset >= 0).sum()), "cells_missed": int(sum(d is None for d in delays)),
        "events": ev_rows, "false_alarm_transitions": far,
        "false_alarms_per_week": far / (ok_hours / 168.0) if ok_hours else 0.0,
        "flagged_on_clean_cells": int((pred & never[None]).sum()),
        "green_flag_cell_frames": int(pred_g.sum()), "white_flag_cell_frames": int(pred_w.sum()),
        "first_flag_frame": first_hit, "alarm_final": results[-1].system_status,
    }


def _fmt(v, nd=2):
    return "n/a" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def config_diff(cfg_path: str | None) -> list[str]:
    cfg = load_config(cfg_path)
    return [f"{s}.{k}: {DEFAULTS[s][k]!r} -> {cfg.data[s][k]!r}" for s in DEFAULTS for k in DEFAULTS[s]
            if cfg.data[s][k] != DEFAULTS[s][k]]


def _compact(rows: list[dict]) -> list[str]:
    by = {r["scenario"]: r for r in rows}
    out = ["| scenario | flagged cell-frames (no-mold must be 0) | precision | recall | event delays h |", "|---|---|---|---|---|"]
    for n in NO_MOLD:
        out.append(f"| {n} | {by[n]['flagged_cell_frames']} | n/a | n/a | n/a |")
    for n in MOLD:
        r = by[n]
        out.append(f"| {n} | {r['flagged_cell_frames']} | {_fmt(r['prf'][0])} | {_fmt(r['prf'][1])} | "
                   + ", ".join(_fmt(e['delay_h'], 0) for e in r['events']) + " |")
    return out


def render(rows: list[dict], cfg_path: str | None, analysis: str, default_rows: list[dict] | None = None) -> str:
    by = {r["scenario"]: r for r in rows}
    out = ["# Synthetic evaluation of molddet", "",
           f"Generated by `03-code/evaluate.py` on {dt.date.today()}. Ground truth and generator untouched. "
           f"Config: `{cfg_path or 'design defaults'}`.", ""]
    diff = config_diff(cfg_path)
    out += ["## Config changes versus design.md defaults", ""]
    out += [f"- `{d}`" for d in diff] if diff else ["- none (design defaults)"]
    out += ["", "## Zero-flag check (no-mold scenarios)", "",
            "| scenario | flagged cell-frames | distinct cells flagged | false-alarm transitions | final system status | result |",
            "|---|---|---|---|---|---|"]
    for n in NO_MOLD:
        r = by[n]
        out.append(f"| {n} | {r['flagged_cell_frames']} | {r['flagged_cells_distinct']} | {r['false_alarm_transitions']} "
                   f"| {r['alarm_final']} | {'PASS' if r['flagged_cell_frames'] == 0 else 'FAIL'} |")
    out += ["", "## Mold scenarios", "",
            f"Truth: cell has >= {TRUTH_AREA:.0%} mold area. Precision/recall over (cell, OK-frame) pairs; a positive "
            f"cell is not counted as a miss for the first n_on frames after onset (grace). Strict = no grace.", "",
            "| scenario | TP | FP | FN | precision | recall | F1 | strict P / R | delay median h | delay p90 h | cells missed | false-alarm trans. | flagged on mold-free cells |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in MOLD:
        r = by[n]
        g = r["graced"]
        sp, sr, _ = r["prf_strict"]
        out.append(f"| {n} | {g['tp']} | {g['fp']} | {g['fn']} | {_fmt(r['prf'][0])} | {_fmt(r['prf'][1])} | {_fmt(r['prf'][2])} "
                   f"| {_fmt(sp)} / {_fmt(sr)} | {_fmt(r['delay_median_h'], 1)} | {_fmt(r['delay_p90_h'], 1)} "
                   f"| {r['cells_missed']}/{r['cells_positive']} | {r['false_alarm_transitions']} | {r['flagged_on_clean_cells']} |")
    tp = sum(by[n]["graced"]["tp"] for n in MOLD)
    fp = sum(by[n]["graced"]["fp"] for n in MOLD)
    fn = sum(by[n]["graced"]["fn"] for n in MOLD)
    p, rc, f = prf(tp, fp, fn)
    delays = [d for n in MOLD for d in [by[n]["delay_median_h"]] if d is not None]
    out += ["", f"Pooled over the four mold scenarios: TP {tp}, FP {fp}, FN {fn}; precision {_fmt(p)}, recall {_fmt(rc)}, F1 {_fmt(f)}.",
            "Design targets (synthetic): precision >= 0.9, recall >= 0.9, median delay <= 12 h, p90 <= 24 h.", "",
            "## Event-level detection", "", "| scenario | event | start frame | growth px/frame | hours from start to first flag in a touched cell |",
            "|---|---|---|---|---|"]
    for n in MOLD:
        for e in by[n]["events"]:
            out.append(f"| {n} | {e['type']} | {e['start']} | {e['growth_px_per_frame']} | {_fmt(e['delay_h'], 1)} |")
    out += ["", "## Frame statuses per scenario", "", "| scenario | " + " | ".join(
        sorted({k for r in rows for k in r['statuses']})) + " |", "|---|" + "---|" * len({k for r in rows for k in r['statuses']})]
    keys = sorted({k for r in rows for k in r["statuses"]})
    for r in rows:
        out.append(f"| {r['scenario']} | " + " | ".join(str(r["statuses"].get(k, 0)) for k in keys) + " |")
    if default_rows:
        out += ["", "## Same run with the unmodified design defaults (before tuning)", ""] + _compact(default_rows)
    out += ["", "## Analysis", "", analysis or "(no analysis file supplied)", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--synthetic", default=str(RESULTS / "synthetic"))
    ap.add_argument("--runs", default=str(RESULTS / "synthetic-run"))
    ap.add_argument("--report", default=str(RESULTS / "synthetic-evaluation.md"))
    ap.add_argument("--analysis", help="markdown file spliced into the report")
    ap.add_argument("--images", action="store_true", help="also write annotated JPEGs")
    ap.add_argument("--json", help="also dump raw metrics here")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    rows = [evaluate_scenario(cfg, n, pathlib.Path(args.synthetic) / n, pathlib.Path(args.runs) / n, args.images)
            for n in NO_MOLD + MOLD]
    default_rows = None
    if args.config:
        dcfg = load_config(None)
        default_rows = [evaluate_scenario(dcfg, n, pathlib.Path(args.synthetic) / n,
                                          pathlib.Path(args.runs + "-defaults") / n, False) for n in NO_MOLD + MOLD]
    analysis = pathlib.Path(args.analysis).read_text() if args.analysis else ""
    pathlib.Path(args.report).write_text(render(rows, args.config, analysis, default_rows))
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(rows, indent=1, default=float))
    bad = [r["scenario"] for r in rows if r["scenario"] in NO_MOLD and r["flagged_cell_frames"]]
    print(f"report: {args.report}; no-mold scenarios with flags: {bad or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
