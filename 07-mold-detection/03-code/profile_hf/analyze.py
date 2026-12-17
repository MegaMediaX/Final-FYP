"""Threshold analysis on the HF Trichoderma set (read-only). Writes plots + stats.json
next to hf-colour-profile.md. Needs profile.py's cells.npz (run profile.py first)."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # our profile.py shadows stdlib profile
import numpy as np, cv2
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from profile import load, features, W, H, GX, GY, SRC, OUT

RES = "/home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results"
# --- pixel-gated rule B (recommended) ---
HUE = (80, 200); SAT_MIN = 0.10; V_RANGE = (0.15, 0.90); GR_MIN = 0.0; CELL_FRAC = 0.15


def pixel_mask(img, hue=HUE, sat_min=SAT_MIN, vr=V_RANGE, gr_min=GR_MIN):
    f = img.astype(np.float32)
    gr = (f[..., 1] - f[..., 0]) / (f.sum(-1) + 1e-6)       # chromaticity g - r
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV_FULL).astype(np.float32)
    h = hsv[..., 0] * 360 / 255; s = hsv[..., 1] / 255; v = hsv[..., 2] / 255
    return (gr > gr_min) & (h >= hue[0]) & (h <= hue[1]) & (s >= sat_min) & (v >= vr[0]) & (v <= vr[1])


def cell_frac(m):
    return m.reshape(GY, H // GY, GX, W // GX).mean((1, 3))


def gray_world(img):
    f = img.astype(np.float32); m = f.reshape(-1, 3).mean(0)
    return np.clip(f * (m.mean() / (m + 1e-6)), 0, 255).astype(np.uint8)


def adjust(img, rg=1.0, bg=1.0, k=1.0):
    f = img.astype(np.float32) * np.array([rg, 1.0, bg], np.float32) * k
    return np.clip(f, 0, 255).astype(np.uint8)


def main():
    d = np.load(os.path.join(OUT, "cells.npz")); names = list(d["names"]); c = d["cells"]
    ft = features(c); N = len(names)
    st = {"N": N}
    # cell-mean distribution
    for k in ["g", "gdi", "sat", "val", "r", "b"]:
        st["pct_" + k] = np.percentile(ft[k], [1, 5, 25, 50, 75, 95, 99]).round(3).tolist()
    st["cells_V_lt_0.15"] = float((ft["val"] < 0.15).mean()); st["cells_V_gt_0.85"] = float((ft["val"] > 0.85).mean())
    st["img_gray_world"] = np.round(d["imgmean"].mean(0), 1).tolist()
    # cell-mean rule A
    A = (ft["gdi"] >= 0.56) & (ft["sat"] >= 0.10) & (ft["g"] - ft["r"] >= 0) & (ft["val"] >= 0.15) & (ft["val"] <= 0.85)
    st["A_cells"] = int(A.sum()); st["A_imgs_ge1"] = int((A.sum((1, 2)) >= 1).sum()); st["A_imgs_ge3"] = int((A.sum((1, 2)) >= 3).sum())
    # per-image pixel-rule stats
    fr = np.zeros((N, GY, GX)); pixfrac = np.zeros(N)
    var = {"base": [], "warm": (1.10, 0.90, 1), "cool": (0.90, 1.10, 1), "dark": (1, 1, 0.7), "bright": (1, 1, 1.3)}
    cnt = {k: np.zeros(N, int) for k in var}; jac = {k: [] for k in var if k != "base"}
    sweep = {t: np.zeros(N, int) for t in (0.05, 0.10, 0.15, 0.20, 0.30, 0.40)}
    sweep_sat = {s: np.zeros(N, int) for s in (0.05, 0.10, 0.15, 0.20)}
    gw_cnt = {k: np.zeros(N, int) for k in var}; gw_jac = {k: [] for k in var if k != "base"}
    for i, n in enumerate(names):
        img = load(os.path.join(SRC, n)); m = pixel_mask(img); cf = cell_frac(m)
        fr[i] = cf; pixfrac[i] = m.mean(); base = cf >= CELL_FRAC; cnt["base"][i] = base.sum()
        for t in sweep: sweep[t][i] = (cf >= t).sum()
        for s in sweep_sat: sweep_sat[s][i] = (cell_frac(pixel_mask(img, sat_min=s)) >= CELL_FRAC).sum()
        for k, p in var.items():
            if k == "base": continue
            b2 = cell_frac(pixel_mask(adjust(img, *p))) >= CELL_FRAC; cnt[k][i] = b2.sum()
            u = (base | b2).sum(); jac[k].append((base & b2).sum() / u if u else np.nan)
        gb = cell_frac(pixel_mask(gray_world(img))) >= CELL_FRAC; gw_cnt["base"][i] = gb.sum()
        for k, p in var.items():
            if k == "base": continue
            g2 = cell_frac(pixel_mask(gray_world(adjust(img, *p)))) >= CELL_FRAC; gw_cnt[k][i] = g2.sum()
            u = (gb | g2).sum(); gw_jac[k].append((gb & g2).sum() / u if u else np.nan)
    flagged = cnt["base"]
    st["B_cells_total"] = int(flagged.sum())
    st["B_img_ge"] = {k: int((flagged >= k).sum()) for k in (1, 2, 3, 4, 6, 9)}
    st["B_cells_per_img_pct"] = np.percentile(flagged, [25, 50, 75, 90, 95, 99]).tolist()
    st["B_pixfrac_pct"] = np.percentile(pixfrac, [25, 50, 75, 90, 95, 99]).round(4).tolist()
    st["sweep_cellfrac_img_ge1"] = {str(t): int((v >= 1).sum()) for t, v in sweep.items()}
    st["sweep_cellfrac_img_ge3"] = {str(t): int((v >= 3).sum()) for t, v in sweep.items()}
    st["sweep_sat_img_ge1"] = {str(s): int((v >= 1).sum()) for s, v in sweep_sat.items()}
    st["sens_mean_cells"] = {k: float(v.mean().round(2)) for k, v in cnt.items()}
    st["sens_img_ge3"] = {k: int((v >= 3).sum()) for k, v in cnt.items()}
    st["sens_jaccard_median"] = {k: float(np.nanmedian(v)) for k, v in jac.items()}
    st["gw_sens_mean_cells"] = {k: float(v.mean().round(2)) for k, v in gw_cnt.items()}
    st["gw_sens_img_ge3"] = {k: int((v >= 3).sum()) for k, v in gw_cnt.items()}
    st["gw_sens_jaccard_median"] = {k: float(np.nanmedian(v)) for k, v in gw_jac.items()}
    st["gw_sens_jaccard_mean"] = {k: float(np.nanmean(v)) for k, v in gw_jac.items()}
    st["sens_jaccard_mean"] = {k: float(np.nanmean(v)) for k, v in jac.items()}
    st["gw_B_img_ge"] = {k: int((gw_cnt["base"] >= k).sum()) for k in (1, 3, 6)}
    # lighting stratification by image mean V
    imv = d["imgmean"].max(1) / 255; q = np.quantile(imv, [1 / 3, 2 / 3])
    grp = np.digitize(imv, q); lab = ["dark", "mid", "bright"]
    st["light_terciles_meanV_edges"] = q.round(3).tolist()
    st["light_strata"] = {lab[g]: {"n": int((grp == g).sum()), "mean_flagged_cells": float(flagged[grp == g].mean().round(2)),
                                    "pct_ge3": float((flagged[grp == g] >= 3).mean().round(3)),
                                    "meanR/G/B": np.round(d["imgmean"][grp == g].mean(0), 1).tolist()} for g in range(3)}
    # brightness of flagged cells
    fl = fr >= CELL_FRAC
    st["flagged_cell_V_pct"] = np.percentile(ft["val"][fl], [5, 25, 50, 75, 95]).round(3).tolist() if fl.any() else []
    st["flagged_cell_sat_pct"] = np.percentile(ft["sat"][fl], [5, 25, 50, 75, 95]).round(3).tolist() if fl.any() else []
    st["flagged_cell_g_pct"] = np.percentile(ft["g"][fl], [5, 25, 50, 75, 95]).round(3).tolist() if fl.any() else []
    st["flagged_cell_gdi_pct"] = np.percentile(ft["gdi"][fl], [5, 25, 50, 75, 95]).round(3).tolist() if fl.any() else []
    st["flagged_cell_hue_note"] = "see md"
    # WB spread between images (gray-world gain)
    gw = d["imgmean"]; st["img_G_over_RB_pct"] = np.percentile(gw[:, 1] / (gw[:, 0] + gw[:, 2]), [5, 25, 50, 75, 95]).round(3).tolist()
    st["img_R_over_B_pct"] = np.percentile(gw[:, 0] / gw[:, 2], [5, 25, 50, 75, 95]).round(3).tolist()
    # watermark cell (bottom-left)
    st["watermark_cell_flag_rate"] = float(fl[:, 5, 0].mean())
    st["top_images"] = [[names[i], int(flagged[i])] for i in np.argsort(-flagged)[:12]]
    json.dump(st, open(os.path.join(RES, "hf-profile-data", "stats.json"), "w"), indent=1)
    np.save(os.path.join(RES, "hf-profile-data", "cellfrac.npy"), fr)

    # ---- plots ----
    fig, ax = plt.subplots(2, 3, figsize=(13, 7))
    for a, k, t in zip(ax.ravel(), ["g", "gdi", "sat", "val", "r", "b"],
                       ["g = G/(R+G+B)", "G/(R+B)", "saturation (cell mean)", "value V (cell mean)", "r chromaticity", "b chromaticity"]):
        a.hist(ft[k].ravel(), bins=80, color="#3b6ea5"); a.set_title(t)
        if k == "g": a.hist(ft[k][fl], bins=40, color="#d9534f", alpha=.8, label="pixel-rule flagged cells"); a.legend()
    fig.suptitle(f"Per-cell colour features, {N} images x 48 cells"); fig.tight_layout(); fig.savefig(os.path.join(RES, "hf-fig1-cell-feature-hists.png"), dpi=110); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
    s = np.random.default_rng(0).choice(ft["g"].size, 6000, replace=False)
    ax[0].scatter(ft["sat"].ravel()[s], ft["g"].ravel()[s], s=3, alpha=.3, c="#3b6ea5", label="all cells")
    ax[0].scatter(ft["sat"][fl], ft["g"][fl], s=6, c="#d9534f", label="flagged"); ax[0].set_xlabel("saturation"); ax[0].set_ylabel("g chromaticity"); ax[0].legend()
    ax[1].scatter(ft["r"].ravel()[s], ft["g"].ravel()[s], s=3, alpha=.3, c="#3b6ea5"); ax[1].scatter(ft["r"][fl], ft["g"][fl], s=6, c="#d9534f")
    ax[1].set_xlabel("r"); ax[1].set_ylabel("g"); ax[1].set_title("chromaticity plane (r,g)"); fig.tight_layout(); fig.savefig(os.path.join(RES, "hf-fig2-chromaticity-scatter.png"), dpi=110); plt.close(fig)
    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    ax[0].hist(flagged, bins=range(0, 30), color="#3b6ea5"); ax[0].set_yscale("log"); ax[0].set_xlabel("flagged cells per image (of 48)"); ax[0].set_title("rule B cell counts")
    ts = list(sweep); ax[1].plot(ts, [(sweep[t] >= 1).sum() for t in ts], "o-", label=">=1 cell"); ax[1].plot(ts, [(sweep[t] >= 3).sum() for t in ts], "s-", label=">=3 cells")
    ax[1].set_xlabel("min mold-pixel fraction per cell"); ax[1].set_ylabel("images flagged"); ax[1].legend(); ax[1].set_title("cell-fraction sweep")
    xs = np.arange(len(cnt)); ax[2].bar(xs - .2, [cnt[k].mean() for k in cnt], .4, label="raw RGB", color="#3b6ea5"); ax[2].bar(xs + .2, [gw_cnt[k].mean() for k in cnt], .4, label="gray-world first", color="#e08a00"); ax[2].set_xticks(xs); ax[2].set_xticklabels(list(cnt)); ax[2].legend(); ax[2].set_ylabel("mean flagged cells / image"); ax[2].set_title("sensitivity: WB +-10%, exposure x0.7/x1.3")
    fig.tight_layout(); fig.savefig(os.path.join(RES, "hf-fig3-threshold-sweeps.png"), dpi=110); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
    ax[0].scatter(imv, flagged, s=8, alpha=.6); ax[0].set_xlabel("image mean V"); ax[0].set_ylabel("flagged cells"); ax[0].set_title("flagged cells vs image brightness")
    ax[1].scatter(gw[:, 0] / gw[:, 2], gw[:, 1] / (gw[:, 0] + gw[:, 2]), s=8, alpha=.6); ax[1].set_xlabel("image mean R/B"); ax[1].set_ylabel("image mean G/(R+B)"); ax[1].set_title("per-image white-balance spread")
    fig.tight_layout(); fig.savefig(os.path.join(RES, "hf-fig4-lighting-wb.png"), dpi=110); plt.close(fig)
    # overlay montage of sample set
    sample = ["141250", "141529", "141725", "141851", "142108", "142330", "141501", "172644", "172928", "141152", "142557", "143034"]
    tiles = []
    for sname in sample:
        img = load(os.path.join(SRC, f"IMG20230519{sname}.jpg")); m = pixel_mask(img); cell = cell_frac(m) >= CELL_FRAC
        o = img.copy(); mm = np.kron(cell, np.ones((H // GY, W // GX))).astype(bool)
        o[mm] = (o[mm] * .5 + np.array([255, 0, 255]) * .5).astype(np.uint8); o[m] = [255, 255, 0]
        cv2.putText(o, sname, (6, 24), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2)
        tiles.append(cv2.resize(o, (320, 240)))
    cv2.imwrite(os.path.join(RES, "hf-fig5-rule-overlay.png"), cv2.cvtColor(np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, 12, 4)]), cv2.COLOR_RGB2BGR))
    print(json.dumps(st, indent=1))


if __name__ == "__main__":
    main()
