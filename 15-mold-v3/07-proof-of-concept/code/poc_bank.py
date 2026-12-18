"""PatchCore-style healthy-only detector, identical in method to 06-better-approach/prototype/patchcore_proto.py.
Backbone resnet50.a1_in1k, layers 2+3 (3x3 avg-pool, layer3 upsampled, concat 1536 -> 512 by adaptive pooling),
256x256 whole-image resize, 10% greedy k-center coreset (128-d random projection), image score = max over patches of
nearest-neighbour L2 distance. Bank functions are device-agnostic (tests run on CPU)."""
import os
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np, torch, torch.nn.functional as F

IMG = 256; FRAC = 0.10; PROJ = 128; DIM = 512
BACKBONE = "resnet50.a1_in1k"


def greedy(X, n, seed, dev):
    """Greedy k-center on a random projection. X: (P, D) float tensor on dev. Returns X[idx]."""
    g = torch.Generator(device=dev).manual_seed(seed)
    P = torch.randn(X.shape[1], PROJ, device=dev, generator=g) / PROJ ** 0.5
    Z = X @ P
    idx = [int(torch.randint(len(X), (1,), device=dev, generator=g))]
    d = torch.cdist(Z, Z[idx[0]][None])[:, 0]
    for _ in range(n - 1):
        i = int(d.argmax()); idx.append(i)
        d = torch.minimum(d, torch.cdist(Z, Z[i][None])[:, 0])
    return X[idx]


def build_bank(feature_list, seed, dev, frac=FRAC):
    """feature_list: list of (P, D) tensors (one per healthy photo). Bank size = max(1, int(frac * total patches))."""
    X = torch.cat(feature_list).to(dev).float()
    n = max(1, int(len(X) * frac))
    return greedy(X, n, seed, dev)


@torch.no_grad()
def score_features(bank, f, dev):
    """Image score = max over patches of NN distance to the bank."""
    q = f.to(dev).float()
    d = torch.cat([torch.cdist(q[i:i + 512], bank).min(1).values for i in range(0, len(q), 512)])
    return float(d.max())


class Extractor:
    """Loads the frozen backbone once and returns (1024, 512) half patch features per image path."""
    def __init__(self, dev="cuda"):
        import timm
        self.dev = dev
        self.model = timm.create_model(BACKBONE, pretrained=True, features_only=True, out_indices=(2, 3)).to(dev).eval().half()
        cfg = self.model.pretrained_cfg
        self.mean = torch.tensor(cfg["mean"]).view(1, 3, 1, 1).to(dev)
        self.std = torch.tensor(cfg["std"]).view(1, 3, 1, 1).to(dev)

    @staticmethod
    def weight_path():
        from huggingface_hub import hf_hub_download
        return hf_hub_download("timm/" + BACKBONE, "model.safetensors")

    @torch.no_grad()
    def __call__(self, path):
        from PIL import Image
        im = Image.open(path).convert("RGB").resize((IMG, IMG), Image.BICUBIC)
        x = torch.from_numpy(np.asarray(im).copy()).permute(2, 0, 1)[None].to(self.dev).float() / 255
        x = ((x - self.mean) / self.std).half()
        f2, f3 = self.model(x)
        f2 = F.avg_pool2d(f2, 3, 1, 1); f3 = F.avg_pool2d(f3, 3, 1, 1)
        f3 = F.interpolate(f3, size=f2.shape[-2:], mode="bilinear", align_corners=False)
        f = torch.cat([f2, f3], 1).float().flatten(2).transpose(1, 2)[0]
        f = F.adaptive_avg_pool1d(f[None], DIM)[0]
        return f.half().cpu()
