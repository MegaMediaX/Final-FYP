"""Train on healthy photos of the demo scene: bank from the first 70 %, threshold from the last 30 %.
  python -I -B build_bank.py data/healthy"""
import argparse
import datetime as dt
import pathlib
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import torch  # noqa: E402
import demo_lib as D  # noqa: E402


def build(folder, out, extractor, dev, margin=1.05, min_photos=D.MIN_PHOTOS):
    paths = D.list_images(folder)
    if len(paths) < min_photos:
        raise SystemExit(f"{len(paths)} photos in {folder}; need at least {min_photos}")
    if len(paths) > D.MAX_PHOTOS:
        print(f"note: {len(paths)} photos; using all (planned range {D.MIN_PHOTOS}-{D.MAX_PHOTOS})")
    fit, held = D.split_holdout(paths)
    t0 = time.time()
    bank, t, scores = D.fit_detector(fit, held, extractor, dev, margin=margin)
    light = [D.brightness(p) for p in paths]
    meta = dict(created=dt.datetime.now().isoformat(timespec="seconds"), folder=str(folder), margin=margin,
                threshold=float(t), held_scores=[float(s) for s in scores], fit=[p.name for p in fit],
                held=[p.name for p in held], brightness=[float(np.mean(light)), float(np.std(light))])
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(bank=bank.cpu(), meta=meta), out)
    print(f"bank: {len(fit)} photos, {len(bank)} patches, {time.time() - t0:.0f}s")
    print(f"held-out healthy ({len(held)}): scores {min(scores):.3f}..{max(scores):.3f}")
    print(f"threshold {t:.3f} (margin x{margin}) -> {out}")
    return meta


def load(path, extractor, dev):
    blob = torch.load(path, map_location="cpu", weights_only=True)
    m = blob["meta"]
    return D.Detector(blob["bank"].to(dev).float(), m["threshold"], tuple(m["brightness"]), extractor, dev)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", nargs="?", default=str(D.DATA / "healthy"))
    ap.add_argument("--out", default=str(D.DATA / "bank.pt"))
    ap.add_argument("--margin", type=float, default=1.05, help="threshold = held-out rule x margin")
    ap.add_argument("--min-photos", type=int, default=D.MIN_PHOTOS)
    a = ap.parse_args(argv)
    dev = D.device()
    build(a.folder, a.out, D.B.Extractor(dev), dev, a.margin, a.min_photos)


if __name__ == "__main__":
    main()
