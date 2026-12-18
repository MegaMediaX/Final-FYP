"""Shared code for v3: data, models, GPU augmentation, cluster-level statistics. No test labels are read here
except through load_pool(split=...) which callers must restrict (train_cv.py reads TRAIN/VAL only)."""
import csv, hashlib, math, os, pathlib, random
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "01-data" / "raw"
MAN = ROOT / "01-data" / "manifests"
RES = ROOT / "03-results"
SEED = 20261218
CLASSES = ["healthy", "bb", "cw", "db", "wb", "mold"]
CIDX = {c: i for i, c in enumerate(CLASSES)}
SIZE = 224

def load_pool(datasets, splits):
    """Rows of split.csv for given datasets and splits. TEST must never be requested outside score_locked.py."""
    rows = [r for r in csv.DictReader(open(MAN / "split.csv")) if r["dataset"] in datasets and r["split"] in splits]
    for r in rows:
        r["y"] = CIDX[r["cls"]]
        r["pos"] = int(r["cls"] != "healthy")
    return rows

def load_images(rows, tag):
    cache = RES / "cache" / f"{tag}.npy"
    key = hashlib.sha256("\n".join(r["path"] for r in rows).encode()).hexdigest()[:12]
    cache = RES / "cache" / f"{tag}-{key}.npy"
    if cache.exists():
        return np.load(cache)
    cache.parent.mkdir(parents=True, exist_ok=True)
    arr = np.empty((len(rows), SIZE, SIZE, 3), np.uint8)
    for i, r in enumerate(rows):
        with Image.open(RAW / r["path"]) as im:
            arr[i] = np.asarray(im.convert("RGB").resize((SIZE, SIZE), Image.BICUBIC))
    np.save(cache, arr)
    return arr

def fold_of(cluster_key, k=5):
    return int(hashlib.sha256(("v3-cv:" + cluster_key).encode()).hexdigest(), 16) % k

MEAN = np.array([0.485, 0.456, 0.406], np.float32); STD = np.array([0.229, 0.224, 0.225], np.float32)

def to_tensor(batch_u8, device):
    import torch
    x = torch.from_numpy(batch_u8).to(device).permute(0, 3, 1, 2).float() / 255.0
    m = torch.tensor(MEAN, device=device).view(1, 3, 1, 1); s = torch.tensor(STD, device=device).view(1, 3, 1, 1)
    return (x - m) / s, m, s

def gpu_augment(x, gen):
    """x normalised (B,3,H,W). random resized crop (side 0.77-1.0), flip, rotation +-10 deg, brightness/contrast 0.2."""
    import torch, torch.nn.functional as F
    B = x.shape[0]; dev = x.device
    sc = torch.empty(B, device=dev).uniform_(0.77, 1.0, generator=gen)
    ang = torch.empty(B, device=dev).uniform_(-10, 10, generator=gen) * math.pi / 180
    flip = (torch.rand(B, device=dev, generator=gen) < 0.5).float() * 2 - 1
    tx = (1 - sc) * (torch.rand(B, device=dev, generator=gen) * 2 - 1); ty = (1 - sc) * (torch.rand(B, device=dev, generator=gen) * 2 - 1)
    cos, sin = torch.cos(ang) * sc, torch.sin(ang) * sc
    theta = torch.stack([torch.stack([cos * flip, -sin, tx], 1), torch.stack([sin * flip, cos, ty], 1)], 1)
    grid = F.affine_grid(theta, x.shape, align_corners=False)
    x = F.grid_sample(x, grid, padding_mode="reflection", align_corners=False)
    br = torch.empty(B, 1, 1, 1, device=dev).uniform_(-0.2, 0.2, generator=gen) / 0.226
    ct = torch.empty(B, 1, 1, 1, device=dev).uniform_(0.8, 1.2, generator=gen)
    mu = x.mean((1, 2, 3), keepdim=True)
    return (x - mu) * ct + mu + br

# ---- backbones --------------------------------------------------------------
SPEC = {  # name: (kind, source)
    "C1": ("dino", "facebook/dinov2-small"), "C2": ("dino", "facebook/dinov2-base"),
    "C3": ("timm", "convnext_tiny.fb_in22k_ft_in1k"), "C4": ("timm", "convnext_tiny.fb_in22k_ft_in1k"),
    "C5": ("timm", "efficientnet_b0.ra_in1k"), "C6": ("timm", "vit_small_patch16_224.augreg_in21k_ft_in1k"),
    "C7": ("dino", "facebook/dinov2-small"), "C8": ("timm", "resnet50.a1_in1k"),
}
FROZEN = {"C1", "C2", "C3"}
FT = {  # epochs, lr_backbone, lr_head
    "C4": (15, 1e-4, 1e-3), "C5": (20, 1e-4, 1e-3), "C6": (15, 5e-5, 1e-3), "C7": (10, 2e-5, 1e-3), "C8": (20, 1e-4, 1e-3)}

class DinoWrap:
    pass

def build(name, device):
    import torch, torch.nn as nn
    kind, src = SPEC[name]
    if kind == "timm":
        import timm
        m = timm.create_model(src, pretrained=True, num_classes=0)
        dim = m.num_features
        enc = lambda x: m(x)
        body = m
    else:
        from transformers import AutoModel
        body = AutoModel.from_pretrained(src)
        dim = body.config.hidden_size * 2
        def enc(x):
            h = body(pixel_values=x).last_hidden_state
            return torch.cat([h[:, 0], h[:, 1:].mean(1)], 1)
    body.to(device)
    return body, enc, dim

def weight_hash(name):
    """sha256 of the downloaded weight file(s) for a candidate, from the HF hub cache."""
    kind, src = SPEC[name]
    from huggingface_hub import snapshot_download
    repo = src if kind == "dino" else "timm/" + src
    d = pathlib.Path(snapshot_download(repo))
    out = []
    for f in sorted(d.rglob("*")):
        if f.suffix in (".safetensors", ".bin", ".pth", ".pt") and f.is_file():
            h = hashlib.sha256(f.resolve().read_bytes()).hexdigest(); out.append(f"{h}  {repo}/{f.name}")
    return out

# ---- statistics (cluster level) ----------------------------------------------
def auc_mw(pos, neg):
    pos = np.asarray(pos); neg = np.asarray(neg)
    if len(pos) == 0 or len(neg) == 0: return float("nan")
    allv = np.concatenate([pos, neg]); ranks = _rank(allv)
    return (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))

def _rank(a):
    order = a.argsort(kind="mergesort"); r = np.empty(len(a)); r[order] = np.arange(1, len(a) + 1)
    s = np.sort(a)
    # average ties
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and s[j + 1] == s[i]: j += 1
        if j > i: r[order[i:j + 1]] = (i + 1 + j + 1) / 2
        i = j + 1
    return r

def cluster_scores(rows, scores):
    """mean image score per (dataset, cluster); returns list of (key, pos, score). A cluster has one class by construction."""
    agg = {}
    for r, s in zip(rows, scores):
        k = (r["dataset"], r["cluster_key"]); a = agg.setdefault(k, [r["pos"], []]); a[1].append(float(s))
    return [(k, v[0], float(np.mean(v[1]))) for k, v in agg.items()]

def boot_auc(cs, B=4000, seed=SEED):
    rng = np.random.default_rng(seed)
    pos = np.array([c[2] for c in cs if c[1] == 1]); neg = np.array([c[2] for c in cs if c[1] == 0])
    pt = auc_mw(pos, neg)
    if len(pos) < 2 or len(neg) < 2: return pt, float("nan"), float("nan")
    v = [auc_mw(rng.choice(pos, len(pos)), rng.choice(neg, len(neg))) for _ in range(B)]
    return pt, float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))

def clopper(k, n, a=0.05):
    from scipy.stats import beta
    lo = 0.0 if k == 0 else beta.ppf(a / 2, k, n - k + 1); hi = 1.0 if k == n else beta.ppf(1 - a / 2, k + 1, n - k)
    return float(lo), float(hi)
