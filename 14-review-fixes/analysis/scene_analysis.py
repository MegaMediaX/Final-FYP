#!/usr/bin/env python3
"""Scene-level re-analysis of the frozen photo-check results (review items C3, H4, H5).

READ ONLY on the existing per-photo CSVs. Nothing is re-tuned, no detector is run, no frozen
config is touched. Uses numpy only. Run:  python -I scene_analysis.py

Inputs : 07-mold-detection/04-tests-and-results/photocheck/per-photo-held.csv  (+ per-photo-dev.csv)
Outputs: scene-analysis.json (sorted keys), scene-analysis.md   (next to this script)

Method notes
- Unit of analysis = (class, scene): HF photos of one scene are near-duplicates; all 75 M18K held-out
  photos are one farm, 5 time-lapse blocks of 15 consecutive shots (blocks 1,3,5,7,9 of the sorted sample).
- Exact intervals: Clopper-Pearson (bisection on the binomial CDF, no scipy).
- Fisher exact test: two-sided, sum of hypergeometric probabilities <= observed.
- Bootstrap: resample scenes (units) with replacement within each class, 20000 reps, fixed seed.
- ROC/AUC score = flagged_frac (flagged area share of valid image) from the frozen config; the
  frozen SUSPECT decision is one threshold (0.015) on this score. Ties count 0.5.
"""
import csv
import json
import math
import os
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PC = os.path.normpath(os.path.join(
    HERE, "..", "..", "07-mold-detection", "04-tests-and-results", "photocheck"))
SEED = 20261218
NBOOT = 20000


def read(name):
    with open(os.path.join(PC, name), newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["flagged_frac"] = float(r["flagged_frac"]) if r["flagged_frac"] != "" else None  # gated photos have no score
    return rows


# ---------- exact statistics -------------------------------------------------
def _binom_cdf(k, n, p):
    if p <= 0:
        return 1.0
    if p >= 1:
        return 1.0 if k >= n else 0.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def clopper_pearson(k, n, alpha=0.05):
    if n == 0:
        return (None, None)

    def bisect(f, target, lo=0.0, hi=1.0):
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(mid) > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    # P(X >= k | p) = alpha/2 for lower; P(X <= k | p) = alpha/2 for upper
    lower = 0.0 if k == 0 else bisect(lambda p: 1 - _binom_cdf(k - 1, n, p), alpha / 2) if False else None
    # lower: smallest p with P(X>=k) >= alpha/2 ; P(X>=k) increases in p
    if k == 0:
        lower = 0.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if 1 - _binom_cdf(k - 1, n, mid) < alpha / 2:
                lo = mid
            else:
                hi = mid
        lower = (lo + hi) / 2
    if k == n:
        upper = 1.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if _binom_cdf(k, n, mid) > alpha / 2:
                lo = mid
            else:
                hi = mid
        upper = (lo + hi) / 2
    return (round(lower, 4), round(upper, 4))


def fisher_two_sided(a, b, c, d):
    """2x2 [[a,b],[c,d]] exact two-sided p; also one-sided p(row1 rate >= observed)."""
    n1, n2, k = a + b, c + d, a + c
    n = n1 + n2

    def pmf(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n, k)

    lo, hi = max(0, k - n2), min(k, n1)
    p_obs = pmf(a)
    two = sum(pmf(x) for x in range(lo, hi + 1) if pmf(x) <= p_obs * (1 + 1e-9))
    greater = sum(pmf(x) for x in range(a, hi + 1))
    return round(min(1.0, two), 4), round(min(1.0, greater), 4)


def auc(pos, neg):
    pos = np.asarray(pos, float)
    neg = np.asarray(neg, float)
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    gt = (pos[:, None] > neg[None, :]).sum()
    eq = (pos[:, None] == neg[None, :]).sum()
    return float((gt + 0.5 * eq) / (len(pos) * len(neg)))


# ---------- grouping ---------------------------------------------------------
def scored(rs):
    return [r["flagged_frac"] for r in rs if r["flagged_frac"] is not None]


def units(rows, classes):
    """dict (class, scene) -> list of rows"""
    u = defaultdict(list)
    for r in rows:
        if r["set"] in classes:
            u[(r["set"], r["scene"])].append(r)
    return u


def scene_table(rows):
    out = {}
    for (cls, sc), rs in sorted(units(rows, {"hf_mold_green", "hf_mold_dark", "hf_no_mold"}).items()):
        n = len(rs)
        s = sum(r["status"] == "SUSPECT" for r in rs)
        cj = sum(r["status"] == "CANNOT_JUDGE" for r in rs)
        out[f"{cls}/{sc}"] = {"n": n, "suspect": s, "cannot_judge": cj,
                              "mean_flagged_frac": round(float(np.mean(scored(rs))) if scored(rs) else float("nan"), 5)}
    return out


def scene_level(rows, classes):
    u = units(rows, classes)
    k = sum(any(r["status"] == "SUSPECT" for r in rs) for rs in u.values())
    n = len(u)
    rates = [sum(r["status"] == "SUSPECT" for r in rs) / len(rs) for rs in u.values()]
    return {"scenes": n, "scenes_with_any_suspect": k,
            "any_hit_rate": round(k / n, 4) if n else None,
            "any_hit_ci95_exact": list(clopper_pearson(k, n)),
            "mean_scene_suspect_rate": round(float(np.mean(rates)), 4) if rates else None}


def boot_scene_rate(rows, classes, rng):
    """cluster bootstrap of the photo-weighted pooled SUSPECT rate (resample scenes)."""
    u = list(units(rows, classes).values())
    nsc = len(u)
    k = np.array([sum(r["status"] == "SUSPECT" for r in rs) for rs in u], float)
    n = np.array([len(rs) for rs in u], float)
    idx = rng.integers(0, nsc, size=(NBOOT, nsc))
    rate = k[idx].sum(1) / n[idx].sum(1)
    return rate


def boot_diff(rows, pos_classes, neg_classes, rng):
    up = list(units(rows, pos_classes).values())
    un = list(units(rows, neg_classes).values())

    def arr(u):
        return (np.array([sum(r["status"] == "SUSPECT" for r in rs) for rs in u], float),
                np.array([len(rs) for rs in u], float))

    kp, np_ = arr(up)
    kn, nn = arr(un)
    ip = rng.integers(0, len(up), size=(NBOOT, len(up)))
    inn = rng.integers(0, len(un), size=(NBOOT, len(un)))
    rp = kp[ip].sum(1) / np_[ip].sum(1)
    rn = kn[inn].sum(1) / nn[inn].sum(1)
    d = rp - rn
    return d


def pct(a, lo=2.5, hi=97.5):
    return [round(float(np.percentile(a, lo)), 4), round(float(np.percentile(a, hi)), 4)]


def boot_auc(rows, pos_classes, neg_classes, rng, nboot=4000):
    up = [scored(rs) for rs in units(rows, pos_classes).values() if scored(rs)]
    un = [scored(rs) for rs in units(rows, neg_classes).values() if scored(rs)]
    vals = []
    for _ in range(nboot):
        sp = [up[i] for i in rng.integers(0, len(up), len(up))]
        sn = [un[i] for i in rng.integers(0, len(un), len(un))]
        p = [x for s in sp for x in s]
        q = [x for s in sn for x in s]
        vals.append(auc(p, q))
    return pct(vals)


def scene_auc(rows, pos_classes, neg_classes):
    p = [float(np.mean(scored(rs))) for rs in units(rows, pos_classes).values() if scored(rs)]
    q = [float(np.mean(scored(rs))) for rs in units(rows, neg_classes).values() if scored(rs)]
    return auc(p, q), len(p), len(q)


def roc_points(pos, neg, n=12):
    thr = sorted(set(pos) | set(neg))
    pts = []
    for t in [0.0] + thr:
        tpr = sum(x > t for x in pos) / len(pos)
        fpr = sum(x > t for x in neg) / len(neg)
        pts.append((t, round(tpr, 4), round(fpr, 4)))
    # thin out
    if len(pts) > n:
        step = max(1, len(pts) // n)
        pts = pts[::step]
    return pts


def m18k_blocks(held, dev):
    allr = sorted([r["file"] for r in held + dev if r["set"] == "m18k_healthy"])
    block_of = {f: i // 15 for i, f in enumerate(allr)}
    out = defaultdict(lambda: {"n": 0, "suspect": 0, "cannot_judge": 0, "max_flagged_frac": 0.0})
    for r in held:
        if r["set"] != "m18k_healthy":
            continue
        b = block_of[r["file"]]
        o = out[f"block_{b}"]
        o["n"] += 1
        o["suspect"] += r["status"] == "SUSPECT"
        o["cannot_judge"] += r["status"] == "CANNOT_JUDGE"
        o["max_flagged_frac"] = round(max(o["max_flagged_frac"], r["flagged_frac"] or 0.0), 5)
    for b, o in out.items():
        o["first_file"] = min(r["file"] for r in held if r["set"] == "m18k_healthy" and block_of[r["file"]] == int(b.split("_")[1]))
        o["last_file"] = max(r["file"] for r in held if r["set"] == "m18k_healthy" and block_of[r["file"]] == int(b.split("_")[1]))
    return dict(sorted(out.items()))


def main():
    held, dev = read("per-photo-held.csv"), read("per-photo-dev.csv")
    rng = np.random.default_rng(SEED)
    res = {"seed": SEED, "bootstrap_reps": NBOOT,
           "note": "held-out scenes were seen during rule design (H1); AI labels (H3); numbers are descriptive, not validation"}

    # 1. photo-level and within-HF comparison (held-out)
    def cnt(rows, cls):
        rs = [r for r in rows if r["set"] in cls]
        return sum(r["status"] == "SUSPECT" for r in rs), len(rs)

    comp = {}
    for name, cls in [("hf_no_mold", {"hf_no_mold"}), ("hf_mold_green", {"hf_mold_green"}),
                      ("hf_mold_dark", {"hf_mold_dark"}),
                      ("hf_mold_pooled", {"hf_mold_green", "hf_mold_dark"})]:
        k, n = cnt(held, cls)
        comp[name] = {"suspect": k, "n": n, "rate": round(k / n, 4), "ci95_exact_photo_level": list(clopper_pearson(k, n))}
    km, nm = cnt(held, {"hf_mold_green", "hf_mold_dark"})
    kn, nn = cnt(held, {"hf_no_mold"})
    p2, p1 = fisher_two_sided(km, nm - km, kn, nn - kn)
    comp["fisher_pooled_mold_vs_no_mold"] = {"p_two_sided": p2, "p_one_sided_mold_higher": p1,
                                              "note": "photo-level test, ignores clustering, so p is too small; read with the cluster bootstrap"}
    kg, ng = cnt(held, {"hf_mold_green"})
    p2g, p1g = fisher_two_sided(kg, ng - kg, kn, nn - kn)
    comp["fisher_green_vs_no_mold"] = {"p_two_sided": p2g, "p_one_sided_mold_higher": p1g}
    res["within_hf_photo_level_held_out"] = comp

    # 2. per-scene tables
    res["per_scene_held_out"] = scene_table(held)
    res["per_scene_dev"] = scene_table(dev)

    # 3. scene-level
    res["scene_level_held_out"] = {
        "green_mold": scene_level(held, {"hf_mold_green"}),
        "dark_mold": scene_level(held, {"hf_mold_dark"}),
        "mold_pooled": scene_level(held, {"hf_mold_green", "hf_mold_dark"}),
        "no_mold": scene_level(held, {"hf_no_mold"}),
    }
    a = res["scene_level_held_out"]
    ks, ns = a["mold_pooled"]["scenes_with_any_suspect"], a["mold_pooled"]["scenes"]
    kq, nq = a["no_mold"]["scenes_with_any_suspect"], a["no_mold"]["scenes"]
    f2, f1 = fisher_two_sided(ks, ns - ks, kq, nq - kq)
    a["fisher_scene_any_hit_mold_vs_no_mold"] = {"mold": f"{ks}/{ns}", "no_mold": f"{kq}/{nq}",
                                                  "p_two_sided": f2, "p_one_sided_mold_higher": f1}

    # 4. scene-cluster bootstrap
    b = {}
    for name, cls in [("hf_no_mold", {"hf_no_mold"}), ("hf_mold_green", {"hf_mold_green"}),
                      ("hf_mold_pooled", {"hf_mold_green", "hf_mold_dark"})]:
        r = boot_scene_rate(held, cls, rng)
        b[name + "_pooled_rate_95"] = pct(r)
    d = boot_diff(held, {"hf_mold_green", "hf_mold_dark"}, {"hf_no_mold"}, rng)
    b["rate_diff_mold_minus_no_mold_95"] = pct(d)
    b["prob_diff_le_0"] = round(float((d <= 0).mean()), 4)
    dg = boot_diff(held, {"hf_mold_green"}, {"hf_no_mold"}, rng)
    b["rate_diff_green_minus_no_mold_95"] = pct(dg)
    b["prob_green_diff_le_0"] = round(float((dg <= 0).mean()), 4)
    res["scene_cluster_bootstrap_held_out"] = b

    # 5. ROC / AUC of flagged_frac
    roc = {}
    for name, pc in [("mold_pooled_vs_hf_no_mold", {"hf_mold_green", "hf_mold_dark"}),
                     ("mold_green_vs_hf_no_mold", {"hf_mold_green"})]:
        pos = [r["flagged_frac"] for r in held if r["set"] in pc and r["flagged_frac"] is not None]
        neg = [r["flagged_frac"] for r in held if r["set"] == "hf_no_mold" and r["flagged_frac"] is not None]
        sa, sp_, sn_ = scene_auc(held, pc, {"hf_no_mold"})
        roc[name] = {"auc_photo_level": round(auc(pos, neg), 4),
                     "auc_scene_cluster_bootstrap_95": boot_auc(held, pc, {"hf_no_mold"}, rng),
                     "auc_scene_mean_score": round(sa, 4), "n_pos_scenes": sp_, "n_neg_scenes": sn_,
                     "roc_points_thr_tpr_fpr": roc_points(pos, neg)}
    # mold vs M18K healthy (different domain: confounded)
    posg = [r["flagged_frac"] for r in held if r["set"] in {"hf_mold_green", "hf_mold_dark"} and r["flagged_frac"] is not None]
    negm = [r["flagged_frac"] for r in held if r["set"] == "m18k_healthy" and r["flagged_frac"] is not None]
    roc["mold_pooled_vs_m18k_healthy_DOMAIN_CONFOUNDED"] = {"auc_photo_level": round(auc(posg, negm), 4),
                                                           "note": "different camera/species/lighting; do not read as discrimination"}
    # dev+held pooled (dev contaminated by tuning)
    both = held + dev
    pos = [r["flagged_frac"] for r in both if r["set"] in {"hf_mold_green", "hf_mold_dark"} and r["flagged_frac"] is not None]
    neg = [r["flagged_frac"] for r in both if r["set"] == "hf_no_mold" and r["flagged_frac"] is not None]
    roc["pooled_dev_plus_held_mold_vs_no_mold_DEV_CONTAMINATED"] = {
        "auc_photo_level": round(auc(pos, neg), 4),
        "auc_scene_cluster_bootstrap_95": boot_auc(both, {"hf_mold_green", "hf_mold_dark"}, {"hf_no_mold"}, rng),
        "note": "dev scenes chose the config, so this is optimistic by construction"}
    res["roc_auc_flagged_frac"] = roc

    # 6. M18K per block
    res["m18k_held_out_per_block"] = m18k_blocks(held, dev)
    k, n = cnt(held, {"m18k_healthy"})
    res["m18k_held_out_photo_level"] = {"suspect": k, "n": n, "ci95_exact_photo_level": list(clopper_pearson(k, n)),
                                        "blocks": 5,
                                        "block_level_ci95_exact_0_of_5": list(clopper_pearson(0, 5)),
                                        "note": "5 time-lapse blocks of one farm; effective n is closer to blocks (or beds, unknown) than photos"}

    with open(os.path.join(HERE, "scene-analysis.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
        f.write("\n")
    write_md(res)


def write_md(r):
    c = r["within_hf_photo_level_held_out"]
    s = r["scene_level_held_out"]
    b = r["scene_cluster_bootstrap_held_out"]
    ro = r["roc_auc_flagged_frac"]
    L = []
    L.append("# Scene-level re-analysis of the frozen photo check (generated by scene_analysis.py)\n")
    L.append("Frozen config and detector unchanged; per-photo CSVs re-read only. Held-out scenes were seen during rule design (H1) and labels are AI-made (H3): these are descriptive statistics, not validation.\n")
    L.append("## Within-HF comparison, held-out, photo level (CI too narrow: photos cluster in scenes)\n")
    L.append("| Class | SUSPECT / n | Rate | Exact 95 % CI (photo level) |\n|---|---|---|---|")
    for k in ["hf_no_mold", "hf_mold_green", "hf_mold_dark", "hf_mold_pooled"]:
        v = c[k]
        L.append(f"| {k} | {v['suspect']}/{v['n']} | {100*v['rate']:.1f} % | {100*v['ci95_exact_photo_level'][0]:.1f} to {100*v['ci95_exact_photo_level'][1]:.1f} % |")
    L.append(f"\nFisher exact, pooled mold vs no-mold: two-sided p = {c['fisher_pooled_mold_vs_no_mold']['p_two_sided']}, one-sided (mold higher) p = {c['fisher_pooled_mold_vs_no_mold']['p_one_sided_mold_higher']}. Green only vs no-mold: two-sided p = {c['fisher_green_vs_no_mold']['p_two_sided']}, one-sided p = {c['fisher_green_vs_no_mold']['p_one_sided_mold_higher']}. (Photo-level, ignores clustering.)\n")
    L.append("## Scene level, held-out (unit = scene within class)\n")
    L.append("| Class | Scenes | Scenes with any SUSPECT | Exact 95 % CI | Mean per-scene SUSPECT rate |\n|---|---|---|---|---|")
    for k in ["green_mold", "dark_mold", "mold_pooled", "no_mold"]:
        v = s[k]
        L.append(f"| {k} | {v['scenes']} | {v['scenes_with_any_suspect']} | {100*v['any_hit_ci95_exact'][0]:.1f} to {100*v['any_hit_ci95_exact'][1]:.1f} % | {100*v['mean_scene_suspect_rate']:.1f} % |")
    f = s["fisher_scene_any_hit_mold_vs_no_mold"]
    L.append(f"\nScene-level any-hit, mold {f['mold']} vs no-mold {f['no_mold']}: Fisher two-sided p = {f['p_two_sided']}.\n")
    L.append("## Scene-cluster bootstrap (20000 resamples of scenes, seed %d)\n" % r["seed"])
    L.append(f"- Pooled SUSPECT rate, no-mold: 95 % interval {b['hf_no_mold_pooled_rate_95']}")
    L.append(f"- Pooled SUSPECT rate, mold (green+dark): {b['hf_mold_pooled_pooled_rate_95']}; green only: {b['hf_mold_green_pooled_rate_95']}")
    L.append(f"- Difference mold minus no-mold: {b['rate_diff_mold_minus_no_mold_95']} (share of resamples with diff <= 0: {b['prob_diff_le_0']}); green only: {b['rate_diff_green_minus_no_mold_95']} (share <= 0: {b['prob_green_diff_le_0']})\n")
    L.append("## ROC / AUC of the flagged-area score (held-out)\n")
    for k in ["mold_pooled_vs_hf_no_mold", "mold_green_vs_hf_no_mold"]:
        v = ro[k]
        L.append(f"- {k}: AUC {v['auc_photo_level']} (photo level); scene-cluster bootstrap 95 % {v['auc_scene_cluster_bootstrap_95']}; scene-mean AUC {v['auc_scene_mean_score']} ({v['n_pos_scenes']} vs {v['n_neg_scenes']} scenes). AUC 0.5 = no discrimination.")
    v = ro["pooled_dev_plus_held_mold_vs_no_mold_DEV_CONTAMINATED"]
    L.append(f"- dev+held pooled (optimistic, dev chose the config): AUC {v['auc_photo_level']}, bootstrap 95 % {v['auc_scene_cluster_bootstrap_95']}")
    L.append(f"- mold vs M18K healthy: AUC {ro['mold_pooled_vs_m18k_healthy_DOMAIN_CONFOUNDED']['auc_photo_level']} (domain confounded: different camera/species/lighting)\n")
    L.append("## Per-scene held-out table\n")
    L.append("| Class/scene | n | SUSPECT | CANNOT_JUDGE | mean flagged area |\n|---|---|---|---|---|")
    for k, v in r["per_scene_held_out"].items():
        L.append(f"| {k} | {v['n']} | {v['suspect']} | {v['cannot_judge']} | {v['mean_flagged_frac']} |")
    L.append("\n## M18K held-out per time-lapse block (5 blocks of 15 consecutive shots)\n")
    L.append("| Block | files | n | SUSPECT | CANNOT_JUDGE | max flagged area |\n|---|---|---|---|---|---|")
    for k, v in r["m18k_held_out_per_block"].items():
        L.append(f"| {k} | {v['first_file']} to {v['last_file']} | {v['n']} | {v['suspect']} | {v['cannot_judge']} | {v['max_flagged_frac']} |")
    m = r["m18k_held_out_photo_level"]
    L.append(f"\nPhoto level 0/75 [0, 4.8 %] is not the honest interval. Block level 0/5: exact 95 % CI {m['block_level_ci95_exact_0_of_5']} (upper bound ~52 %). Beds are not identified in the dataset sample, so even 5 is an upper bound on the number of independent units.\n")
    with open(os.path.join(HERE, "scene-analysis.md"), "w") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
