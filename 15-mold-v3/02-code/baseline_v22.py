#!/usr/bin/env python
"""Score the frozen v2.2 colour-rule photo check ONCE on locked TEST (D-ZEN, D-MEND). usage: baseline_v22.py OUTDIR
SUSPECT = positive. CANNOT_JUDGE counted separately. Runs with the 07 venv."""
import sys, csv, json, pathlib, collections
sys.path.insert(0, "/home/marven/Documents/Final-FYP/07-mold-detection/03-code")
from molddet2 import photocheck as pc
ROOT = pathlib.Path(__file__).resolve().parents[1]
out = pathlib.Path(sys.argv[1]);
if out.exists(): sys.exit("OUTDIR exists: second run is a protocol violation")
out.mkdir(parents=True)
rows = [r for r in csv.DictReader(open(ROOT / "01-data/manifests/split.csv")) if r["split"] == "TEST" and r["dataset"] in ("D-ZEN", "D-MEND")]
cnt = collections.defaultdict(collections.Counter); per = []
for r in rows:
    res = pc.check_file(ROOT / "01-data/raw" / r["path"]); v = str(res.status)
    v = v.upper(); pos = r["cls"] != "healthy"
    cnt[(r["dataset"], "mold/disease" if pos else "healthy")][v] += 1; per.append([r["dataset"], r["cluster_key"], r["path"], r["cls"], v])
summ = {f"{k[0]}|{k[1]}": dict(v) for k, v in cnt.items()}
json.dump(summ, open(out / "result.json", "w"), indent=1)
with open(out / "per-photo.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["dataset", "cluster", "path", "cls", "verdict"]); w.writerows(per)
print(json.dumps(summ, indent=1))
