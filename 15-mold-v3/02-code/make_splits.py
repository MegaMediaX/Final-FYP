#!/usr/bin/env python
"""Deterministic cluster split per PASS-CRITERIA.md section 4. Reads a clusters CSV (dataset,cluster_key,cls,path).
Writes manifests/<dataset>-split.csv and SPLIT-HASHES.txt. Uses file metadata only; never loads a model."""
import csv, hashlib, math, sys, collections, pathlib
SEED = "v3-split-20261218:"
def split_for(dataset, cls, keys):
    order = sorted(keys, key=lambda k: hashlib.sha256((SEED + dataset + ":" + k).encode()).hexdigest())
    n = len(order)
    if n < 3:
        return {k: "TRAIN" for k in order}
    n_test = max(1, round(0.30 * n)); n_val = max(1, round(0.15 * n)); n_train = n - n_test - n_val
    out = {}
    for i, k in enumerate(order):
        out[k] = "TRAIN" if i < n_train else ("VAL" if i < n_train + n_val else "TEST")
    return out
def grp(r):
    # optional `cls_split` column (D-MEND three-folder stratification); absent/empty -> plain cls, unchanged behaviour
    return r.get("cls_split") or r["cls"]
def main(clusters_csv, outdir):
    rows = list(csv.DictReader(open(clusters_csv)))
    by = collections.defaultdict(set)
    for r in rows: by[(r["dataset"], grp(r))].add(r["cluster_key"])
    assign = {}
    for (ds, cls), keys in by.items():
        for k, s in split_for(ds, cls, keys).items(): assign[(ds, cls, k)] = s
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "split.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["dataset", "cluster_key", "cls", "path", "split"])
        for r in rows: w.writerow([r["dataset"], r["cluster_key"], r["cls"], r["path"], assign[(r["dataset"], grp(r), r["cluster_key"])]])
    test = sorted(f'{r["dataset"]}|{r["path"]}' for r in rows if assign[(r["dataset"], grp(r), r["cluster_key"])] == "TEST")
    h = hashlib.sha256("\n".join(test).encode()).hexdigest()
    (outdir / "SPLIT-HASHES.txt").write_text(f"sha256 of sorted TEST path list ({len(test)} photos): {h}\n")
    cnt = collections.Counter((ds, cls, s) for (ds, cls, k), s in assign.items())
    for key in sorted(cnt): print(key, cnt[key])
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
