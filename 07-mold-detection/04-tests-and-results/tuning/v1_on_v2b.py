"""v1 (molddet) on the v2b data, both cameras, with v1 default config and with its synthetic-tuned config (configs/synthetic.yaml).
v1 has no card handling: the card is just part of the picture. Not frozen/tuned for v2b; reported for comparison only."""
import sys, json, pathlib
CODE = pathlib.Path("/home/marven/Documents/Final-FYP/07-mold-detection/03-code"); sys.path.insert(0, str(CODE))
import evaluate2 as E
R = CODE.parent / "04-tests-and-results"; DATA = R / "synthetic-v2b-data"
out = {}
for tag, cfg in (("v1-defaults", None), ("v1-synthetic-cfg", str(CODE / "configs/synthetic.yaml"))):
    for cam in ("CAM1", "CAM2"):
        runs = R / "synthetic-v2b-run-v1" / tag
        r = E.evaluate_camera(DATA, runs, cam, "molddet", cfg, False, 600, None, [], None, None, 8)
        S = E.summarise_events(r["events"])
        fa = {s["scenario"]: s["alarm_episodes"] for s in r["nomold"]}
        pre = {n: v["false_alarm_episodes"] for n, v in r["scenarios"].items() if not n.startswith("nomold")}
        out[f"{tag}|{cam}"] = {"nomold_alarm_episodes": fa, "premold_fa": pre, "overall": [S["overall"]["k"], S["overall"]["n"]],
            "by_substrate": {k: [g["k"], g["n"]] for k, g in S["by_substrate"].items()}}
        print(tag, cam, out[f"{tag}|{cam}"], flush=True)
json.dump(out, open(R / "synthetic-v2b-results-v1.json", "w"), indent=1)
