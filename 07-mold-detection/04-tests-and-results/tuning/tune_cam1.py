"""CAM1-only tuning driver. Changes ONLY the five [TUNED] keys on top of configs/v2.yaml; never reads CAM2.
usage: python tune_cam1.py LABEL s_min f_G k_w A_min g_on [--only substr]
Writes config + runs under $TUNE_DIR/LABEL and prints a one-line result and per-group table."""
import sys, json, pathlib, os, subprocess, concurrent.futures as cf
import yaml
CODE = pathlib.Path("/home/marven/Documents/Final-FYP/07-mold-detection/03-code")
sys.path.insert(0, str(CODE))
import evaluate2 as E
DATA = CODE.parent / "04-tests-and-results/synthetic-v2-data/CAM1"
TUNE = pathlib.Path(os.environ.get("TUNE_DIR", "/tmp/claude-1000/s/339009969825/scratchpad/tune"))

def make_cfg(label, s_min, f_G, k_w, A_min, g_on):
    d = yaml.safe_load((CODE / "configs/v2.yaml").read_text())
    d.setdefault("green", {}).update(s_min=s_min, f_G=f_G)
    d.setdefault("white", {}).update(k_w=k_w, g_on=g_on)
    d.setdefault("region", {}).update(A_min=A_min)
    out = TUNE / label; out.mkdir(parents=True, exist_ok=True)
    p = out / "cfg.yaml"; p.write_text(yaml.safe_dump(d, sort_keys=False)); return p

def one(args):
    cfg, name, rdir = args
    E.run_engine("molddet2", str(cfg), str(DATA / name), str(rdir))
    gt = json.loads((DATA / name / "ground_truth.json").read_text())
    return name, E.score_sequence(gt, E.load_frame_log(str(rdir), "CAM1"), 600)

def main():
    label = sys.argv[1]; vals = [float(x) for x in sys.argv[2:7]]
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    cfg = make_cfg(label, *vals)
    names = [n for n in E._scenarios_in(DATA, None) if not only or any(o in n for o in only.split(','))]
    jobs = [(cfg, n, TUNE / label / "runs" / n) for n in names]
    with cf.ThreadPoolExecutor(14) as ex:
        res = dict(ex.map(one, jobs))
    fa_nomold = sum(r["false_alarm_episodes"] for n, r in res.items() if n.startswith("nomold"))
    fa_pre = sum(r["false_alarm_episodes"] for n, r in res.items() if not n.startswith("nomold"))
    evs = [e for n, r in res.items() if not n.startswith("nomold") for e in r["events"]]
    det = {}
    for e in evs:
        k = f"{e['substrate']}"; det.setdefault(k, [0, 0]); det[k][1] += 1; det[k][0] += e["detected"]
    sp = {}
    for e in evs:
        k = f"{e['speed_mm_day']}"; sp.setdefault(k, [0, 0]); sp[k][1] += 1; sp[k][0] += e["detected"]
    tot = sum(e["detected"] for e in evs)
    print(f"RESULT {label} s_min={vals[0]} f_G={vals[1]} k_w={vals[2]} A_min={vals[3]} g_on={vals[4]} | "
          f"nomold FA={fa_nomold} (weeks={[round(r['camera_weeks'],2) for n,r in res.items() if n.startswith('nomold')]}) "
          f"premold FA={fa_pre} | detected {tot}/{len(evs)} | substrate {det} | speed {sp}")
    json.dump({"vals": vals, "fa_nomold": fa_nomold, "fa_pre": fa_pre, "det": tot, "n": len(evs), "substrate": det, "speed": sp,
               "nomold_eps": [e for n, r in res.items() if n.startswith("nomold") for e in []]},
              open(TUNE / label / "summary.json", "w"))
main()
