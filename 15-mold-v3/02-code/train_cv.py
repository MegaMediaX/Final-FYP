#!/usr/bin/env python
"""Selection CV for one candidate (CANDIDATES.md, DEVIATIONS.md item 4). Reads TRAIN+VAL rows of D-ZEN, D-HF, D-M18K ONLY.
usage: train_cv.py C1  -> 03-results/cv/C1/{oof.csv,metrics.json}"""
import sys, json, time, numpy as np, pathlib, csv
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import v3lib as L

def feats(name, imgs, device):
    import torch
    body, enc, dim = L.build(name, device); body.eval(); out = []
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for i in range(0, len(imgs), 64):
            x, _, _ = L.to_tensor(imgs[i:i + 64], device); out.append(enc(x).float().cpu().numpy())
    return np.concatenate(out)

def run_frozen(name, rows, imgs, folds, device):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    F = feats(name, imgs, device); y = np.array([r["y"] for r in rows]); P = np.zeros((len(rows), len(L.CLASSES)))
    for k in range(5):
        tr, te = folds != k, folds == k
        sc = StandardScaler().fit(F[tr]); clf = LogisticRegression(max_iter=3000, C=0.5, class_weight="balanced").fit(sc.transform(F[tr]), y[tr])
        P[np.ix_(te, clf.classes_)] = clf.predict_proba(sc.transform(F[te]))
    return P

def run_ft(name, rows, imgs, folds, device):
    import torch, torch.nn as nn, torch.nn.functional as Fn
    ep, lrb, lrh = L.FT[name]; y = np.array([r["y"] for r in rows]); P = np.zeros((len(rows), len(L.CLASSES)))
    for k in range(5):
        torch.manual_seed(L.SEED + k); gen = torch.Generator(device=device); gen.manual_seed(L.SEED + k)
        tr = np.where(folds != k)[0]; te = np.where(folds == k)[0]
        body, enc, dim = L.build(name, device); head = nn.Linear(dim, len(L.CLASSES)).to(device)
        if name == "C7":
            for p in body.parameters(): p.requires_grad = False
            train_mods = list(body.encoder.layer[-4:]) + [body.layernorm]
            for m in train_mods:
                for p in m.parameters(): p.requires_grad = True
            params = [p for m in train_mods for p in m.parameters()]
        else:
            params = [p for p in body.parameters()]
        opt = torch.optim.AdamW([{"params": params, "lr": lrb}, {"params": head.parameters(), "lr": lrh}], weight_decay=0.05)
        bs = 32; steps = ep * (len(tr) // bs); sched = torch.optim.lr_scheduler.OneCycleLR(opt, [lrb, lrh], total_steps=steps, pct_start=0.1)
        cw = np.bincount(y[tr], minlength=len(L.CLASSES)).astype(float); cw = 1.0 / np.maximum(cw, 1); sw = cw[y[tr]]; sw /= sw.sum()
        rng = np.random.default_rng(L.SEED + k); yt = torch.tensor(y, device=device); t0 = time.time()
        for e in range(ep):
            body.train(); head.train()
            idx = rng.choice(tr, size=(len(tr) // bs) * bs, p=sw)
            for b in range(len(idx) // bs):
                bi = idx[b * bs:(b + 1) * bs]; x, _, _ = L.to_tensor(imgs[np.sort(bi)], device); yb = yt[np.sort(bi)]
                x = L.gpu_augment(x, gen)
                with torch.autocast("cuda", dtype=torch.bfloat16): lo = head(enc(x))
                loss = Fn.cross_entropy(lo.float(), yb, label_smoothing=0.05)
                opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step()
        body.eval(); head.eval(); out = []
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            for i in range(0, len(te), 64):
                x, _, _ = L.to_tensor(imgs[te[i:i + 64]], device); out.append(Fn.softmax(head(enc(x)).float(), 1).cpu().numpy())
        P[te] = np.concatenate(out); print(f"{name} fold {k} done {time.time()-t0:.0f}s", flush=True)
        del body, head, opt; torch.cuda.empty_cache()
    return P

def metrics(rows, P):
    s = 1 - P[:, 0]; out = {}
    def block(sel, tag):
        rr = [r for r, m in zip(rows, sel) if m]; ss = s[np.array(sel)]
        cs = L.cluster_scores(rr, ss); pt, lo, hi = L.boot_auc(cs, B=1000)
        out[tag] = {"clusters": len(cs), "pos": sum(c[1] for c in cs), "auc": pt, "lo": lo, "hi": hi}
    block([True] * len(rows), "pooled")
    for ds in ["D-ZEN", "D-HF"]: block([r["dataset"] == ds for r in rows], ds)
    zen = [i for i, r in enumerate(rows) if r["dataset"] == "D-ZEN"]
    pred = P[zen].argmax(1); y = np.array([rows[i]["y"] for i in zen])
    out["zen_macro_recall_4disease"] = float(np.mean([(pred[y == c] == c).mean() for c in (1, 2, 3, 4)]))
    out["zen_acc"] = float((pred == y).mean())
    return out

if __name__ == "__main__":
    import torch
    name = sys.argv[1]; dev = "cuda"
    rows = L.load_pool({"D-ZEN", "D-HF", "D-M18K"}, {"TRAIN", "VAL"})
    imgs = L.load_images(rows, "poolA"); folds = np.array([L.fold_of(r["cluster_key"]) for r in rows])
    t0 = time.time(); P = (run_frozen if name in L.FROZEN else run_ft)(name, rows, imgs, folds, dev)
    m = metrics(rows, P); m["candidate"] = name; m["seconds"] = round(time.time() - t0); m["weights"] = L.weight_hash(name)
    d = L.RES / "cv" / name; d.mkdir(parents=True, exist_ok=True)
    with open(d / "oof.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["path", "dataset", "cluster_key", "cls", "fold"] + [f"p_{c}" for c in L.CLASSES])
        for r, p, fo in zip(rows, P, folds): w.writerow([r["path"], r["dataset"], r["cluster_key"], r["cls"], fo] + [f"{v:.5f}" for v in p])
    json.dump(m, open(d / "metrics.json", "w"), indent=1); print(json.dumps({k: v for k, v in m.items() if k != "weights"}, indent=1))
