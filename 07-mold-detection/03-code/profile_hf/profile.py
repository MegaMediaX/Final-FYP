"""Colour profile of the HF Trichoderma set for an 8x6 grid-cell RGB mold detector.

Read-only on the images. Per image: EXIF-transpose, resize to 640x480 (INTER_AREA,
aspect not preserved), tile 8 cols x 6 rows (80x80 px cells), per-cell mean RGB,
chromaticity r,g,b, G/(R+B), and HSV S,V of the cell-mean colour. No grayscale used.
Outputs cells.npz (+ cells.csv summary per image) in --out.
Usage: python profile.py [--src DIR] [--out DIR]
"""
import argparse, csv, glob, os
import numpy as np
import cv2
from PIL import Image, ImageOps

W, H, GX, GY = 640, 480, 8, 6
SRC = "/home/marven/Documents/Final-FYP/07-mold-detection/01-sample-data/downloads/hf-trichoderma"
OUT = "/home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results/hf-profile-data"


def load(path):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.draft("RGB", (W * 2, H * 2))
    return cv2.resize(np.asarray(im), (W, H), interpolation=cv2.INTER_AREA)


def cell_means(img):
    """-> (GY, GX, 3) float mean RGB per cell."""
    cw, ch = W // GX, H // GY
    return img.reshape(GY, ch, GX, cw, 3).mean(axis=(1, 3))


def features(m):
    """m: (...,3) mean RGB -> dict of per-cell features (arrays)."""
    R, G, B = m[..., 0], m[..., 1], m[..., 2]
    s = R + G + B + 1e-6
    mx, mn = m.max(-1), m.min(-1)
    return dict(R=R, G=G, B=B, r=R / s, g=G / s, b=B / s,
                gdi=G / (R + B + 1e-6), sat=(mx - mn) / (mx + 1e-6), val=mx / 255.0,
                sum=s / 3 / 255.0)


def cell_pixel_green_frac(img, thr_gdi=0.6):
    """Supplementary: fraction of pixels per cell with G/(R+B) > thr and G>=R-? (pixel level)."""
    f = img.astype(np.float32)
    gd = f[..., 1] / (f[..., 0] + f[..., 2] + 1e-6)
    cw, ch = W // GX, H // GY
    return (gd > thr_gdi).reshape(GY, ch, GX, cw).mean(axis=(1, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.src, "*.jpg")))
    names, cells, imgmean = [], [], []
    for p in files:
        img = load(p)
        names.append(os.path.basename(p))
        cells.append(cell_means(img))
        imgmean.append(img.reshape(-1, 3).mean(0))
    cells = np.stack(cells)  # N,6,8,3
    np.savez_compressed(os.path.join(a.out, "cells.npz"), names=np.array(names),
                        cells=cells, imgmean=np.stack(imgmean))
    with open(os.path.join(a.out, "cells.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "meanR", "meanG", "meanB"])
        for n, m in zip(names, imgmean):
            w.writerow([n, *np.round(m, 1)])
    print(len(names), "images ->", a.out)


if __name__ == "__main__":
    main()
