#!/usr/bin/env python3
"""One-shot scorer for the untouched test sets (protocol: ../untouched-test-protocol.md).

Usage (venv python, no -I because molddet2 is imported by path):
  07-mold-detection/03-code/.venv/bin/python untouched_score.py MANIFEST.csv OUTDIR
MANIFEST.csv columns: file (absolute path), cls (mold | no_mold), cluster (scene/bed/session id), source
Refuses to run if (a) a frozen hash differs, (b) OUTDIR/result.json already exists (score once).
Does NOT tune anything. Verdict thresholds are copied from the protocol and hashed with this file.
"""
import csv, hashlib, json, math, os, sys
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CODE = os.path.join(ROOT, "07-mold-detection", "03-code")
HASHES = {
    "configs/photocheck-v1.yaml": "584ccbf76931177933a25e7285cc3e383cf5c36b1e611dfd618d0b6fe0367393",
    "configs/tuned-cam1.yaml": "bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d",
    "molddet2/photocheck.py": "cd25bbc04c2e9c94e9b652461cc518b635cfe80c4fa43f83e3d2687e3a507756",
    "molddet2/photocheck.yaml": "6afe293c214b170f0795226c22dd739f5dd2907c004784c27dd639ef851e8647",
    "photocheck_eval.py": "c19526dfc043ea515bdccd20c7505c9ce50ef1c7672740094c8edc83d912b7e5",
}
# Pass/fail thresholds: identical to the protocol. Do not edit after the protocol commit.
MIN_MOLD_CLUSTERS = 10
MIN_NOMOLD_CLUSTERS = 10
MIN_SCENE_RECALL = 0.70        # share of mold clusters with >= 1 SUSPECT photo
MAX_NOMOLD_CLUSTER_FALSE = 0.10  # share of no-mold clusters with >= 1 SUSPECT photo
MAX_NOMOLD_PHOTO_FALSE = 0.05  # photo-level false-SUSPECT on no-mold
MIN_AUC_LOWER = 0.50           # lower end of scene-cluster bootstrap 95 % interval must exceed this
MAX_CANNOT_JUDGE = 0.30        # CANNOT_JUDGE share on all photos


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def main(manifest, outdir):
    for rel, h in HASHES.items():
        if sha(os.path.join(CODE, rel)) != h:
            sys.exit(f"hash mismatch {rel}: refusing to score")
    os.makedirs(outdir, exist_ok=True)
    res_path = os.path.join(outdir, "result.json")
    if os.path.exists(res_path):
        sys.exit("already scored once: refusing")
    sys.path.insert(0, CODE)
    from molddet2 import photocheck as pc
    cfg = pc.load_photo_config(os.path.join(CODE, "configs", "photocheck-v1.yaml"))
    rows = []
    for m in csv.DictReader(open(manifest, newline="")):
        r = pc.check_file(m["file"], cfg)
        ff = r.metrics.get("flagged_frac")
        rows.append({"file": m["file"], "cls": m["cls"], "cluster": m["cluster"], "source": m.get("source", ""),
                     "status": r.status, "reasons": ";".join(r.reasons),
                     "flagged_frac": "" if ff is None else round(float(ff), 6)})
    with open(os.path.join(outdir, "per-photo.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    cl = {}
    for r in rows:
        cl.setdefault((r["cls"], r["cluster"]), []).append(r)
    def clusters(c): return [v for (k, _), v in cl.items() if k == c]
    mold, nom = clusters("mold"), clusters("no_mold")
    hit = lambda v: any(x["status"] == "SUSPECT" for x in v)
    scene_recall = sum(map(hit, mold)) / len(mold) if mold else float("nan")
    nom_cluster_fp = sum(map(hit, nom)) / len(nom) if nom else float("nan")
    nomp = [x for v in nom for x in v]
    nom_photo_fp = sum(x["status"] == "SUSPECT" for x in nomp) / len(nomp) if nomp else float("nan")
    cj = sum(r["status"] == "CANNOT_JUDGE" for r in rows) / len(rows)
    sc = lambda v: [float(x["flagged_frac"]) for x in v if x["flagged_frac"] != ""]
    rng = np.random.default_rng(20261218)
    M, N = [sc(v) for v in mold if sc(v)], [sc(v) for v in nom if sc(v)]
    flat = lambda L: [x for s in L for x in s]
    point = auc(flat(M), flat(N)) if M and N else float("nan")
    boots = []
    for _ in range(4000):
        if not M or not N: break
        a = [M[i] for i in rng.integers(0, len(M), len(M))]; b = [N[i] for i in rng.integers(0, len(N), len(N))]
        boots.append(auc(flat(a), flat(b)))
    lo = float(np.percentile(boots, 2.5)) if boots else float("nan")
    checks = {
        "enough_clusters": len(mold) >= MIN_MOLD_CLUSTERS and len(nom) >= MIN_NOMOLD_CLUSTERS,
        "scene_recall_ge_min": scene_recall >= MIN_SCENE_RECALL,
        "nomold_cluster_false_le_max": nom_cluster_fp <= MAX_NOMOLD_CLUSTER_FALSE,
        "nomold_photo_false_le_max": nom_photo_fp <= MAX_NOMOLD_PHOTO_FALSE,
        "auc_lower_gt_0.5": lo > MIN_AUC_LOWER,
        "cannot_judge_le_max": cj <= MAX_CANNOT_JUDGE,
    }
    # Protocol criterion 1 / amendment 2026-12-18: too few clusters (including zero mold clusters) = INCONCLUSIVE, not FAIL.
    if not checks["enough_clusters"]:
        verdict = "INCONCLUSIVE"
    else:
        verdict = "PASS" if all(checks.values()) else "FAIL"
    out = {"verdict": verdict, "checks": checks, "mold_clusters": len(mold), "no_mold_clusters": len(nom),
           "scene_recall": scene_recall, "nomold_cluster_false_suspect": nom_cluster_fp,
           "nomold_photo_false_suspect": nom_photo_fp, "auc": point, "auc_boot95_lower": lo,
           "cannot_judge_share": cj, "manifest_sha256": sha(manifest), "script_sha256": sha(__file__),
           "frozen_hashes": HASHES}
    json.dump(out, open(res_path, "w"), indent=1, sort_keys=True)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
