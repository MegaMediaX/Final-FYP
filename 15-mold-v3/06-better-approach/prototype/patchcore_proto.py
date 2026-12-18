import sys, os, csv, time, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np, torch, torch.nn.functional as F, timm
from PIL import Image
from sklearn.metrics import roc_auc_score

ROOT = "/home/marven/Documents/Final-FYP/15-mold-v3/01-data"
IMG = 256; FRAC = 0.10; PROJ = 128; DIM = 512
dev = "cuda"
rows = [r for r in csv.DictReader(open(f"{ROOT}/manifests/split.csv")) if r["split"] in ("TRAIN", "VAL")]
assert all(r["split"] in ("TRAIN", "VAL") for r in rows)  # TEST rows never retained
def sel(ds, split, healthy=None):
    return [r for r in rows if r["dataset"] == ds and r["split"] == split and (healthy is None or (r["cls"] == "healthy") == healthy)]

model = timm.create_model("resnet50.a1_in1k", pretrained=True, features_only=True, out_indices=(2, 3)).to(dev).eval().half()
cfg = model.pretrained_cfg; mean = torch.tensor(cfg["mean"]).view(1,3,1,1).to(dev); std = torch.tensor(cfg["std"]).view(1,3,1,1).to(dev)
times = []
@torch.no_grad()
def feat(r):
    assert r["split"] in ("TRAIN", "VAL")
    im = Image.open(f"{ROOT}/raw/{r['path']}").convert("RGB").resize((IMG, IMG), Image.BICUBIC)
    x = torch.from_numpy(np.asarray(im).copy()).permute(2,0,1)[None].to(dev).float() / 255
    torch.cuda.synchronize(); t = time.time()
    x = ((x - mean) / std).half()
    f2, f3 = model(x)
    f2 = F.avg_pool2d(f2, 3, 1, 1); f3 = F.avg_pool2d(f3, 3, 1, 1)
    f3 = F.interpolate(f3, size=f2.shape[-2:], mode="bilinear", align_corners=False)
    f = torch.cat([f2, f3], 1).float()  # 1,1536,32,32
    f = f.flatten(2).transpose(1, 2)[0]  # P,1536
    f = F.adaptive_avg_pool1d(f[None], DIM)[0]
    torch.cuda.synchronize(); times.append(time.time() - t)
    return f.half().cpu()

cache = {}
def feats(rs):
    out = []
    for r in rs:
        k = r["path"]
        if k not in cache: cache[k] = feat(r)
        out.append(cache[k])
    return out

def greedy(X, n, seed):
    g = torch.Generator(device=dev).manual_seed(seed)
    P = torch.randn(X.shape[1], PROJ, device=dev, generator=g) / PROJ ** 0.5
    Z = X @ P
    idx = [int(torch.randint(len(X), (1,), device=dev, generator=g))]
    d = torch.cdist(Z, Z[idx[0]][None])[:, 0]
    for _ in range(n - 1):
        i = int(d.argmax()); idx.append(i)
        d = torch.minimum(d, torch.cdist(Z, Z[i][None])[:, 0])
    return X[idx]

def build_bank(fl, mode, seed):
    X = torch.cat(fl).to(dev).float()
    n = max(1, int(len(X) * FRAC))
    if mode == "greedy": return greedy(X, n, seed)
    g = torch.Generator().manual_seed(seed)
    return X[torch.randperm(len(X), generator=g)[:n].to(dev)]

@torch.no_grad()
def score(bank, f):
    q = f.to(dev).float()
    d = torch.cat([torch.cdist(q[i:i+512], bank).min(1).values for i in range(0, len(q), 512)])
    return float(d.max())

def auc_ci(scores, labels, keys, B=2000, seed=20261218):
    keys = np.array(keys); scores = np.array(scores); labels = np.array(labels)
    uk = sorted(set(keys)); ks = np.array([[ (keys==k).any() for k in uk]]) 
    cs = np.array([scores[keys==k].mean() for k in uk]); cl = np.array([labels[keys==k].max() for k in uk])
    ph = roc_auc_score(labels, scores); ca = roc_auc_score(cl, cs)
    rng = np.random.default_rng(seed); vals = []
    for _ in range(B):
        i = rng.integers(0, len(uk), len(uk))
        if cl[i].min() == cl[i].max(): continue
        vals.append(roc_auc_score(cl[i], cs[i]))
    return dict(photo_auc=ph, cluster_auc=ca, lo=float(np.percentile(vals, 2.5)), hi=float(np.percentile(vals, 97.5)), n_clusters=len(uk), n_photos=len(labels), n_pos=int(cl.sum()), n_neg=int(len(cl)-cl.sum()))

def evaluate(bank, val):
    fl = feats(val)
    s = [score(bank, f) for f in fl]
    return auc_ci(s, [int(r["cls"] != "healthy") for r in val], [r["cluster_key"] for r in val]), s

res = []
def run(name, tr_ds, va_ds, sizes=(20, 50, None), modes=("greedy", "random"), nseeds=3):
    trh = sel(tr_ds, "TRAIN", True); val = sel(va_ds, "VAL")
    assert all(r["split"] == "TRAIN" and r["cls"] == "healthy" for r in trh) and all(r["split"] == "VAL" for r in val)
    for n in sizes:
        for mode in modes:
            seeds = range(nseeds) if n else range(1)
            for sd in seeds:
                rng = random.Random(sd); sub = trh if n is None else rng.sample(trh, n)
                t0 = time.time(); bank = build_bank(feats(sub), mode, sd); bt = time.time() - t0
                r, _ = evaluate(bank, val)
                r.update(exp=name, n_train=len(sub), mode=mode, seed=sd, bank_patches=len(bank), build_s=bt)
                res.append(r); print(json.dumps(r), flush=True)
                del bank
run("1_MEND->MEND", "D-MEND", "D-MEND")
run("2_ZEN->ZEN", "D-ZEN", "D-ZEN")
run("3_ZEN->MEND(neg ctrl)", "D-ZEN", "D-MEND", sizes=(None,))
run("3b_MEND->ZEN(neg ctrl)", "D-MEND", "D-ZEN", sizes=(None,))
meta = dict(img=IMG, backbone="resnet50.a1_in1k", layers="layer2+layer3 (3x3 avgpool, concat 1536 -> 512 via adaptive pool)", coreset_frac=FRAC,
            ms_per_img_fwd=1000*float(np.mean(times)), gpu_peak_mb=torch.cuda.max_memory_allocated()/2**20)
json.dump(dict(meta=meta, results=res), open("results.json", "w"), indent=1)
print(meta)
