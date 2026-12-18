#!/usr/bin/env python
"""Build the v3 data manifests (PASS-CRITERIA sections 2, 3, 10-H1/H2). Run with -I.
Metadata + pixel hashing only; no classifier. Writes files.csv, dhash.csv, dropped.csv,
cross-dataset-dups.csv, clusters.csv, split.csv (via make_splits.py), SPLIT-HASHES.txt, FLOW.md."""
import argparse, csv, os, subprocess, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
from clustering import choose_mode, cluster_dataset, guard_stats  # noqa: E402
from imgdedup import dhash_variants, last_number, name_timestamp, near_pairs, sha256_file  # noqa: E402

ROOT = HERE.parent
RAW = ROOT / "01-data" / "raw"
OUT = ROOT / "01-data" / "manifests"
FYP = ROOT.parent
HF_DIR = FYP / "07-mold-detection/01-sample-data/downloads/hf-trichoderma"
HF_LABELS = FYP / "07-mold-detection/04-tests-and-results/hf-labels/labels-clean.csv"
M18K_DIR = FYP / "07-mold-detection/01-sample-data/downloads/m18k-growth-sample"
ZEN_X = RAW / "zenodo-agaricus" / "x"
ZEN_GROUPS = RAW / "zenodo-splits/x/agaricus-illumination-lodo/data/specimen_groups.csv"
MEND_X = RAW / "mendeley" / "x"
IMG_EXT = {".jpg", ".jpeg", ".png"}
ZEN_CODE = {"0hl": "healthy", "bb": "bb", "cw": "cw", "db": "db", "wb": "wb"}
MEND_MAP = {"healthy": ("healthy", "healthy"), "single-infected": ("mold", "single-infected"),
            "mixed-infected": ("mold", "mixed-infected")}
LABEL_RANK = {"D-ZEN": 3, "D-MEND": 3, "D-HF": 2, "D-M18K": 1}  # native folders > AI labels > assumption
SOURCE = {"D-ZEN": "dataset-native", "D-MEND": "dataset-native", "D-HF": "AI", "D-M18K": "assumed"}
ORDER = ["D-ZEN", "D-MEND", "D-HF", "D-M18K"]
SPLIT_WEAK = {"D-HF", "D-M18K"}


def rec(dataset, relpath, cls, folder, **kw):
    r = dict(dataset=dataset, path=relpath, cls=cls, gcls=cls, folder=folder, label_source=SOURCE[dataset],
             specimen_id="", seed="", block="", cls_split="", sha="", width=0, height=0, ts=None, num=None)
    r.update(kw)
    return r


def ensure_link(name, target):
    """Expose an external image folder under raw/ (symlink, read-only use) so paths are relative to raw/."""
    link = RAW / name
    if not link.exists():
        link.symlink_to(target)
    return link


def collect_hf(notes):
    link = ensure_link("hf-trichoderma", HF_DIR)
    out = []
    for r in csv.DictReader(open(HF_LABELS, newline="")):
        lab = r["final_label"]
        if lab not in ("mold", "no_mold"):
            continue
        p = link / r["file"]
        if not p.exists():
            notes.append(f"D-HF: labelled file missing: {r['file']}")
            continue
        cls = "mold" if lab == "mold" else "healthy"
        out.append(rec("D-HF", f"hf-trichoderma/{r['file']}", cls, "hf-trichoderma", seed=r["dup_group"],
                       ts=name_timestamp(r["file"]), num=last_number(r["file"])))
    return out


def collect_m18k(notes):
    link = ensure_link("m18k-growth-sample", M18K_DIR)
    files = sorted(p.name for p in link.iterdir() if p.suffix.lower() in IMG_EXT)
    # reuse 14-review-fixes/analysis/scene_analysis.py m18k_blocks logic: block = index in sorted list // 15
    return [rec("D-M18K", f"m18k-growth-sample/{f}", "healthy", "m18k-growth-sample", block=f"b{i // 15}",
                num=last_number(f)) for i, f in enumerate(files)]


def collect_zen(notes):
    rows = [r for r in csv.DictReader(open(ZEN_GROUPS, newline="")) if r["domain"] == "ab009"]
    found = {}
    for p in ZEN_X.rglob("*"):
        if p.suffix.lower() in IMG_EXT and "white" in p.parts:
            found[p.name] = p
    out, miss = [], 0
    for r in rows:
        # the archive names cobweb `kw` (w_kw_0001.jpg, folder w1_kw); the authors' CSV names it `cw`
        name = r["path"].split("/")[-1].replace("_cw_", "_kw_")
        p = found.pop(name, None)
        if p is None:
            miss += 1
            continue
        out.append(rec("D-ZEN", str(p.relative_to(RAW)), ZEN_CODE[r["class"]], p.parent.name, specimen_id=f"{r['specimen_id']}"))
    notes.append(f"D-ZEN: CSV ab009 rows {len(rows)}, matched files {len(out)}, CSV rows without file {miss}, "
                 f"extracted white-light files not in CSV {len(found)}")
    return out


def collect_mend(notes):
    out, odd = [], Counter()
    for p in sorted(MEND_X.rglob("*")):
        if p.suffix.lower() not in IMG_EXT or not p.is_file():
            continue
        folder = p.parent.name.strip().lower().replace(" ", "-").replace("_", "-")
        if folder not in MEND_MAP:
            odd[p.parent.name] += 1
            continue
        cls, f3 = MEND_MAP[folder]
        out.append(rec("D-MEND", str(p.relative_to(RAW)), cls, f3, gcls=f3, cls_split=f3,
                       num=last_number(p.name)))
    if odd:
        notes.append(f"D-MEND: images in unexpected folders (excluded): {dict(odd)}")
    return out


COLLECT = {"D-ZEN": collect_zen, "D-MEND": collect_mend, "D-HF": collect_hf, "D-M18K": collect_m18k}


def _work(path):
    try:
        sha = sha256_file(path)
        hs, w, h, ex = dhash_variants(path)
        return path, sha, hs, w, h, ex, ""
    except Exception as e:  # unreadable / corrupt image -> dropped with reason
        return path, "", [], 0, 0, None, f"{type(e).__name__}: {e}"


def hash_all(recs, procs=8):
    paths = [str(RAW / r["path"]) for r in recs]
    with Pool(procs) as pool:
        res = pool.map(_work, paths, chunksize=16)
    bad = []
    for r, (p, sha, hs, w, h, ex, err) in zip(recs, res):
        r["sha"], r["width"], r["height"], r["hashes"], r["exif"] = sha, w, h, hs, ex
        if ex is not None:
            r["ts"] = ex
        if err:
            bad.append((r, err))
    return bad


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def build(datasets, out, procs=8, run_split=True):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    notes = []
    recs = []
    for ds in datasets:
        recs += COLLECT[ds](notes)
    print({ds: sum(r["dataset"] == ds for r in recs) for ds in datasets}, flush=True)
    bad = hash_all(recs, procs)
    write_csv(out / "files.csv", ["dataset", "path", "cls", "folder", "label_source", "sha256", "width", "height"],
              [[r["dataset"], r["path"], r["cls"], r["folder"], r["label_source"], r["sha"], r["width"], r["height"]] for r in recs])
    write_csv(out / "dhash.csv", ["dataset", "path"] + [f"v{k}" for k in range(8)],
              [[r["dataset"], r["path"]] + [f"{h:016x}" for h in r["hashes"]] for r in recs if r["hashes"]])
    dropped = [(r["dataset"], r["path"], r["cls"], r["folder"], "unreadable image: " + e) for r, e in bad]
    ok = [r for r in recs if r["hashes"]]
    exif_stats = {ds: (sum(r["exif"] is not None for r in ok if r["dataset"] == ds), sum(r["dataset"] == ds for r in ok)) for ds in datasets}

    # all pairs with d<=10 over every image (cross- and within-dataset), once
    H = np.array([r["hashes"] for r in ok], dtype=np.uint64)
    I, J, D = near_pairs(H, 10)
    gidx = {id(r): k for k, r in enumerate(ok)}
    by_ds = {ds: [r for r in ok if r["dataset"] == ds] for ds in datasets}
    pos = {}
    for ds, lst in by_ds.items():
        for k, r in enumerate(lst):
            pos[gidx[id(r)]] = (ds, k)
    local = {ds: ([], [], []) for ds in datasets}
    cross = []
    for a, b, d in zip(I, J, D):
        (da, ka), (db, kb) = pos[a], pos[b]
        if da == db:
            for lst, v in zip(local[da], (ka, kb, d)):
                lst.append(v)
        else:
            cross.append((a, b, int(d)))
    for ds in datasets:
        local[ds] = tuple(np.array(x, dtype=int) for x in local[ds])

    # per dataset: run full and fallback; apply H2 guard on the full result
    guard = {}
    for ds in datasets:
        lst = by_ds[ds]
        kw = dict(use_time=ds != "D-ZEN", use_number=ds not in ("D-ZEN", "D-M18K"))
        full = cluster_dataset(ds, lst, *local[ds], mode="full", **kw)
        fb = cluster_dataset(ds, lst, *local[ds], mode="fallback", **kw)
        st = cluster_dataset(ds, lst, *local[ds], mode="structural", **kw)
        gf, gb, gs = guard_stats(lst, full), guard_stats(lst, fb), guard_stats(lst, st)
        npair = max(1, len(lst) * (len(lst) - 1) // 2)
        pr = {t: float((local[ds][2] <= t).sum()) / npair for t in (2, 6, 10)}
        guard[ds] = dict(pairs=pr, full=gf, fallback=gb, structural=gs, triggered=gf["triggered"], mode=choose_mode(gf, gb, gs))

    # cross-dataset duplicates: exact or near (<=6; <=2 if either dataset fell back); drop the weaker label source
    cross_rows, cross_drop = [], set()
    sha_first = {}
    pairs = list(cross)
    byshas = defaultdict(list)
    for k, r in enumerate(ok):
        byshas[r["sha"]].append(k)
    for g in byshas.values():
        for a in g:
            for b in g:
                if a < b and ok[a]["dataset"] != ok[b]["dataset"]:
                    pairs.append((a, b, 0))
    seen = set()
    for a, b, d in sorted(pairs):
        if (a, b) in seen:
            continue
        seen.add((a, b))
        ra, rb = ok[a], ok[b]
        lim = min({"full": 6, "fallback": 2, "structural": 0}[guard[x["dataset"]]["mode"]] for x in (ra, rb))
        if d > lim:
            continue
        wa, wb = LABEL_RANK[ra["dataset"]], LABEL_RANK[rb["dataset"]]
        weak = ra if (wa, ORDER.index(ra["dataset"])) < (wb, ORDER.index(rb["dataset"])) else rb
        if wa == wb:
            weak = rb if ORDER.index(ra["dataset"]) < ORDER.index(rb["dataset"]) else ra
        cross_rows.append([ra["dataset"], ra["path"], ra["cls"], rb["dataset"], rb["path"], rb["cls"], d,
                           "exact" if ra["sha"] == rb["sha"] else "near", weak["dataset"], weak["path"]])
        cross_drop.add(id(weak))
    write_csv(out / "cross-dataset-dups.csv",
              ["dataset_a", "path_a", "cls_a", "dataset_b", "path_b", "cls_b", "hamming", "kind", "dropped_dataset", "dropped_path"], cross_rows)

    # final clustering after cross-dataset drops
    cluster_rows, assign_stats = [], {}
    final = {}
    for ds in datasets:
        lst = [r for r in by_ds[ds] if id(r) not in cross_drop]
        for r in by_ds[ds]:
            if id(r) in cross_drop:
                dropped.append((ds, r["path"], r["cls"], r["folder"], "cross-dataset duplicate (weaker label source)"))
        # re-index pairs to the retained list
        keep_idx = {id(r): k for k, r in enumerate(lst)}
        old = {k: keep_idx.get(id(r)) for k, r in enumerate(by_ds[ds])}
        pi, pj, pd = local[ds]
        sel = [(old[a], old[b], d) for a, b, d in zip(pi, pj, pd) if old[a] is not None and old[b] is not None]
        arr = [np.array(x, dtype=int) for x in zip(*sel)] if sel else [np.zeros(0, int)] * 3
        mode = guard[ds]["mode"]
        kw = dict(use_time=ds != "D-ZEN", use_number=ds not in ("D-ZEN", "D-M18K"))
        res = cluster_dataset(ds, lst, *arr, mode=mode, **kw)
        final[ds] = (lst, res)
        for i, why in res["dropped"]:
            r = lst[i]
            dropped.append((ds, r["path"], r["cls"], r["folder"], why))
        for c in res["clusters"]:
            key = lst[c[0]]["path"]
            for i in c:
                r = lst[i]
                cluster_rows.append([ds, key, r["cls"], r["path"], r["cls_split"]])
    has_split_col = any(r[4] for r in cluster_rows)
    hdr = ["dataset", "cluster_key", "cls", "path"] + (["cls_split"] if has_split_col else [])
    write_csv(out / "clusters.csv", hdr, [r if has_split_col else r[:4] for r in cluster_rows])
    write_csv(out / "dropped.csv", ["dataset", "path", "cls", "folder", "reason"], sorted(dropped))
    if run_split:
        subprocess.run([sys.executable, "-I", str(HERE / "make_splits.py"), str(out / "clusters.csv"), str(out)], check=True)
    write_flow(out, datasets, by_ds, final, guard, dropped, cross_rows, exif_stats, notes, bad)
    return final, guard


def hist(sizes):
    bins = [(1, 1), (2, 2), (3, 5), (6, 10), (11, 20), (21, 10**9)]
    names = ["1", "2", "3-5", "6-10", "11-20", ">20"]
    return {n: sum(lo <= s <= hi for s in sizes) for n, (lo, hi) in zip(names, bins)}


def write_flow(out, datasets, by_ds, final, guard, dropped, cross_rows, exif_stats, notes, bad):
    split = {}
    sp = out / "split.csv"
    if sp.exists():
        for r in csv.DictReader(open(sp)):
            split[(r["dataset"], r["path"])] = r["split"]
    L = ["# FLOW: photos -> dropped -> clusters -> TRAIN/VAL/TEST", "",
         "Generated by `02-code/build_manifests.py` (metadata and pixel hashes only; no classifier). Split rule: `make_splits.py` (frozen).", ""]
    L += ["## H2 collapse guard", "", "| dataset | guard triggered | mode used | largest cluster / class (full dHash rules) | dropped % (full) | largest / class (fallback, Hamming<=2) | largest / class (structural, no dHash) |", "|---|---|---|---|---|---|---|"]
    for ds in datasets:
        g = guard[ds]
        f = lambda s: ", ".join(f"{k}: {s['largest'].get(k,0)}/{n} ({100*s['largest'].get(k,0)/n:.1f}%)" for k, n in sorted(s["class_size"].items()))
        L.append(f"| {ds} | {'YES' if g['triggered'] else 'no'} | { {'full': 'full (dHash 6 / 8 / 10)', 'fallback': 'fallback (dHash <= 2 + specimen_id/dup-group/block/exact; time and file-number proximity off)', 'structural': 'structural (NO dHash edges: exact sha + specimen_id/structure only; fallback also collapsed)'}[g['mode']] } | {f(g['full'])} | {100*g['full']['dropped_frac']:.2f} | {f(g['fallback'])} | {f(g['structural'])} |")
    L += ["", "Share of all within-dataset photo pairs whose 64-bit dHash distance (min over the 8 dihedral variants) is within a threshold "
          "(a high share means the hash carries little information for that dataset): "
          + "; ".join(f"{ds}: <=2 {100*guard[ds]['pairs'][2]:.2f}%, <=6 {100*guard[ds]['pairs'][6]:.2f}%, <=10 {100*guard[ds]['pairs'][10]:.2f}%" for ds in datasets)]
    for ds in datasets:
        g = guard[ds]["full"]
        why = ("; ".join(f"{k} largest cluster {100*v:.1f}% of class" for k, v in sorted(g["over_classes"].items())) or "no class over 2 %")
        L.append(f"- {ds}: guard cause = {why}; photos that the full H1 rules would drop = {100*g['dropped_frac']:.2f}% ({g['dropped']}); "
                 f"photos dropped in the final mode = {sum(1 for d in dropped if d[0]==ds)}.")
    L += ["", "Guard text: triggers if the largest cluster of any class > 2 % of that class, or > 2 % of photos would be dropped. "
          "For D-HF and D-M18K the time-lapse/scene structure alone makes clusters larger than 2 %, so the guard is expected to trigger there by construction; "
          "in fallback mode the dataset-native keys (specimen_id, HF dup_group, M18K blocks) and exact copies are kept, the dHash merge is reduced to Hamming <= 2 and the time / file-number proximity merge is switched off (H2: only specimen_id and exact/rotated/flipped duplicates are used).", ""]
    L += ["## Flow per dataset and class", "", "| dataset | class | photos | dropped | kept | clusters | TRAIN ph/cl | VAL ph/cl | TEST ph/cl |", "|---|---|---|---|---|---|---|---|---|"]
    drop_set = defaultdict(set)
    for d in dropped:
        drop_set[d[0]].add(d[1])
    summ = {}
    for ds in datasets:
        lst, res = final[ds]
        allr = [r for r in by_ds[ds]]
        dkeys = {r["gcls"] for r in allr}
        for cls in sorted(dkeys):
            photos = sum(r["gcls"] == cls for r in allr)
            drp = sum(1 for r in allr if r["gcls"] == cls and r["path"] in drop_set[ds])
            cl = [c for c in res["clusters"] if lst[c[0]]["gcls"] == cls]
            cnt = {}
            for s in ("TRAIN", "VAL", "TEST"):
                ph = sum(1 for c in cl for i in c if split.get((ds, lst[i]["path"])) == s)
                nc = sum(1 for c in cl if split.get((ds, lst[c[0]]["path"])) == s)
                cnt[s] = f"{ph}/{nc}"
            L.append(f"| {ds} | {cls} | {photos} | {drp} | {photos-drp} | {len(cl)} | {cnt['TRAIN']} | {cnt['VAL']} | {cnt['TEST']} |")
            summ[(ds, cls)] = (len(cl), max((len(c) for c in cl), default=0), hist([len(c) for c in cl]))
    L += ["", "## Cluster-size histogram (photos per cluster) and largest cluster per class", "", "| dataset | class | clusters | largest | 1 | 2 | 3-5 | 6-10 | 11-20 | >20 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for (ds, cls), (n, mx, h) in summ.items():
        L.append(f"| {ds} | {cls} | {n} | {mx} | " + " | ".join(str(h[k]) for k in ["1", "2", "3-5", "6-10", "11-20", ">20"]) + " |")
    L += ["", "## Dropped photos", ""]
    rc = Counter((d[0], d[4].split(" with ")[0].split(":")[0]) for d in dropped)
    L += ["| dataset | reason | photos |", "|---|---|---|"] + [f"| {k[0]} | {k[1]} | {v} |" for k, v in sorted(rc.items())]
    if not dropped:
        L.append("| (none) | | 0 |")
    L += ["", "Full list with partner paths: `dropped.csv`. Cross-dataset duplicates: `cross-dataset-dups.csv` "
          f"({len(cross_rows)} pairs).", "", "## Timestamps", ""]
    for ds, (a, b) in exif_stats.items():
        L.append(f"- {ds}: EXIF capture time present in {a}/{b} photos" + ("; EXIF is stripped, time proximity uses file-name timestamps where present, else file-number proximity <= 3 within the folder" if a == 0 else ""))
    if notes or bad:
        L += ["", "## Notes", ""] + [f"- {n}" for n in notes] + [f"- unreadable: {r['path']} ({e})" for r, e in bad]
    old = (out / "FLOW.md").read_text() if (out / "FLOW.md").exists() else ""
    tail = old[old.index("<!-- LEAK-CHECK -->"):] if "<!-- LEAK-CHECK -->" in old else ""
    (out / "FLOW.md").write_text("\n".join(L) + "\n\n" + tail)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", nargs="+", default=ORDER, choices=ORDER)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    build(a.datasets, a.out, a.procs)
