#!/usr/bin/env python
"""10-H1 leak check. Generic frozen ImageNet embedding (timm resnet50.a1_in1k, no mushroom data, no labels, no v3 model),
TRAIN and TEST photos only. Writes manifests/leakflags.csv and the LEAK-CHECK section of FLOW.md. Run with -I."""
import csv, hashlib, os, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = ROOT / "01-data" / "raw"
MAN = ROOT / "01-data" / "manifests"
MARK = "<!-- LEAK-CHECK -->"


def main(man=MAN, model_name="resnet50.a1_in1k", threads=8):
    import numpy as np, torch, timm
    from PIL import Image
    from huggingface_hub import hf_hub_download
    torch.set_num_threads(threads)
    rows = [r for r in csv.DictReader(open(man / "split.csv")) if r["split"] in ("TRAIN", "TEST")]
    wpath = hf_hub_download(repo_id=f"timm/{model_name}", filename="model.safetensors")
    h = hashlib.sha256(open(wpath, "rb").read()).hexdigest()
    m = timm.create_model(model_name, pretrained=True, num_classes=0).eval()
    cfg = m.pretrained_cfg
    mean = np.array(cfg["mean"], np.float32); std = np.array(cfg["std"], np.float32)

    def load(p):
        with Image.open(RAW / p) as im:
            a = np.asarray(im.convert("RGB").resize((224, 224), Image.BILINEAR), np.float32) / 255.0
        return ((a - mean) / std).transpose(2, 0, 1)

    feats = []
    with torch.no_grad():
        for i in range(0, len(rows), 32):
            x = torch.from_numpy(np.stack([load(r["path"]) for r in rows[i:i + 32]]))
            f = m(x)
            feats.append(torch.nn.functional.normalize(f, dim=1).numpy())
    F = np.concatenate(feats).astype(np.float32)
    ds = np.array([r["dataset"] for r in rows]); sp = np.array([r["split"] for r in rows])
    key = np.array([r["dataset"] + "|" + r["cluster_key"] for r in rows])
    out, summary = [], []
    allin = defaultdict(float)
    for d in sorted(set(ds)):
        tr = np.where((ds == d) & (sp == "TRAIN"))[0]; te = np.where((ds == d) & (sp == "TEST"))[0]
        if len(tr) == 0:
            summary.append((d, None, None, None, len(te), 0)); continue
        S = F[tr] @ F[tr].T
        other = key[tr][:, None] != key[tr][None, :]
        S_other = np.where(other, S, -1.0)
        nn_other = S_other.max(1)                       # per TRAIN photo: nearest TRAIN photo of another cluster
        valid = nn_other > -1.0
        thr = float(np.percentile(nn_other[valid], 99)) if valid.any() else float("nan")
        thr_literal = float(np.percentile(S[other], 99)) if other.any() else float("nan")
        St = F[te] @ F[tr].T if len(te) else np.zeros((0, len(tr)))
        nn = St.max(1) if len(te) else np.zeros(0)
        arg = St.argmax(1) if len(te) else np.zeros(0, int)
        for k, i in enumerate(te):
            out.append([rows[i]["dataset"], rows[i]["path"], rows[i]["cls"], rows[i]["cluster_key"], f"{nn[k]:.5f}",
                        rows[tr[arg[k]]]["path"], f"{thr:.5f}", str(bool(nn[k] > thr))])
        summary.append((d, thr, thr_literal, float((nn > thr_literal).mean()) if len(te) else 0.0, len(te), int((nn > thr).sum())))
    with open(man / "leakflags.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "path", "cls", "cluster_key", "nearest_train_sim", "nearest_train_path", "threshold", "flagged"])
        w.writerows(out)
    # flagged clusters per dataset/class and TEST clusters left after removing them
    cl = defaultdict(lambda: [set(), set()])
    for r in out:
        k = (r[0], r[2]); cl[k][0].add(r[3])
        if r[7] == "True":
            cl[k][1].add(r[3])
    L = [MARK, "", "## Leak check (10-H1 last sentence)", "",
         f"Embedding: timm `{model_name}` ImageNet weights (generic, no mushroom data), file `{wpath}`, sha256 `{h}`; 224x224 resize, L2-normalised 2048-d pooled features, no labels used; TRAIN and TEST photos only.",
         "Threshold per dataset: 99th percentile, over TRAIN photos, of the similarity to the nearest TRAIN photo of a DIFFERENT cluster (same-cluster pairs excluded). "
         "This compares nearest-neighbour with nearest-neighbour; the literal 99th percentile of all cross-cluster pairs is reported too but is far lower than any nearest-of-n similarity, so it would flag nearly every TEST photo. "
         "A TEST photo is compared with TRAIN photos of its own dataset (cross-dataset duplicates were already removed).", "",
         "| dataset | threshold (nn-other-cluster p99) | literal all-pairs p99 | TEST photos | flagged | share above literal p99 |", "|---|---|---|---|---|---|"]
    for d, thr, lit, share, nte, nfl in summary:
        L.append(f"| {d} | {thr if thr is None else f'{thr:.4f}'} | {lit if lit is None else f'{lit:.4f}'} | {nte} | {nfl} | {share if share is None else f'{share:.2f}'} |")
    L += ["", "| dataset | class | TEST clusters | flagged clusters (any photo flagged) | TEST clusters after de-leak |", "|---|---|---|---|---|"]
    for (d, c), (allc, fl) in sorted(cl.items()):
        L.append(f"| {d} | {c} | {len(allc)} | {len(fl)} | {len(allc) - len(fl)} |")
    fp = man / "FLOW.md"
    old = fp.read_text() if fp.exists() else ""
    fp.write_text((old.split(MARK)[0].rstrip() + "\n\n" if old else "") + "\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else MAN)
