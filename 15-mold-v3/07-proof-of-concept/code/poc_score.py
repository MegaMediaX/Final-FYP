"""Proof-of-concept scorer. See ../PROTOCOL.md (the protocol governs; this file implements it).

  --dry-run  : TRAIN banks, VAL only (assertion: no TEST row is ever loaded). Threshold AND evaluation both use VAL,
               i.e. the threshold is in-sample; numbers are plumbing checks, not results.
  --locked   : TRAIN banks, thresholds from VAL, scoring of TEST, once. Refuses to start unless OUTDIR does not exist
               and every hash in the frozen hash file matches. Metrics are written only at the very end, so a crash
               leaves nothing to look at.
Run: .venv/bin/python -I code/poc_score.py --dry-run --outdir dryrun
"""
import argparse, csv, json, math, os, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import poc_lib as P

POC = HERE.parent
V3 = P.V3ROOT
RAW = V3 / "01-data" / "raw"
CURVE_NS = ("20", "50", "all")


def versions():
    import platform, torch, timm
    return dict(python=platform.python_version(), torch=torch.__version__, timm=timm.__version__,
                cuda=torch.version.cuda, gpu=(torch.cuda.get_device_name(0) if torch.cuda.is_available() else None))


def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): o = float(o)
    if isinstance(o, (np.integer,)): o = int(o)
    if isinstance(o, float) and not math.isfinite(o): return None
    return o


class Runner:
    def __init__(self, mode, outdir, log):
        self.mode, self.outdir, self.log = mode, outdir, log
        self.eval_split = "VAL" if mode == "dry" else "TEST"
        self.rows = P.load_rows(mode)
        P.assert_split_allowed(self.rows, mode)
        from poc_bank import Extractor
        import poc_bank as B
        self.B = B
        self.dev = "cuda"
        self.ex = Extractor(self.dev)
        self.cache = {}
        self.photo_rows = []
        self.leak = P.leak_clusters_from_csv(V3 / "01-data" / "manifests" / "leakflags.csv", mode) if mode == "locked" else set()

    def feats(self, rs):
        out = []
        for r in rs:
            assert r["split"] in P.ALLOWED[self.mode], f"split {r['split']} not allowed in {self.mode}"
            k = r["path"]
            if k not in self.cache:
                self.cache[k] = self.ex(RAW / k)
            out.append(self.cache[k])
        return out

    def score_rows(self, bank, rs):
        return [self.B.score_features(bank, f, self.dev) for f in self.feats(rs)]

    def evaluate_bank(self, bank, thr_rows, ev_rows, cfg, record=True):
        """thr_rows scored -> threshold; ev_rows scored -> metrics (all + deleaked). In dry mode the same rows."""
        s_thr = self.score_rows(bank, thr_rows)
        t, nh = P.threshold_for(P.L.cluster_scores(thr_rows, s_thr))
        s_ev = s_thr if ev_rows is thr_rows else self.score_rows(bank, ev_rows)
        m = P.metrics(ev_rows, s_ev, t)
        dr, ds = P.deleak(ev_rows, s_ev, self.leak)
        m_dl = P.metrics(dr, ds, t) if len(dr) else None
        m["n_val_healthy_clusters"] = nh
        if record:
            for r, s in zip(ev_rows, s_ev):
                self.photo_rows.append([*cfg, r["split"], r["path"], r["cluster_key"], r["cls"], f"{s:.6f}"])
        return dict(all=m, deleaked=m_dl, s_ev=s_ev, t=t)

    def run_domain(self, ds):
        trh = P.select(self.rows, ds, "TRAIN", True)
        val = P.select(self.rows, ds, "VAL")
        ev = val if self.mode == "dry" else P.select(self.rows, ds, "TEST")
        assert trh and val and ev and all(r["split"] == "TRAIN" and r["cls"] == "healthy" for r in trh)
        res = dict(n_train_healthy_photos=len(trh), configs={}, banks_all=None)
        for n in (20, 50, None):
            key = "all" if n is None else str(n)
            seeds = P.SUBSET_SEEDS if n else (0,)
            runs = []
            for sd in seeds:
                sub = P.sample_subset(trh, n, sd)
                if sub is None:
                    self.log(f"{ds} N={key}: SKIPPED, only {len(trh)} healthy TRAIN photos")
                    break
                t0 = time.time()
                bank = self.B.build_bank(self.feats(sub), sd, self.dev)
                r = self.evaluate_bank(bank, val, ev if ev is not val else val, (ds, key, sd))
                r.update(n_bank_photos=len(sub), bank_patches=len(bank), seconds=time.time() - t0, seed=sd)
                if n is None: res["banks_all"] = bank
                runs.append(r)
                self.log(f"{ds} N={key} seed={sd} bank_photos={len(sub)} patches={len(bank)} {r['seconds']:.1f}s")
            res["configs"][key] = runs
        return res

    def control(self, src, dst, banks):
        val = P.select(self.rows, dst, "VAL")
        ev = val if self.mode == "dry" else P.select(self.rows, dst, "TEST")
        r = self.evaluate_bank(banks[src], val, ev, (f"CONTROL_{src}_bank", f"on_{dst}", 0))
        self.log(f"control {src} bank -> {dst} done")
        return dict(all=r["all"], deleaked=r["deleaked"], threshold=r["t"])


def summarize(domains):
    out = {}
    for ds, res in domains.items():
        d = dict(n_train_healthy_photos=res["n_train_healthy_photos"], per_N={}, verdict={}, curve="n/a")
        for key, runs in res["configs"].items():
            if not runs:
                d["per_N"][key] = "SKIPPED (fewer healthy TRAIN photos than N)"; continue
            has_both = all(P.has_both_sides(r["all"]) for r in runs)
            ent = dict(seeds={r["seed"]: dict(all=r["all"], deleaked=r["deleaked"], n_bank_photos=r["n_bank_photos"],
                                              bank_patches=r["bank_patches"]) for r in runs})
            if has_both:
                ent["summary_all"] = P.summarize_seeds([r["all"] for r in runs])
                if all(P.has_both_sides(r["deleaked"]) for r in runs):
                    ent["summary_deleaked"] = P.summarize_seeds([r["deleaked"] for r in runs])
                else:
                    ent["summary_deleaked"] = P.DELEAK_EMPTY_SIDE
            d["per_N"][key] = ent
        full = res["configs"]["all"][0]
        v, why = P.gate_verdict(full["all"]); d["verdict"]["all"] = dict(verdict=v, failed_or_reason=why)
        if full["deleaked"] and not P.has_both_sides(full["deleaked"]):
            d["verdict"]["deleaked"] = dict(verdict=P.DELEAK_EMPTY_SIDE, failed_or_reason=["one side empty after de-leak"])
        elif full["deleaked"]:
            v2, why2 = P.gate_verdict(full["deleaked"]); d["verdict"]["deleaked"] = dict(verdict=v2, failed_or_reason=why2)
        if v in ("PASS", "FAIL"):
            d["curve"] = P.read_n_curve({k: [r["all"] for r in res["configs"][k]] for k in CURVE_NS if res["configs"].get(k)})
        out[ds] = d
    return out


def write_outputs(outdir, result, photo_rows):
    """result.json first (tmp + rename), then per-photo.csv: a folder without result.json holds no score file (M2)."""
    tmp = outdir / "result.json.tmp"
    tmp.write_text(json.dumps(clean(result), indent=1, allow_nan=False))
    os.replace(tmp, outdir / "result.json")
    with open(outdir / "per-photo.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["domain_or_control", "N", "seed", "split", "path", "cluster_key", "cls", "score"])
        w.writerows(photo_rows)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true"); g.add_argument("--locked", action="store_true")
    g.add_argument("--print-hashes", action="store_true", help="print sha256 lines for the lead to put in PRETRAIN-HASHES.txt")
    ap.add_argument("--outdir"); ap.add_argument("--crash-rerun-of", help="locked-run-* folder that crashed before writing result.json")
    ap.add_argument("--hashes", default=str(POC / "PRETRAIN-HASHES.txt"))
    a = ap.parse_args()
    if a.print_hashes:
        from poc_bank import Extractor
        for n in ("PROTOCOL.md", "code/poc_score.py", "code/poc_lib.py", "code/poc_bank.py", "code/tests/test_poc.py", "requirements.lock"):
            print(P.sha256_file(POC / n), "", n)
        for n in ("01-data/manifests/split.csv", "01-data/manifests/leakflags.csv", "02-code/v3lib.py",
                  "03-results/locked-run-1/result.json", "03-results/baseline-v22-run-2/result.json"):
            print(P.sha256_file(V3 / n), "", n)
        print(P.sha256_file(Extractor.weight_path()), "", "WEIGHTS:resnet50.a1_in1k")
        return
    if not (a.dry_run or a.locked) or not a.outdir:
        ap.error("need --dry-run or --locked, and --outdir")
    mode = "dry" if a.dry_run else "locked"
    outdir = pathlib.Path(a.outdir)
    if not outdir.is_absolute(): outdir = POC / outdir
    if mode == "locked":
        msg = P.locked_run_guard(POC, outdir, a.crash_rerun_of)
        if msg:
            sys.exit(msg)
        from poc_bank import Extractor
        P.check_hash_file(a.hashes, POC, V3, Extractor.weight_path())
        if "02-code/v3lib.py" not in {l.split(None, 1)[1].strip() for l in open(a.hashes) if l.strip() and not l.startswith("#")}:
            sys.exit("REFUSED: hash file must list 02-code/v3lib.py")
    outdir.mkdir(parents=True, exist_ok=(mode == "dry"))
    logf = open(outdir / "run.log", "w")
    def log(msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"; print(line, flush=True); logf.write(line + "\n"); logf.flush()
    if mode == "dry":
        log("DRY RUN: VAL ONLY. Threshold set on VAL and evaluated on VAL (in-sample). Not a result. No TEST row is loaded.")
    else:
        log("LOCKED RUN: hashes verified. Metrics are written only at the end.")
    t0 = time.time()
    R = Runner(mode, outdir, log)
    assert mode == "locked" or all(r["split"] != "TEST" for r in R.rows)
    domains = {ds: R.run_domain(ds) for ds in P.DOMAINS}
    banks = {ds: domains[ds]["banks_all"] for ds in ("D-ZEN", "D-MEND")}
    controls = {"ZEN_bank_on_MEND": R.control("D-ZEN", "D-MEND", banks), "MEND_bank_on_ZEN": R.control("D-MEND", "D-ZEN", banks)}
    m18k = {}
    for key, runs in domains["D-M18K"]["configs"].items():
        ev_rows = P.select(R.rows, "D-M18K", R.eval_split)
        m18k[key] = [dict(seed=r["seed"], **P.m18k_report(ev_rows, r["s_ev"], r["t"])) for r in runs]
    for d in domains.values(): d.pop("banks_all")
    summary = summarize(domains)
    result = dict(
        meta=dict(mode=mode, eval_split=R.eval_split, backbone=R.B.BACKBONE, img=R.B.IMG, coreset_frac=R.B.FRAC, seeds=list(P.SUBSET_SEEDS),
                  boot_B=P.BOOT_B, boot_seed=P.SEED_BOOT, gate=P.GATE, seconds=time.time() - t0,
                  warning=("DRY RUN: VAL only, in-sample threshold, not a result" if mode == "dry" else "LOCKED RUN"),
                  versions=versions(), weight_sha256=P.sha256_file(R.ex.weight_path())),
        domains=summary, controls=controls, m18k=m18k)
    if mode == "locked":
        cmp_ = {}
        l1 = json.load(open(V3 / "03-results" / "locked-run-1" / "result.json"))
        cmp_["v3_supervised_variantA_D-ZEN"] = l1["A"]["D-ZEN"]; cmp_["v3_supervised_variantB_D-MEND_seen_domain"] = l1["B"]["D-MEND"]
        cmp_["v22_baseline_run2"] = json.load(open(V3 / "03-results" / "baseline-v22-run-2" / "result.json"))
        cmp_["caveat"] = ("Reused verbatim, not rescored. v3 supervised models were trained with labelled mold/disease photos; "
                          "the healthy-only detector never saw a diseased or mold photo (D-ZEN: disease, D-MEND: mold).")
        result["comparison"] = cmp_
        result["cross_domain_context"] = dict(
            note="Not part of the in-domain comparison. Both rows are a bank or model built in another domain, scored on D-MEND TEST.",
            C1_healthy_only_ZEN_bank_on_MEND=controls["ZEN_bank_on_MEND"],
            v3_supervised_variantA_on_D_MEND=l1["A"]["D-MEND"])
    write_outputs(outdir, result, R.photo_rows)
    log(f"done in {time.time() - t0:.0f}s; wrote result.json, per-photo.csv, run.log")
    if mode == "dry":
        for ds, d in summary.items():
            for k, e in d["per_N"].items():
                if isinstance(e, dict) and "summary_all" in e:
                    s = e["summary_all"]; log(f"[VAL, in-sample thr] {ds} N={k}: AUC mean {s['auc']['mean']:.3f} [{s['auc']['min']:.3f},{s['auc']['max']:.3f}] "
                                              f"recall {s['recall']['mean']:.2f} FA {s['false_alarm']['mean']:.2f}")
            log(f"[VAL] {ds} verdict(all)={d['verdict']['all']['verdict']} curve={d['curve']}")
        for k, c in controls.items():
            log(f"[VAL] control {k}: AUC {c['all']['auc']:.3f} ({c['all']['auc_lo']:.3f}-{c['all']['auc_hi']:.3f})")
        for key, lst in m18k.items():
            r = lst[0]; log(f"[VAL] M18K N={key} seed0: block FA {r['block_false_alarm']['k']}/{r['block_false_alarm']['n']}, photo FA {r['photo_false_alarm']['k']}/{r['photo_false_alarm']['n']}")


if __name__ == "__main__":
    main()
