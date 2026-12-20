"""Build three versions per camera and compare them. A = our healthy photos only. B = ours + public healthy TRAIN.
C = A's bank plus a SEPARATE reference of public diseased TRAIN photos: a patch counts for more when it is closer
to the diseased reference than to our healthy bank. Labels are the dataset authors', not checked by us.
  python -I -B compare_banks.py CAM1 [--since 17:00] [--rehearsal]
Our photos, in capture order: first 60 % fit, next 20 % set the threshold, last 20 % are only checked.
All use the same threshold and check photos. A green patch is pasted on the check photos (or real patch
photos are read from sets/CAMx-patch/). The default is B unless it misses a patch on either camera. This is a REHEARSAL comparison on a few photos, not an accuracy figure.
Diseased photos never enter a healthy bank and TEST rows are dropped when the split file is read."""
import argparse
import datetime as dt
import pathlib
import random
import re
import shutil
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, "/home/marven/Documents/Final-FYP/15-mold-v3/09-demo-tuesday")
import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
import demo_lib as D  # noqa: E402
import sources as S  # noqa: E402

# Button mushroom (Agaricus bisporus) only. D-MEND is left out: it is cultivation bags of other species.
# (The C reference also takes D-HF green mold: oyster mushroom, AI-made unchecked labels.)
# D-M18K = growing beds (healthy assumed, image licence unconfirmed: local use only); D-ZEN = picked caps.
PUBLIC, SICK = ("D-M18K", "D-ZEN"), ("D-ZEN",)
PUBLIC_EACH, SICK_EACH, MARGIN = 25, 50, 1.05


def natural(p):
    return (p.stat().st_mtime_ns, [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.name)])


def public_healthy():
    rows = D.P.load_rows("dry")
    out = []
    for domain in PUBLIC:
        train = D.P.select(rows, domain, "TRAIN", True)
        out += D.P.sample_subset(train, min(PUBLIC_EACH, len(train)), 0)
    if any(r["split"] != "TRAIN" or r["cls"] != "healthy" for r in out):
        raise AssertionError("only healthy TRAIN photos may enter a bank")
    return [D.RAW / r["path"] for r in out]


def public_diseased(trichoderma=True):
    rows = D.P.load_rows("dry")
    out = []
    for domain in SICK:
        train = D.P.select(rows, domain, "TRAIN", False)
        out += D.P.sample_subset(train, min(SICK_EACH, len(train)), 0)
    if trichoderma:
        out += [r for r in D.P.select(rows, "D-HF", "TRAIN", False) if r["cls"] == "mold"]  # all of them
    if any(r["split"] != "TRAIN" or r["cls"] == "healthy" for r in out):
        raise AssertionError("the diseased reference takes diseased TRAIN photos only")
    return [D.RAW / r["path"] for r in out]


def nearest(bank, f, dev):
    q = f.to(dev).float()
    return torch.cat([torch.cdist(q[i:i + 512], bank).min(1).values for i in range(0, len(q), 512)])


def score_compare(healthy, diseased, f, dev):
    """Per patch: distance to healthy x 2 d_h / (d_h + d_d). Unchanged when both are equally far, up to double
    when the patch sits on a diseased example, smaller when it is like neither. Image score = the largest."""
    dh, dd = nearest(healthy, f, dev), nearest(diseased, f, dev)
    return float((dh * 2 * dh / (dh + dd).clamp_min(1e-6)).max())


def paste_patch(src, size, out):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    r, rng = int(w * size / 2), random.Random(1)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for _ in range(140):
        x, y, s = int(w * .42) + rng.gauss(0, r / 2), int(h * .55) + rng.gauss(0, r / 2), max(2, r / 6)
        draw.ellipse((x - s, y - s, x + s, y + s), fill=(120, 200, 110, 230))
    Image.alpha_composite(im.convert("RGBA"), layer.filter(ImageFilter.GaussianBlur(1))).convert("RGB").save(
        out, "JPEG", quality=95)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cam", choices=["CAM1", "CAM2"])
    ap.add_argument("--photos", help="folder of healthy photos (default sets/CAMx)")
    ap.add_argument("--since", help="only files changed at or after HH:MM today (one camera session)")
    ap.add_argument("--rehearsal", action="store_true", help="allow fewer than 30 photos")
    ap.add_argument("--no-trichoderma", action="store_true", help="C without the D-HF photos, to compare")
    a = ap.parse_args()

    folder = pathlib.Path(a.photos) if a.photos else HERE / "sets" / a.cam
    photos = sorted((p for p in D.list_images(folder) if p.name.startswith(a.cam)), key=natural)
    if a.since:
        start = dt.datetime.combine(dt.date.today(), dt.time.fromisoformat(a.since)).timestamp()
        photos = [p for p in photos if p.stat().st_mtime >= start]
    least = 8 if a.rehearsal else D.MIN_PHOTOS
    if len(photos) < least:
        raise SystemExit(f"{len(photos)} {a.cam} photos in {folder}; need at least {least}")

    banks = HERE / "banks"
    stamp = f"{dt.datetime.now():%m%d-%H%M%S}"
    work = banks / f"compare-{a.cam}-{stamp}"
    # the same re-encoding as the live path, numbered so the capture order survives
    own = []
    for i, p in enumerate(photos):
        q = S.save_jpeg(p.read_bytes(), work / "own", "x")
        own.append(q.rename(q.with_name(f"{i:04d}_{p.stem}.jpg")))
    n_side = max(2, round(len(own) * 0.2))
    fit, thr, check = own[:-2 * n_side], own[-2 * n_side:-n_side], own[-n_side:]

    patched = {}
    (work / "patch").mkdir()
    for label, size in (("small pasted patch", 0.05), ("big pasted patch", 0.12)):
        patched[label] = [paste_patch(p, size, work / "patch" / f"{size}_{p.name}") for p in check]
    real = HERE / "sets" / f"{a.cam}-patch"
    if real.is_dir() and D.list_images(real):
        patched["real patch photos"] = [S.save_jpeg(p.read_bytes(), work / "real", "x") for p in D.list_images(real)]

    dev = D.device()
    ex = D.B.Extractor(dev)
    cache = {}

    def feat(p):
        if p not in cache:
            cache[p] = ex(p)
        return cache[p]

    public = public_healthy()
    light = [D.brightness(p) for p in fit + thr]
    print(f"{a.cam}: {len(own)} own photos = {len(fit)} fit / {len(thr)} threshold / {len(check)} check; "
          f"B adds {len(public)} public healthy photos")
    if a.rehearsal:
        print("REHEARSAL: below the 30-photo minimum.")
    result = {}
    prefix = "REHEARSAL-" if a.rehearsal else ""
    sick = public_diseased(not a.no_trichoderma)
    disease = D.B.build_bank([feat(p) for p in sick], 0, dev)
    print(f"C adds a separate reference of {len(sick)} public diseased photos")
    own_bank = D.B.build_bank([feat(p) for p in fit], 0, dev)
    mixed_bank = D.B.build_bank([feat(p) for p in public + fit], 0, dev)

    def plain(bank):
        return lambda f: D.B.score_features(bank, f, dev)

    versions = (("A", "own", own_bank, fit, plain(own_bank)),
                ("B", "mixed", mixed_bank, public + fit, plain(mixed_bank)),
                ("C", "labeled", own_bank, fit, lambda f: score_compare(own_bank, disease, f, dev)))
    for key, name, bank, train, score in versions:
        held = [score(feat(p)) for p in thr]
        t = D.threshold_from_scores(held, MARGIN)
        healthy = [score(feat(p)) for p in check]
        out = banks / f"{prefix}{a.cam}-{key}-{name}.pt"
        meta = dict(created=dt.datetime.now().isoformat(timespec="seconds"), folder=str(folder), margin=MARGIN,
                    threshold=float(t), held_scores=held, fit=[p.name for p in train], held=[p.name for p in thr],
                    brightness=[float(np.mean(light)), float(np.std(light))])
        # C is saved under other key names on purpose: the live page cannot load it as an ordinary bank by mistake
        blob = dict(bank=bank.cpu()) if key != "C" else dict(healthy_bank=bank.cpu(), disease_bank=disease.cpu())
        torch.save(dict(blob, meta=meta), out)
        flagged = sum(x > t for x in healthy)
        print(f"\n{key} ({name}): threshold {t:.3f}  -> {out.name}")
        print(f"  healthy check: {flagged}/{len(healthy)} flagged, highest {max(healthy):.3f} "
              f"({max(healthy) / t:.2f} x threshold, lower is better)")
        missed, weakest = 0, []
        for label, files in patched.items():
            scores = [score(feat(p)) for p in files]
            hit = sum(x > t for x in scores)
            missed += len(scores) - hit
            weakest.append(min(scores) / t)
            print(f"  {label}: {hit}/{len(scores)} flagged, lowest {min(scores):.3f} "
                  f"({min(scores) / t:.2f} x threshold, higher is better)")
        result[key] = dict(path=out, flagged=flagged, high=max(healthy) / t, missed=missed, low=min(weakest))

    # Owner's choice: B (ours + public healthy) is the default, unless it misses a patch on either camera.
    (banks / f"{prefix}{a.cam}.b-missed").write_text(str(result["B"]["missed"]))
    other_cam = "CAM2" if a.cam == "CAM1" else "CAM1"
    note = banks / f"{prefix}{other_cam}.b-missed"
    other_missed = int(note.read_text()) if note.exists() else 0
    pick = "B" if result["B"]["missed"] == 0 and other_missed == 0 else "A"
    other_a = banks / f"{prefix}{other_cam}-A-own.pt"
    if result["B"]["missed"] and other_a.exists():
        shutil.copy2(other_a, banks / f"{prefix}{other_cam}.pt")
        print(f"B missed a patch on {a.cam}: {other_cam} default set back to A too")
    default = banks / f"{prefix}{a.cam}.pt"
    if default.exists():
        default.rename(default.with_name(f"{default.stem}.old-{stamp}.pt"))
    shutil.copy2(result[pick]["path"], default)
    why = "B flagged every patch" if pick == "B" else "B missed a patch on a camera"
    print(f"\ndefault {default.name} = {pick} ({why})")
    other = result["B" if pick == "A" else "A"]["path"].name
    env = "REHEARSAL=1 " if a.rehearsal else ""
    print(f"switch for one run: {env}BANK=banks/{other} ./demo.sh chamber-run {a.cam}")
    print("A few near-identical photos and a pasted patch: a rehearsal comparison, not accuracy.")


if __name__ == "__main__":
    main()
