#!/usr/bin/env python
"""Train ONE frozen model per variant on TRAIN only; threshold from VAL (never in-sample, PASS-CRITERIA 10-C1).
usage: final_train.py {A|B} CAND   -> 03-results/models/{A|B}/ (config.json, clf.pkl|net.pt, val-scores.csv)
A = D-ZEN + D-HF + D-M18K ; B = A + D-MEND. TEST rows are never loaded here."""
import sys, json, pickle, csv, numpy as np, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import v3lib as L, v3model

def threshold_for(rows, s, fa=0.05):
    cs = L.cluster_scores(rows, s); h = sorted([c[2] for c in cs if c[1] == 0], reverse=True)
    allowed = int(np.floor(fa * len(h))); return float(h[min(allowed, len(h) - 1)]), len(h)   # alarm if score > t

if __name__ == "__main__":
    import torch, torch.nn as nn, torch.nn.functional as Fn
    var, name = sys.argv[1], sys.argv[2]; dev = "cuda"
    ds = {"D-ZEN", "D-HF", "D-M18K"} | ({"D-MEND"} if var == "B" else set())
    tr = L.load_pool(ds, {"TRAIN"}); va = L.load_pool(ds, {"VAL"}); assert all(r["split"] != "TEST" for r in tr + va)
    itr = L.load_images(tr, f"train{var}"); iva = L.load_images(va, f"val{var}")
    out = L.RES / "models" / var; out.mkdir(parents=True, exist_ok=True); y = np.array([r["y"] for r in tr]); t0 = time.time()
    body, enc, dim = L.build(name, dev)
    if name in L.FROZEN:
        from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler
        body.eval()
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            F = np.concatenate([enc(L.to_tensor(itr[i:i + 64], dev)[0]).float().cpu().numpy() for i in range(0, len(itr), 64)])
        sc = StandardScaler().fit(F); clf = LogisticRegression(max_iter=3000, C=0.5, class_weight="balanced").fit(sc.transform(F), y)
        pickle.dump((sc, clf), open(out / "clf.pkl", "wb"))
    else:
        ep, lrb, lrh = L.FT[name]; torch.manual_seed(L.SEED); gen = torch.Generator(device=dev); gen.manual_seed(L.SEED)
        head = nn.Linear(dim, len(L.CLASSES)).to(dev)
        if name == "C7":
            for p in body.parameters(): p.requires_grad = False
            mods = list(body.encoder.layer[-4:]) + [body.layernorm]
            for m in mods:
                for p in m.parameters(): p.requires_grad = True
            params = [p for m in mods for p in m.parameters()]
        else: params = list(body.parameters())
        opt = torch.optim.AdamW([{"params": params, "lr": lrb}, {"params": head.parameters(), "lr": lrh}], weight_decay=0.05)
        bs = 32; steps = ep * (len(tr) // bs); sched = torch.optim.lr_scheduler.OneCycleLR(opt, [lrb, lrh], total_steps=steps, pct_start=0.1)
        cw = 1.0 / np.maximum(np.bincount(y, minlength=len(L.CLASSES)), 1); sw = cw[y]; sw /= sw.sum()
        rng = np.random.default_rng(L.SEED); yt = torch.tensor(y, device=dev)
        for e in range(ep):
            body.train(); head.train(); idx = rng.choice(len(tr), size=(len(tr) // bs) * bs, p=sw)
            for b in range(len(idx) // bs):
                bi = np.sort(idx[b * bs:(b + 1) * bs]); x = L.gpu_augment(L.to_tensor(itr[bi], dev)[0], gen)
                with torch.autocast("cuda", dtype=torch.bfloat16): lo = head(enc(x))
                loss = Fn.cross_entropy(lo.float(), yt[bi], label_smoothing=0.05)
                opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step()
        torch.save({"body": body.state_dict(), "head": head.state_dict()}, out / "net.pt")
    cfg = {"candidate": name, "variant": var, "datasets": sorted(ds), "train_n": len(tr), "seconds": round(time.time() - t0), "classes": L.CLASSES}
    json.dump(cfg, open(out / "config.json", "w"), indent=1)
    P = v3model.predict_probs(out, iva, dev); s = 1 - P[:, 0]
    thr_ds = "D-MEND" if var == "B" else "D-ZEN"; sel = [r["dataset"] == thr_ds for r in va]
    rr = [r for r, m in zip(va, sel) if m]; t, nh = threshold_for(rr, s[np.array(sel)])
    cfg.update({"threshold": t, "threshold_dataset": thr_ds + " VAL", "val_healthy_clusters": nh, "rule": "alarm if cluster-mean score > t; t = (floor(0.05*n)+1)-th largest healthy VAL cluster score"}); json.dump(cfg, open(out / "config.json", "w"), indent=1)
    with open(out / "val-scores.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["path", "dataset", "cluster_key", "cls", "score"] + [f"p_{c}" for c in L.CLASSES])
        for r, p, sc_ in zip(va, P, s): w.writerow([r["path"], r["dataset"], r["cluster_key"], r["cls"], f"{sc_:.5f}"] + [f"{v:.5f}" for v in p])
    print(json.dumps(cfg, indent=1))
