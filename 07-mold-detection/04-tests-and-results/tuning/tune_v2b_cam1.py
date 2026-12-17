"""CAM1-only tuning driver for v2b data. Changes ONLY the five [TUNED] keys on top of configs/v2.yaml (+ CAM1 card rects
merged by evaluate2). Never reads CAM2.
usage: python tune_v2b_cam1.py LABEL s_min f_G k_w A_min g_on [--only substr,substr]
Runs/configs go under $TUNE_DIR/LABEL (scratch), summary JSON is printed and saved there."""
import sys, json, pathlib, os
import yaml
CODE = pathlib.Path("/home/marven/Documents/Final-FYP/07-mold-detection/03-code")
sys.path.insert(0, str(CODE))
import evaluate2 as E
DATA = CODE.parent / "04-tests-and-results/synthetic-v2b-data"
TUNE = pathlib.Path(os.environ.get("TUNE_DIR", "/tmp/claude-1000/s/339009969825/scratchpad/tune"))

def make_cfg(label, s_min, f_G, k_w, A_min, g_on):
    d = yaml.safe_load((CODE / "configs/v2.yaml").read_text())
    d["green"] = {**d.get("green", {}), "s_min": s_min, "f_G": f_G}
    d["white"] = {**d.get("white", {}), "k_w": k_w, "g_on": g_on}
    d["region"] = {**d.get("region", {}), "A_min": A_min}
    out = TUNE / label; out.mkdir(parents=True, exist_ok=True)
    p = out / "cfg.yaml"; p.write_text(yaml.safe_dump(d, sort_keys=False)); return p

label = sys.argv[1]; vals = [float(x) for x in sys.argv[2:7]]
only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
cfg = make_cfg(label, *vals)
runs = TUNE / label / "runs"
import shutil; shutil.rmtree(runs, ignore_errors=True)
r = E.evaluate_camera(DATA, runs, "CAM1", "molddet2", str(cfg), False, 600, only, ["--fresh", "--no-images"],
                      "card_rects.yaml", None, 14)
nm = {s["scenario"]: s["false_alarm_episodes"] if s["alarm_episodes"] == s["false_alarm_episodes"] else s["alarm_episodes"] for s in r["nomold"]}
nm_alarm = {s["scenario"]: s["alarm_episodes"] for s in r["nomold"]}
mold_fa = {n: v["false_alarm_episodes"] for n, v in r["scenarios"].items() if not n.startswith("nomold")}
S = E.summarise_events(r["events"])
grp = {k: f"{g['k']}/{g['n']}" for k, g in S["by_group"].items()}
sub = {k: f"{g['k']}/{g['n']}" for k, g in S["by_substrate"].items()}
print(f"RESULT {label} s_min={vals[0]} f_G={vals[1]} k_w={vals[2]} A_min={vals[3]} g_on={vals[4]} | "
      f"nomold alarm episodes {nm_alarm} | premold FA in mold runs {sum(mold_fa.values())} {({k:v for k,v in mold_fa.items() if v})} | "
      f"detected {S['overall']['k']}/{S['overall']['n']} (not evaluable {S['not_evaluable']}) | substrate {sub} | groups {grp}")
json.dump({"vals": vals, "nomold_alarm_episodes": nm_alarm, "premold_fa": mold_fa, "overall": [S['overall']['k'], S['overall']['n']],
           "substrate": sub, "groups": grp,
           "per_event": [{k: e[k] for k in ("substrate","speed_mm_day","position","detected","delay_h","type_match")} for e in r["events"]]},
          open(TUNE / label / "summary.json", "w"), indent=1)
