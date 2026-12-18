"""Save / load / predict for a frozen v3 model directory (config.json + clf.pkl or net.pt)."""
import json, pickle, numpy as np, pathlib
import v3lib as L

def predict_probs(mdir, imgs, device="cuda"):
    import torch, torch.nn as nn, torch.nn.functional as Fn
    mdir = pathlib.Path(mdir); cfg = json.load(open(mdir / "config.json")); name = cfg["candidate"]
    body, enc, dim = L.build(name, device); body.eval(); out = []
    if name in L.FROZEN:
        sc, clf = pickle.load(open(mdir / "clf.pkl", "rb"))
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            F = np.concatenate([enc(L.to_tensor(imgs[i:i + 64], device)[0]).float().cpu().numpy() for i in range(0, len(imgs), 64)])
        P = np.zeros((len(imgs), len(L.CLASSES))); P[:, clf.classes_] = clf.predict_proba(sc.transform(F)); return P
    head = nn.Linear(dim, len(L.CLASSES)).to(device)
    sd = torch.load(mdir / "net.pt", map_location=device); body.load_state_dict(sd["body"]); head.load_state_dict(sd["head"]); head.eval()
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for i in range(0, len(imgs), 64):
            out.append(Fn.softmax(head(enc(L.to_tensor(imgs[i:i + 64], device)[0])).float(), 1).cpu().numpy())
    return np.concatenate(out)
