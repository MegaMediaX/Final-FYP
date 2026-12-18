"""Duplicate handling and clustering per PASS-CRITERIA sections 3 and 10 (H1, H2). Pure functions, no I/O.

A record is a dict with keys: path, gcls (grouping class; D-MEND uses the 3-way folder), sha, folder,
specimen_id ('' if none), seed ('' if none), ts (epoch or None), num (int or None), block (str or '')."""
from collections import Counter, defaultdict

from imgdedup import UF

PROX_SECONDS = 600
PROX_NUMBER = 3
GUARD_FRACTION = 0.02


def thresholds(dataset, mode):
    if mode == "full":
        return 6, (8 if dataset == "D-ZEN" else 10)
    if mode == "fallback":
        return 2, 2  # H2 guard: exact / rotated / flipped duplicates (Hamming <= 2) only
    return -1, -1  # "structural": exact sha256 copies and structural keys only, no dHash edge at all


def cluster_dataset(dataset, recs, pi, pj, pd, mode="full", use_time=True, use_number=True):
    """pi,pj,pd: near-duplicate pairs (local indices, min-Hamming over variants, d <= 10).
    Returns dict(dropped=[(idx, reason)], clusters=[[idx,...]])."""
    n = len(recs)
    h1, cthr = thresholds(dataset, mode)
    gc = [r["gcls"] for r in recs]
    by_sha = defaultdict(list)
    for i, r in enumerate(recs):
        by_sha[r["sha"]].append(i)
    edges = []  # (i, j, d) at H1 level incl. exact copies (d = 0)
    for g in by_sha.values():
        for k in range(1, len(g)):
            edges.append((g[0], g[k], 0))
    edges += [(int(a), int(b), int(d)) for a, b, d in zip(pi, pj, pd) if d <= h1]

    # H1: cross-class pairs are label noise; drop every copy of both
    why = {}
    dup = UF(n)
    for a, b, d in edges:
        if gc[a] == gc[b]:
            dup.union(a, b)
        else:
            tag = "exact" if recs[a]["sha"] == recs[b]["sha"] else f"near d={d}"
            why.setdefault(a, f"cross-class duplicate ({tag}) with {recs[b]['path']} [{gc[b]}]")
            why.setdefault(b, f"cross-class duplicate ({tag}) with {recs[a]['path']} [{gc[a]}]")
    bad_roots = {dup.find(i) for i in why}
    dropped = {}
    for i in range(n):
        if dup.find(i) in bad_roots:
            dropped[i] = why.get(i, "copy of a cross-class duplicate")

    live = [i for i in range(n) if i not in dropped]
    uf = UF(n)
    # same-class hash / exact edges (cross-class near pairs above h1 are simply not merged)
    for a, b, d in edges:
        if a in dropped or b in dropped:
            continue
        if gc[a] == gc[b]:
            uf.union(a, b)
    for a, b, d in zip(pi, pj, pd):
        a, b = int(a), int(b)
        if d <= cthr and a not in dropped and b not in dropped and gc[a] == gc[b]:
            uf.union(a, b)
    # specimen_id groups are unioned across classes so that a group spanning classes is detected and dropped.
    # seed (D-HF dup/scene group) and block (D-M18K time-lapse block) are unioned within a class only: an HF scene
    # legitimately holds photos of both labels.
    for field, cross_class in (("specimen_id", True), ("seed", False), ("block", False)):
        first = {}
        for i in live:
            v = recs[i][field]
            if v == "" or v is None:
                continue
            k = (v,) if cross_class else (v, gc[i])
            if k in first:
                uf.union(first[k], i)
            else:
                first[k] = i
    # proximity: same class and same folder, adjacent in time (<= 10 min) or, without time, in file number (<= 3)
    # H2 fallback / structural modes drop these heuristic merges (only specimen_id, seed, block, exact, <=2 remain)
    if mode != "full":
        use_time = use_number = False
    grp = defaultdict(list)
    for i in live:
        grp[(gc[i], recs[i]["folder"])].append(i)
    for members in grp.values():
        if use_time:
            t = sorted((i for i in members if recs[i]["ts"] is not None), key=lambda i: recs[i]["ts"])
            for a, b in zip(t, t[1:]):
                if recs[b]["ts"] - recs[a]["ts"] <= PROX_SECONDS:
                    uf.union(a, b)
        if use_number:
            m = sorted((i for i in members if recs[i]["ts"] is None and recs[i]["num"] is not None),
                       key=lambda i: recs[i]["num"])
            for a, b in zip(m, m[1:]):
                if recs[b]["num"] - recs[a]["num"] <= PROX_NUMBER:
                    uf.union(a, b)

    comps = defaultdict(list)
    for i in live:
        comps[uf.find(i)].append(i)
    clusters = []
    for members in comps.values():
        classes = {gc[i] for i in members}
        if len(classes) > 1:
            for i in members:
                dropped[i] = f"mixed-class cluster ({'/'.join(sorted(classes))})"
        else:
            clusters.append(sorted(members, key=lambda i: recs[i]["path"]))
    return {"dropped": sorted(dropped.items()), "clusters": clusters, "mode": mode}


def guard_stats(recs, result):
    """Per-class size, largest cluster, plus dropped fraction; and whether the H2 guard condition holds."""
    csize = Counter(r["gcls"] for r in recs)
    largest = Counter()
    for c in result["clusters"]:
        k = recs[c[0]]["gcls"]
        largest[k] = max(largest[k], len(c))
    ndrop = len(result["dropped"])
    frac_drop = ndrop / len(recs) if recs else 0.0
    over = {k: largest[k] / csize[k] for k in csize if csize[k] and largest[k] / csize[k] > GUARD_FRACTION}
    return {"class_size": dict(csize), "largest": dict(largest), "dropped": ndrop,
            "dropped_frac": frac_drop, "over_classes": over,
            "triggered": bool(over) or frac_drop > GUARD_FRACTION}


def choose_mode(full_stats, fallback_stats, structural_stats):
    """H2 guard. 'full' unless the guard triggers; then 'fallback' (Hamming <= 2). Declared extra step: if even the
    fallback drops more than 2 % of the photos or makes a cluster larger than both 2 % of its class and the largest purely structural cluster (the
    Hamming <= 2 edges chain whole time-lapses together), use 'structural' (no dHash edges, exact sha only)."""
    if not full_stats["triggered"]:
        return "full"
    if fallback_stats["dropped_frac"] > GUARD_FRACTION:  # even Hamming <= 2 deletes > 2 % (hash carries little information)
        return "structural"
    for k, n in fallback_stats["class_size"].items():
        lb = fallback_stats["largest"].get(k, 0)
        ls = structural_stats["largest"].get(k, 0)
        if lb > GUARD_FRACTION * n and lb > ls:
            return "structural"
    return "fallback"


def cluster_key(recs, members):
    return recs[members[0]]["path"]  # members are path-sorted; first path is a stable unique key
