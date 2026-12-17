"""Post-hoc analysis of a v2b run folder (RUNS/CAM/scenario/log/*): scored with evaluate2, plus mushroom attribution.
usage: python analyze_v2b.py RUNS CAM OUT.json
Attribution (per alarm episode, at its first frame): flagged cells = cells whose label is not CLEAR/MASKED/WATCH/PROBABLE_MUSHROOM
at that timestamp. 'mold' if any flagged cell (or 8-neighbour) has true mold area > 0 at that frame (masks.npz cell_area_mm2);
else 'mushroom' if a flagged cell holds a visible cap centre (mushroom_truth, t0 <= frame); else 'other'.
A cap is 'wrongly alarmed' if its cell carried a flagged label at any frame >= t0 while that cell had no true mold."""
import sys, json, csv, pathlib
import numpy as np
CODE = pathlib.Path("/home/marven/Documents/Final-FYP/07-mold-detection/03-code"); sys.path.insert(0, str(CODE))
import evaluate2 as E
DATA = CODE.parent / "04-tests-and-results/synthetic-v2b-data"
NOT_FLAG = {"CLEAR", "MASKED", "WATCH", "PROBABLE_MUSHROOM", "UNKNOWN", ""}

def cells_by_ts(path):
    d = {}
    for r in csv.DictReader(open(path)):
        if r["label"] not in NOT_FLAG:
            d.setdefault(r["timestamp"], set()).add((int(r["row"]), int(r["col"])))
    return d

def nb(rc):
    r, c = rc
    return {(r + a, c + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}

def analyse(runs, cam, only=None):
    out = {}
    for name in E._scenarios_in(DATA / cam, only):
        sdir, rdir = DATA / cam / name, pathlib.Path(runs) / cam / name
        gt = json.loads((sdir / "ground_truth.json").read_text())
        rows = E.load_frame_log(str(rdir), cam)
        sc = E.score_sequence(gt, rows, 600)
        flagged = cells_by_ts(rdir / "log" / f"{cam}_cells.csv")
        mush = json.loads((sdir / "mushroom_truth.json").read_text()) if (sdir / "mushroom_truth.json").is_file() else {"caps": []}
        caps = mush["caps"]
        mold = np.load(sdir / "masks.npz")["cell_area_mm2"]
        ts_of = {i: r["timestamp"].strftime("%Y-%m-%dT%H:%M:%SZ") for i, r in enumerate(rows)}
        eps = E.alarm_episodes(rows)
        cls = []
        for e in eps:
            i = e["index"]; fl = flagged.get(ts_of[i], set())
            has_mold = any(any(0 <= x[0] < 6 and 0 <= x[1] < 8 and mold[i, x[0], x[1]] > 0 for x in nb(c)) for c in fl)
            capcells = {(int(c["cy"] // 80), int(c["cx"] // 80)) for c in caps if c["t0"] <= i}
            k = "mold" if has_mold else ("mushroom" if fl & capcells else "other")
            cls.append({"frame": i, "status": e["status"], "class": k, "n_flagged_cells": len(fl)})
        wrong = 0
        for c in caps:
            cell = (int(c["cy"] // 80), int(c["cx"] // 80)); hit = False
            for i, ts in ts_of.items():
                if i >= c["t0"] and cell in flagged.get(ts, set()) and mold[i, cell[0], cell[1]] <= 0:
                    hit = True; break
            wrong += hit
        out[name] = {"score": sc, "episodes": cls, "caps": len(caps), "caps_wrongly_flagged": wrong,
                     "gt_start": [ev["start"] for ev in gt["events"]]}
    return out

if __name__ == "__main__":
    res = analyse(sys.argv[1], sys.argv[2])
    json.dump(res, open(sys.argv[3], "w"), indent=1, default=str)
    for n, r in res.items():
        print(n, "FA", r["score"]["false_alarm_episodes"], "eps", [(e["frame"], e["status"][6:], e["class"]) for e in r["episodes"]], "caps", r["caps"], "wrong", r["caps_wrongly_flagged"],
              "det", [e["detected"] for e in r["score"]["events"]])
