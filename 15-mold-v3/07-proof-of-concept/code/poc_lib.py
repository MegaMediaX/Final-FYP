"""Pure (numpy-only) helpers for the proof-of-concept protocol: row loading with split guards, subset
sampling, thresholds, cluster-level metrics, de-leak filter, N-curve reading, M18K block report.
No torch here. Statistics are reused from ../../02-code/v3lib.py (auc_mw, boot_auc, clopper, cluster_scores)."""
import csv, hashlib, os, random, sys, pathlib
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
V3ROOT = HERE.parents[1]
sys.path.insert(0, str(V3ROOT / "02-code"))
import v3lib as L  # noqa: E402  (frozen v3 statistics; hash listed in PRETRAIN-HASHES)

SEED_BOOT = 20261218
BOOT_B = 4000
FA_TARGET = 0.05
SUBSET_SEEDS = (0, 1, 2, 3, 4)
SUBSET_SIZES = (20, 50)            # plus "all"
S2_PHOTO_FA = 0.15                  # old v3 S2 line, reported for D-M18K only, not a gate here (M4)
GATE = dict(auc=0.85, auc_lo=0.75, recall=0.75, fa=0.20)
MIN_CLASS_CLUSTERS = 5              # per-class recall with fewer clusters is labelled "not testable" (L5)
MIN_CLUSTERS_PER_SIDE = 10          # v3 X1 rule: fewer than 10 positive or 10 negative clusters => INCONCLUSIVE
ALLOWED = {"dry": ("TRAIN", "VAL"), "locked": ("TRAIN", "VAL", "TEST")}
DOMAINS = ("D-ZEN", "D-MEND", "D-HF", "D-M18K")


# ---------------------------------------------------------------- data
def load_rows(mode, split_csv=None):
    """Rows of split.csv restricted to the splits allowed in `mode`. Rows of any other split are discarded at
    read time and never kept (dry mode therefore never holds a TEST row)."""
    allowed = ALLOWED[mode]
    path = split_csv or (V3ROOT / "01-data" / "manifests" / "split.csv")
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            if r["split"] in allowed:
                r["pos"] = int(r["cls"] != "healthy")
                out.append(r)
    assert_split_allowed(out, mode)
    return out


def assert_split_allowed(rows, mode):
    bad = [r for r in rows if r["split"] not in ALLOWED[mode]]
    if bad:
        raise AssertionError(f"{len(bad)} rows outside allowed splits {ALLOWED[mode]} in mode {mode}")


def select(rows, dataset, split, healthy=None):
    return [r for r in rows if r["dataset"] == dataset and r["split"] == split
            and (healthy is None or (r["cls"] == "healthy") == healthy)]


def sample_subset(rows, n, seed):
    """Same draw as the prototype: random.Random(seed).sample over the healthy TRAIN rows in file order.
    n=None means all rows. Returns None when the pool is smaller than n (config skipped)."""
    if n is None:
        return list(rows)
    if len(rows) < n:
        return None
    return random.Random(seed).sample(list(rows), n)


# ---------------------------------------------------------------- threshold
def threshold_for(cs, fa=FA_TARGET):
    """cs = cluster_scores output. Same rule as v3 final_train.threshold_for: the (floor(fa*n)+1)-th largest
    healthy cluster score; alarm if score > t. Returns (t, n_healthy_clusters)."""
    h = sorted([c[2] for c in cs if c[1] == 0], reverse=True)
    if not h:
        raise ValueError("no healthy cluster to set a threshold")
    allowed = int(np.floor(fa * len(h)))
    return float(h[min(allowed, len(h) - 1)]), len(h)


# ---------------------------------------------------------------- metrics
def cluster_table(rows, scores):
    """list of (key, pos, mean score, cls, n_photos) per (dataset, cluster_key); asserts one class per cluster."""
    agg = {}
    for r, s in zip(rows, scores):
        k = (r["dataset"], r["cluster_key"])
        a = agg.setdefault(k, dict(pos=r["pos"], cls=r["cls"], s=[]))
        assert a["cls"] == r["cls"], f"cluster {k} mixes classes"
        a["s"].append(float(s))
    return [(k, v["pos"], float(np.mean(v["s"])), v["cls"], len(v["s"])) for k, v in agg.items()]


def _rate(k, n):
    lo, hi = L.clopper(k, n) if n else (float("nan"), float("nan"))
    return dict(k=int(k), n=int(n), rate=(k / n if n else float("nan")), lo=lo, hi=hi)


def metrics(rows, scores, t, boot=True):
    """All numbers for one (config, eval set). Cluster level is primary, photo level secondary."""
    ct = cluster_table(rows, scores)
    cs = [(c[0], c[1], c[2]) for c in ct]
    pos = [c for c in ct if c[1] == 1]; neg = [c for c in ct if c[1] == 0]
    out = dict(n_clusters=len(ct), n_pos_clusters=len(pos), n_neg_clusters=len(neg), threshold=t)
    if pos and neg:
        pt, lo, hi = L.boot_auc(cs, B=BOOT_B, seed=SEED_BOOT) if boot else (L.auc_mw([c[2] for c in pos], [c[2] for c in neg]), float("nan"), float("nan"))
        out.update(auc=pt, auc_lo=lo, auc_hi=hi)
    else:
        out.update(auc=float("nan"), auc_lo=float("nan"), auc_hi=float("nan"))
    out["recall"] = _rate(sum(c[2] > t for c in pos), len(pos)) if pos else None
    out["false_alarm"] = _rate(sum(c[2] > t for c in neg), len(neg)) if neg else None
    per = {}
    for cl in sorted({c[3] for c in pos}):
        sub = [c for c in pos if c[3] == cl]; per[cl] = _rate(sum(c[2] > t for c in sub), len(sub))
    out["per_class_recall"] = per
    out["per_class_testable"] = {cl: sum(1 for c in pos if c[3] == cl) >= MIN_CLASS_CLUSTERS for cl in per}
    s = np.asarray(scores, float); y = np.asarray([r["pos"] for r in rows])
    ph = dict(n_photos=len(rows))
    ph["auc"] = float(L.auc_mw(s[y == 1], s[y == 0])) if (y == 1).any() and (y == 0).any() else float("nan")
    ph["recall"] = _rate(int((s[y == 1] > t).sum()), int((y == 1).sum())) if (y == 1).any() else None
    ph["false_alarm"] = _rate(int((s[y == 0] > t).sum()), int((y == 0).sum())) if (y == 0).any() else None
    out["photo_level"] = ph
    return out


def deleak(rows, scores, leak_clusters):
    """Drop every cluster in leak_clusters {(dataset, cluster_key)} (any photo flagged in leakflags.csv)."""
    keep = [i for i, r in enumerate(rows) if (r["dataset"], r["cluster_key"]) not in leak_clusters]
    return [rows[i] for i in keep], [scores[i] for i in keep]


def leak_clusters_from_csv(path, mode):
    assert mode == "locked", "leakflags.csv lists TEST photos; it is read in locked mode only"
    out = set()
    with open(path) as fh:
        for r in csv.DictReader(fh):
            if r["flagged"].strip().lower() == "true":
                out.add((r["dataset"], r["cluster_key"]))
    return out


def has_both_sides(m):
    """True when a metrics dict (or None) has at least one positive and one healthy cluster."""
    return bool(m) and bool(m["n_pos_clusters"]) and bool(m["n_neg_clusters"])


DELEAK_EMPTY_SIDE = "NOT_APPLICABLE (one side empty after de-leak)"


# ---------------------------------------------------------------- gate and curve
def gate_verdict(m):
    """Pre-registered per-domain rule, evaluated on one metrics dict (N=all). Returns (verdict, reasons)."""
    if m["n_pos_clusters"] == 0 or m["n_neg_clusters"] == 0:
        return "NOT_APPLICABLE", ["needs both positive and negative clusters"]
    if m["n_pos_clusters"] < MIN_CLUSTERS_PER_SIDE or m["n_neg_clusters"] < MIN_CLUSTERS_PER_SIDE:
        return "INCONCLUSIVE", [f"fewer than {MIN_CLUSTERS_PER_SIDE} clusters on one side ({m['n_pos_clusters']} pos, {m['n_neg_clusters']} neg)"]
    checks = {
        "auc>=0.85": m["auc"] >= GATE["auc"],
        "auc_lo>=0.75": m["auc_lo"] >= GATE["auc_lo"],
        "recall>=0.75": m["recall"]["rate"] >= GATE["recall"],
        "false_alarm<=0.20": m["false_alarm"]["rate"] <= GATE["fa"],
    }
    failed = [k for k, v in checks.items() if not v]
    return ("PASS" if not failed else "FAIL"), failed


def summarize_seeds(ms):
    """ms = list of metrics dicts (one per seed). mean/min/max of auc, auc_lo, recall, false alarm."""
    def col(f):
        v = np.array([f(m) for m in ms], float)
        return dict(mean=float(v.mean()), min=float(v.min()), max=float(v.max()))
    return dict(n_seeds=len(ms), auc=col(lambda m: m["auc"]), auc_lo=col(lambda m: m["auc_lo"]),
                recall=col(lambda m: m["recall"]["rate"]), false_alarm=col(lambda m: m["false_alarm"]["rate"]))


def n_meets_gate(ms):
    """Curve criterion for one N (list of per-seed metrics; length 1 for N=all):
    mean AUC >= 0.85, WORST-seed AUC lower CI bound >= 0.75, mean recall >= 0.75, mean false alarm <= 0.20."""
    sm = summarize_seeds(ms)
    return bool(sm["auc"]["mean"] >= GATE["auc"] and sm["auc_lo"]["min"] >= GATE["auc_lo"]
                and sm["recall"]["mean"] >= GATE["recall"] and sm["false_alarm"]["mean"] <= GATE["fa"])


def read_n_curve(per_n, order=("20", "50", "all")):
    """per_n: {"20": [metrics...], "50": [...], "all": [...]}; missing/empty N skipped. Returns the smallest N
    meeting the criterion, else 'not reached'. Only evaluated for domains whose gate is applicable."""
    for n in order:
        ms = per_n.get(n)
        if ms and n_meets_gate(ms):
            return n
    return "not reached"


# ---------------------------------------------------------------- M18K (healthy-only)
def m18k_report(rows, scores, t):
    """Healthy-only false-alarm report. Time information in this dataset: none usable for 'per day'
    (EXIF stripped, no timestamps in file names); the only structure is the time-lapse block (cluster) of 15
    consecutive frames. So: per block, plus pooled. Clopper intervals on blocks are valid; photo intervals
    treat photos as independent and are therefore optimistic (anti-conservative)."""
    assert all(r["pos"] == 0 for r in rows), "M18K is assumed healthy"
    ct = cluster_table(rows, scores)
    blocks = []
    for k, _, s, _, n in sorted(ct, key=lambda c: c[0][1]):
        ps = [float(x) for r, x in zip(rows, scores) if (r["dataset"], r["cluster_key"]) == k]
        blocks.append(dict(block=k[1], n_photos=n, block_score=s, block_alarm=bool(s > t), photo_alarms=int(sum(p > t for p in ps)),
                           photo_alarm_rate=float(np.mean([p > t for p in ps]))))
    s = np.asarray(scores, float)
    pfa = _rate(int((s > t).sum()), len(s))
    s2 = "met" if pfa["rate"] <= S2_PHOTO_FA else "not met"
    return {"v3_S2_photo_false_alarm_le_0.15": f"{s2} (not a gate here; photo-level, photos treated as independent)",
            **dict(threshold=t, per_block=blocks, per_day="NOT POSSIBLE: no EXIF, no timestamp in file names; block-to-day mapping unknown",
                block_false_alarm=_rate(sum(b["block_alarm"] for b in blocks), len(blocks)),
                photo_false_alarm=pfa)}


# ---------------------------------------------------------------- hashes
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


REQUIRED_HASHED = ("PROTOCOL.md", "code/poc_score.py", "code/poc_lib.py", "code/poc_bank.py", "code/tests/test_poc.py",
                   "requirements.lock", "02-code/v3lib.py",
                   "01-data/manifests/split.csv", "01-data/manifests/leakflags.csv",
                   "03-results/locked-run-1/result.json", "03-results/baseline-v22-run-2/result.json",
                   "WEIGHTS:resnet50.a1_in1k")


def locked_run_guard(poc_root, outdir, crash_rerun_of=None):
    """One locked run only (M1). Refuse if outdir exists or any locked-run-* folder exists under poc_root, except a
    declared crash rerun: crash_rerun_of names an existing locked-run-* folder that has no result.json.
    Returns None when allowed, else the refusal message."""
    poc_root, outdir = pathlib.Path(poc_root), pathlib.Path(outdir)
    if outdir.exists():
        return f"REFUSED: {outdir} already exists (one run per folder; see PROTOCOL section 9)"
    existing = sorted(p for p in poc_root.glob("locked-run-*") if p.is_dir())
    if not existing:
        if crash_rerun_of:
            return "REFUSED: --crash-rerun-of given but no locked-run-* folder exists"
        return None
    if not crash_rerun_of:
        return f"REFUSED: locked-run folder(s) already exist: {[p.name for p in existing]}; only a declared crash rerun is allowed"
    crashed = poc_root / crash_rerun_of
    if crashed not in existing:
        return f"REFUSED: --crash-rerun-of {crash_rerun_of} is not an existing locked-run-* folder"
    if (crashed / "result.json").exists():
        return f"REFUSED: {crash_rerun_of} has result.json, so it is the run, not a crash"
    if len(existing) > 1:
        return f"REFUSED: more than one locked-run folder exists: {[p.name for p in existing]}"
    return None


def check_hash_file(hash_file, poc_root, v3root, weight_path):
    """Hash file lines: '<sha256>  <name>'. <name> is relative to 07-proof-of-concept (PROTOCOL.md, code/...), or to
    15-mold-v3 (01-data/...), or 'WEIGHTS:resnet50.a1_in1k' (checked against the weight file actually loaded).
    Raises on any missing required entry or mismatch."""
    entries = {}
    for ln in open(hash_file):
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        h, name = ln.split(None, 1)
        entries[name.strip()] = h.lower()
    missing = [n for n in REQUIRED_HASHED if n not in entries]
    if missing:
        raise RuntimeError(f"hash file lacks required entries: {missing}")
    for name, h in entries.items():
        if name.startswith("WEIGHTS:"):
            actual = sha256_file(weight_path)
        else:
            p = pathlib.Path(poc_root) / name
            if not p.exists():
                p = pathlib.Path(v3root) / name
            actual = sha256_file(p)
        if actual != h:
            raise RuntimeError(f"hash mismatch for {name}: file {actual} != frozen {h}")
    return entries
