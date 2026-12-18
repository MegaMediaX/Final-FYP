#!/usr/bin/env python
"""Score frozen v3 models ONCE on locked TEST (PASS-CRITERIA 5,6,10). usage: score_locked.py OUTDIR
Aborts if OUTDIR exists, or if any hash in 03-results/FROZEN.txt differs. Writes result.json, per-photo.csv, run.log."""
import sys, json, csv, hashlib, pathlib, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import v3lib as L, v3model

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def check_frozen():
    for line in open(L.RES / "FROZEN.txt"):
        if line.startswith("#") or not line.strip(): continue
        h, p = line.split(None, 1); p = p.strip()
        if sha(L.ROOT / p) != h: sys.exit(f"HASH MISMATCH {p}: protocol violation, abort")

def stats(rows, s, thr, flagged=None):
    cs = L.cluster_scores(rows, s)
    if flagged is not None: cs = [c for c in cs if c[0][1] not in flagged]
    pos = [c for c in cs if c[1] == 1]; neg = [c for c in cs if c[1] == 0]
    pt, lo, hi = L.boot_auc(cs)
    tp = sum(c[2] > thr for c in pos); fp = sum(c[2] > thr for c in neg)
    r = {"pos_clusters": len(pos), "neg_clusters": len(neg), "auc": pt, "auc_lo": lo, "auc_hi": hi,
         "recall": tp / len(pos) if pos else None, "recall_ci": L.clopper(tp, len(pos)) if pos else None,
         "false_alarm": fp / len(neg) if neg else None, "false_alarm_ci": L.clopper(fp, len(neg)) if neg else None}
    ph = [(r_["pos"], x) for r_, x in zip(rows, s) if flagged is None or r_["cluster_key"] not in flagged]
    pp = [x > thr for p, x in ph if p == 1]; pn = [x > thr for p, x in ph if p == 0]
    r["photo_recall"] = float(np.mean(pp)) if pp else None; r["photo_false_alarm"] = float(np.mean(pn)) if pn else None
    mx = {}
    for rr_, x in zip(rows, s): k = (rr_["dataset"], rr_["cluster_key"]); mx[k] = max(mx.get(k, -1), x)
    r["auc_max_score_sensitivity"] = L.auc_mw([mx[c[0]] for c in pos], [mx[c[0]] for c in neg])
    return r

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    if out.exists(): sys.exit("OUTDIR exists: a second run is a protocol violation")
    check_frozen(); out.mkdir(parents=True)
    flagged = {r["path"] for r in csv.DictReader(open(L.MAN / "leakflags.csv")) if r.get("flagged", "").lower() in ("1", "true", "yes")} if (L.MAN / "leakflags.csv").exists() else set()
    test = L.load_pool({"D-ZEN", "D-MEND", "D-HF", "D-M18K"}, {"TEST"}); res = {}; per = []
    fk = {r["cluster_key"] for r in test if r["path"] in flagged}
    for var in ("A", "B"):
        mdir = L.RES / "models" / var; cfg = json.load(open(mdir / "config.json")); thr = cfg["threshold"]; res[var] = {"config": cfg}
        for ds in ("D-ZEN", "D-MEND", "D-HF", "D-M18K"):
            rows = [r for r in test if r["dataset"] == ds]; imgs = L.load_images(rows, f"test-{ds}")
            P = v3model.predict_probs(mdir, imgs); s = 1 - P[:, 0]
            d = {"all": stats(rows, s, thr), "deleaked": stats(rows, s, thr, fk)}
            d["source_scores"] = {c: [float(np.mean([x for r, x in zip(rows, s) if r["cls"] == c])), float(np.median([x for r, x in zip(rows, s) if r["cls"] == c]))] for c in sorted({r["cls"] for r in rows})}
            if ds == "D-ZEN":
                agg = {}
                for r, p in zip(rows, P): agg.setdefault(r["cluster_key"], [r["y"], []])[1].append(p)
                yy = np.array([v[0] for v in agg.values()]); pr = np.array([np.mean(v[1], 0).argmax() for v in agg.values()])
                d["T2_class_recall"] = {L.CLASSES[c]: [float((pr[yy == c] == c).mean()), L.clopper(int((pr[yy == c] == c).sum()), int((yy == c).sum()))] for c in range(5)}
            res[var][ds] = d
            for r, x in zip(rows, s): per.append([var, ds, r["cluster_key"], r["path"], r["cls"], f"{x:.5f}"])
    json.dump(res, open(out / "result.json", "w"), indent=1, default=float)
    with open(out / "per-photo.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["variant", "dataset", "cluster", "path", "cls", "score"]); w.writerows(per)
    (out / "run.log").write_text("scored once; hashes verified; result.json and per-photo.csv are unedited\n")
    print("wrote", out)
