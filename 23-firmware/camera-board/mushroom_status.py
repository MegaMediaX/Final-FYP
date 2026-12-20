# mushroom_status.py  (version 1, 17 Dec 2026)
# Judges Agaricus mushroom status from the colour of the two camera photos (RGB grid cells).
#
# How it works, per photo:
#   1. Crop to the bed area (roi) and, if a white card is in view, correct the colour cast with it.
#   2. Shrink to about 160 px wide and give every pixel a colour class:
#        casing (dark), healthy (white/cream), browning, yellowing, green mold, blue mold,
#        pink (late cobweb), other.
#   3. Split the bed into a grid (8 x 6 by default) and label each cell:
#        MOLD_GREEN, MOLD_BLUE, MOLD_PINK, YELLOWING, BROWNING, OFF_WHITE, HEALTHY or CASING.
#      Mushroom cells also get a whiteness L* (CIE, 0-100): below 80 is below wholesale grade
#      (harvest now), below 69 is below consumer grade (remove).
#   4. Photo status, worst first: ALERT_MOLD, WARN_YELLOWING, WARN_BROWNING, HARVEST_SOON,
#      NO_MUSHROOMS, OK, each with a suggested action.
# The pair status is the worse of the two cameras. A frame that is too dark or burnt out is ERROR
# (not judged). If a camera is missing or ERROR, the pair is never OK: it is the other camera's
# warning if it has one, otherwise ERROR.
#
# Thresholds live in mushroom_status.json. They are starting values and must be calibrated
# from real photos of the box (use --calibrate).
#
# Needs: Python 3 and Pillow (pip install pillow). No other packages.
#
# Usage (Thonny: %Run mushroom_status.py ...):
#   python mushroom_status.py photos/CAM1_x.jpg photos/CAM2_x.jpg      judge one pair
#   python mushroom_status.py --latest photos                          judge the newest pair in a folder
#   python mushroom_status.py --calibrate photos/CAM1_x.jpg            print per-cell colour values
# Results: printed, appended to <folder>/status_log.csv, and an annotated copy
# <name>_status.jpg (grid coloured by cell label) unless --no-annotate.

import argparse
import colorsys
import csv
import glob
import json
import os
import sys
import time

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CFG = os.path.join(HERE, "mushroom_status.json")

CLASSES = ["casing", "healthy", "browning", "yellowing", "green", "blue", "pink", "other"]
CELL_COLOURS = {            # outline colours for the annotated photo
    "HEALTHY": (40, 200, 40),
    "BROWNING": (160, 90, 30),
    "YELLOWING": (240, 220, 0),
    "MOLD_GREEN": (0, 120, 255),
    "MOLD_BLUE": (255, 0, 255),
    "MOLD_PINK": (255, 120, 160),
    "OFF_WHITE": (200, 200, 120),
    "CASING": None,
}
SEVERITY = ["OK", "NO_MUSHROOMS", "HARVEST_SOON", "WARN_BROWNING", "WARN_YELLOWING", "ALERT_MOLD", "ERROR"]

# What to do for each status (see the camera report, section 8, for the sources).
ACTIONS = {
    "OK": "No action.",
    "NO_MUSHROOMS": "No caps in view (spawn run or casing stage).",
    "HARVEST_SOON": "Caps below wholesale whiteness (L* < 80): harvest these now, before the veil opens.",
    "WARN_BROWNING": "Brown caps (L* < 69 or brown spots): pick and discard them; check for blotch, wet bubble or dry bubble.",
    "WARN_YELLOWING": "Yellow spots, likely early bacterial blotch: pick and discard affected caps, keep caps dry (ventilate, no misting onto caps).",
    "ALERT_MOLD": "Green/blue/pink mold: do not pick by hand. Cover the patch 5 cm beyond its edge with damp paper and salt, fans off while treating.",
    "ERROR": "Photo could not be judged.",
}


def lstar(rgb):
    """CIE L* (0-100) of an sRGB colour, D65. Higher = whiter."""
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return 116 * (y ** (1 / 3) if y > 0.008856 else 7.787 * y + 16 / 116) - 16


def load_cfg(path=DEFAULT_CFG):
    with open(path) as f:
        return json.load(f)


def frac_box(box, w, h):
    x0, y0, x1, y1 = box
    return (int(x0 * w), int(y0 * h), max(int(x1 * w), int(x0 * w) + 1), max(int(y1 * h), int(y0 * h) + 1))


def white_gains(img, box):
    """Per-channel gains that make the white card neutral and about 90 % bright."""
    if not box:
        return None
    card = img.crop(frac_box(box, *img.size)).resize((1, 1), Image.BOX).getpixel((0, 0))
    if min(card) < 20:
        return None                     # card not visible (dark or covered)
    return tuple(230.0 / c for c in card)


def in_hue(h, rng):
    lo, hi = rng
    return lo <= h <= hi


def classify(rgb, pc):
    r, g, b = (c / 255.0 for c in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h *= 360.0
    if v <= pc["dark_v_max"]:
        return "casing"
    mold_v = pc.get("mold_v_min", 0.0)  # dark shadows are not mold
    if s >= pc["green_s_min"] and v >= mold_v and in_hue(h, pc["green_h"]):
        return "green"
    if s >= pc["blue_s_min"] and v >= mold_v and in_hue(h, pc["blue_h"]):
        return "blue"
    if pc["pink_s"][0] <= s <= pc["pink_s"][1] and v >= pc["pink_v_min"] and (h >= pc["pink_h"][0] or h <= pc["pink_h"][1]):
        return "pink"
    if s <= pc["healthy_s_max"] and v >= pc["healthy_v_min"]:
        return "healthy"
    if s >= pc["yellow_s_min"] and v >= pc["yellow_v_min"] and in_hue(h, pc["yellow_h"]):
        return "yellowing"
    if s >= pc["brown_s_min"] and v >= pc["brown_v_min"] and (in_hue(h, pc["brown_h"]) or h >= 345):
        return "browning"
    if s >= pc["brown_s_min"] and (in_hue(h, pc["brown_h"]) or h >= 345):
        return "casing"                 # dark brown that is not near-black: casing soil
    return "other"


def prepare(path, cam, cfg):
    img = Image.open(path).convert("RGB")
    camcfg = cfg["cameras"].get(cam, {"roi": [0, 0, 1, 1], "white_ref": None})
    gains = white_gains(img, camcfg.get("white_ref"))
    if not gains and camcfg.get("wb_gains"):
        gains = tuple(camcfg["wb_gains"])   # fixed gains from a white-paper photo (--white-cal)
    roi = img.crop(frac_box(camcfg.get("roi", [0, 0, 1, 1]), *img.size))
    w = cfg["work_width"]
    h = max(1, round(roi.height * w / roi.width))
    small = roi.resize((w, h), Image.BOX)
    if gains:
        small = Image.merge("RGB", [ch.point(lambda x, k=k: min(255, int(x * k)))
                                    for ch, k in zip(small.split(), gains)])
    return img, roi, small, gains is not None


def unjudgeable(roi, cfg):
    """Why this bed area cannot be judged (too dark / burnt out), or None. Uses the raw colours."""
    ex = cfg.get("frame_rules", {})
    px = roi.resize((160, 120), Image.BOX).load()
    pix = [px[x, y] for y in range(120) for x in range(160)]
    v = sorted(max(p) for p in pix)
    median_v = v[len(v) // 2] / 255.0
    clip_v = 255 * cfg["pixel_classes"]["clip_v_min"]
    clipped = sum(min(p) >= clip_v for p in pix) / len(pix)
    if median_v < ex.get("dark_median_v_min", 0.12):
        return f"too dark to judge (median brightness {median_v:.2f}): check the light"
    if clipped >= ex.get("clipped_frac_max", 0.4):
        return f"burnt out, cannot judge ({100 * clipped:.0f} % clipped): lower light or exposure"
    return None


def analyse_image(path, cam, cfg):
    img, roi, small, wb = prepare(path, cam, cfg)
    reason = unjudgeable(roi, cfg)
    if reason:
        return {"camera": cam, "file": os.path.basename(path), "status": "ERROR", "warnings": [reason]}
    pc, cr = cfg["pixel_classes"], cfg["cell_rules"]
    cols, rows = cfg["grid_cols"], cfg["grid_rows"]
    W, H = small.size
    px = small.load()
    counts = [[dict.fromkeys(CLASSES, 0) for _ in range(cols)] for _ in range(rows)]
    lvals = [[[] for _ in range(cols)] for _ in range(rows)]   # L* of the mushroom pixels
    clipped = 0
    for y in range(H):
        ry = min(rows - 1, y * rows // H)
        for x in range(W):
            p = px[x, y]
            if min(p) >= 255 * pc["clip_v_min"]:
                clipped += 1
            rx = min(cols - 1, x * cols // W)
            k = classify(p, pc)
            counts[ry][rx][k] += 1
            if k in ("healthy", "browning", "yellowing"):
                lvals[ry][rx].append(lstar(p))

    cells = []
    tot = dict.fromkeys(CLASSES, 0)
    for r in range(rows):
        for c in range(cols):
            k = counts[r][c]
            n = sum(k.values()) or 1
            for name in CLASSES:
                tot[name] += k[name]
            f = {name: k[name] / n for name in CLASSES}
            mush = k["healthy"] + k["browning"] + k["yellowing"]
            # 75th percentile, so the blurred cap edges (mixed with casing) do not pull it down
            lv = sorted(lvals[r][c])
            cell_l = lv[int(0.75 * (len(lv) - 1))] if lv else None
            if f["green"] >= cr["mold_frac_min"]:
                label = "MOLD_GREEN"
            elif f["blue"] >= cr["mold_frac_min"]:
                label = "MOLD_BLUE"
            elif f["pink"] >= cr["mold_frac_min"]:
                label = "MOLD_PINK"
            # A mushroom cell has enough white or yellow pixels, or enough brown ones that are
            # too light to be casing soil (a cap that has turned fully yellow or brown).
            elif (f["healthy"] + f["yellowing"] >= cr["mushroom_healthy_frac_min"]
                  or (mush / n >= cr["mushroom_healthy_frac_min"]
                      and cell_l >= cr.get("brown_cap_lstar_min", 40))):
                if k["yellowing"] / mush >= cr["yellowing_ratio_min"]:
                    label = "YELLOWING"
                elif k["browning"] / mush >= cr["browning_ratio_min"] or cell_l < cr["lstar_remove"]:
                    label = "BROWNING"
                elif cell_l < cr["lstar_harvest"]:
                    label = "OFF_WHITE"
                else:
                    label = "HEALTHY"
            else:
                label = "CASING"
            cells.append({"row": r, "col": c, "label": label, "lstar": round(cell_l, 1) if cell_l else None, **{"f_" + n_: round(v, 3) for n_, v in f.items()}})

    labels = [c["label"] for c in cells]
    n_mold = labels.count("MOLD_GREEN") + labels.count("MOLD_BLUE") + labels.count("MOLD_PINK")
    n_yel = labels.count("YELLOWING")
    n_brown = labels.count("BROWNING")
    n_off = labels.count("OFF_WHITE")
    n_mush = labels.count("HEALTHY") + n_yel + n_brown + n_off
    ls = [c["lstar"] for c in cells if c["lstar"] is not None]
    sr = cfg["status_rules"]
    if n_mold >= sr["mold_cells_alert"]:
        status = "ALERT_MOLD"
    elif n_yel >= sr["yellow_cells_warn"]:
        status = "WARN_YELLOWING"
    elif n_mush and n_brown / n_mush >= sr["browning_share_warn"]:
        status = "WARN_BROWNING"
    elif n_mush and n_off / n_mush >= sr["off_white_share_warn"]:
        status = "HARVEST_SOON"
    elif n_mush == 0:
        status = "NO_MUSHROOMS"
    else:
        status = "OK"
    total_px = W * H
    return {
        "camera": cam, "file": os.path.basename(path), "status": status, "action": ACTIONS[status],
        "mean_lstar": round(sum(ls) / len(ls), 1) if ls else None, "cells_off_white": n_off,
        "cells_total": len(cells), "cells_mushroom": n_mush, "cells_browning": n_brown,
        "cells_yellowing": n_yel, "cells_mold": n_mold,
        "healthy_pct": round(100 * tot["healthy"] / total_px, 1),
        "browning_pct": round(100 * tot["browning"] / total_px, 1),
        "yellowing_pct": round(100 * tot["yellowing"] / total_px, 1),
        "green_pct": round(100 * tot["green"] / total_px, 1),
        "pink_pct": round(100 * tot["pink"] / total_px, 1),
        "blue_pct": round(100 * tot["blue"] / total_px, 1),
        "clipped_pct": round(100 * clipped / total_px, 1),
        "white_ref_used": wb,
        "warnings": (["too bright: lower light or exposure"] if clipped / total_px >= sr["clipped_frac_warn"] else [])
                    + (["one mold-coloured cell (below the alert level): check by eye"]
                       if 0 < n_mold < sr["mold_cells_alert"] else [])
                    + ([] if wb else ["no white card: colours not corrected"]),
        "_cells": cells, "_img": img,
    }


def annotate(res, cfg, out_path):
    img = res["_img"].copy()
    camcfg = cfg["cameras"].get(res["camera"], {"roi": [0, 0, 1, 1]})
    x0, y0, x1, y1 = frac_box(camcfg.get("roi", [0, 0, 1, 1]), *img.size)
    cols, rows = cfg["grid_cols"], cfg["grid_rows"]
    cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
    d = ImageDraw.Draw(img)
    for c in res["_cells"]:
        col = CELL_COLOURS.get(c["label"])
        box = (x0 + c["col"] * cw, y0 + c["row"] * ch, x0 + (c["col"] + 1) * cw - 1, y0 + (c["row"] + 1) * ch - 1)
        d.rectangle(box, outline=col or (90, 90, 90), width=3 if col else 1)
    d.rectangle((0, 0, img.width, 18), fill=(0, 0, 0))
    d.text((4, 3), f"{res['camera']} {res['status']}  mushroom cells {res['cells_mushroom']}/{res['cells_total']}", fill=(255, 255, 255))
    img.save(out_path, quality=90)


def worst(*statuses):
    return max(statuses, key=SEVERITY.index)


def pair_from(statuses):
    """Worst judged status. A half-judged pair keeps a warning but is never OK / NO_MUSHROOMS."""
    statuses = list(statuses)
    judged = [s for s in statuses if s != "ERROR"]
    if not judged:
        return "ERROR"
    pair = worst(*judged)
    if len(judged) < len(statuses) and pair in ("OK", "NO_MUSHROOMS"):
        return "ERROR"
    return pair


LOG_FIELDS = ["logged", "pair_status", "camera", "file", "status", "mean_lstar", "cells_total", "cells_mushroom",
              "cells_off_white", "cells_browning", "cells_yellowing", "cells_mold", "healthy_pct", "browning_pct",
              "yellowing_pct", "green_pct", "blue_pct", "pink_pct", "clipped_pct", "white_ref_used", "warnings"]


def analyse_pair(paths, cfg=None, log_dir=None, annotate_out=True):
    """paths: dict like {"CAM1": path or None, "CAM2": path or None}. Returns (pair_status, results)."""
    cfg = cfg or load_cfg()
    results = []
    for cam in sorted(set(cfg["cameras"]) | set(paths)):
        path = paths.get(cam)
        if not path:
            results.append({"camera": cam, "file": "", "status": "ERROR", "warnings": ["no photo from this camera"]})
            continue
        try:
            res = analyse_image(path, cam, cfg)
        except Exception as e:          # a broken file must not stop the logging loop
            res = {"camera": cam, "file": os.path.basename(path), "status": "ERROR", "warnings": [str(e)]}
        results.append(res)
        if annotate_out and "_img" in res:
            annotate(res, cfg, os.path.splitext(path)[0] + "_status.jpg")
    pair = pair_from(r["status"] for r in results)
    if log_dir:
        log_path = os.path.join(log_dir, "status_log.csv")
        new = not os.path.exists(log_path)
        with open(log_path, "a", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=LOG_FIELDS, extrasaction="ignore")
            if new:
                wr.writeheader()
            for r in results:
                wr.writerow({**r, "logged": time.strftime("%Y-%m-%d %H:%M:%S"), "pair_status": pair,
                             "warnings": "; ".join(r.get("warnings", []))})
    return pair, results


def print_result(pair, results):
    print(f"PAIR STATUS: {pair}  ->  {ACTIONS.get(pair, '')}")
    for r in results:
        if r["status"] == "ERROR":
            print(f"  {r['camera']}: ERROR {r['warnings']}")
            continue
        print(f"  {r['camera']}: {r['status']:15s} mushroom cells {r['cells_mushroom']}/{r['cells_total']}, "
              f"mean L* {r['mean_lstar']}, off-white {r['cells_off_white']}, browning {r['cells_browning']}, yellowing {r['cells_yellowing']}, mold {r['cells_mold']} | "
              f"healthy {r['healthy_pct']} %, green {r['green_pct']} %, blue {r['blue_pct']} %")
        for w in r["warnings"]:
            print(f"    note: {w}")


def latest_pair(folder):
    """Newest CAM1/CAM2 files in folder (searching subfolders), matched by their timestamp."""
    files = [f for f in glob.glob(os.path.join(folder, "**", "CAM[12]_*.jpg"), recursive=True)
             if not f.endswith("_status.jpg")]
    if not files:
        return {}
    files.sort(key=os.path.getmtime)
    stamp = os.path.basename(files[-1])[5:-4]
    pair = {}
    for cam in ("CAM1", "CAM2"):
        m = [f for f in files if os.path.basename(f) == f"{cam}_{stamp}.jpg"]
        pair[cam] = m[0] if m else None
    return pair


def calibrate(path, cam, cfg):
    _, _, small, wb = prepare(path, cam, cfg)
    cols, rows = cfg["grid_cols"], cfg["grid_rows"]
    W, H = small.size
    print(f"{path}: white card {'used' if wb else 'not used'}. Mean colour of each grid cell (H deg, S, V):")
    for r in range(rows):
        line = []
        for c in range(cols):
            cell = small.crop((c * W // cols, r * H // rows, (c + 1) * W // cols, (r + 1) * H // rows))
            rgb = cell.resize((1, 1), Image.BOX).getpixel((0, 0))
            h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in rgb))
            line.append(f"{h * 360:3.0f},{s:.2f},{v:.2f}")
        print(f"  row {r}: " + " | ".join(line))
    res = analyse_image(path, cam, cfg)
    print("Cell labels:")
    for r in range(rows):
        print("  " + " ".join(f"{c['label'][:7]:7s}" for c in res["_cells"] if c["row"] == r))
    print_result(res["status"], [res])


def white_cal(path, cam, cfg_path):
    """Photo of plain white paper filling the view -> fixed per-channel gains for this camera."""
    img = Image.open(path).convert("RGB")
    rgb = img.crop(frac_box([0.2, 0.2, 0.8, 0.8], *img.size)).resize((1, 1), Image.BOX).getpixel((0, 0))
    if min(rgb) < 20:
        print("Paper too dark: is the light on and the paper in view?")
        return
    gains = [round(230.0 / c, 3) for c in rgb]
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["cameras"].setdefault(cam, {"roi": [0, 0.35, 1, 1], "white_ref": None})["wb_gains"] = gains
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    print(f"{cam}: paper mean RGB {rgb} -> wb_gains {gains} saved to {cfg_path}")


def cam_from_name(path):
    b = os.path.basename(path).upper()
    return "CAM2" if b.startswith("CAM2") else "CAM1"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Judge mushroom status from the two camera photos.")
    ap.add_argument("photos", nargs="*", help="CAM1 and/or CAM2 photo files")
    ap.add_argument("--latest", metavar="FOLDER", help="judge the newest pair in FOLDER")
    ap.add_argument("--white-cal", metavar="PHOTO", help="photo of white paper only: save fixed colour gains for that camera")
    ap.add_argument("--calibrate", metavar="PHOTO", help="print per-cell colour values for one photo")
    ap.add_argument("--config", default=DEFAULT_CFG)
    ap.add_argument("--no-annotate", action="store_true")
    a = ap.parse_args()
    cfg = load_cfg(a.config)

    if a.white_cal:
        white_cal(a.white_cal, cam_from_name(a.white_cal), a.config)
        sys.exit(0)
    if a.calibrate:
        calibrate(a.calibrate, cam_from_name(a.calibrate), cfg)
        sys.exit(0)
    if a.latest:
        paths, log_dir = latest_pair(a.latest), a.latest
    else:
        paths = {cam_from_name(p): p for p in a.photos}
        log_dir = os.path.dirname(os.path.abspath(a.photos[0])) if a.photos else None
    if not paths:
        ap.error("no photos given or found")
    pair, results = analyse_pair(paths, cfg, log_dir, not a.no_annotate)
    print_result(pair, results)
