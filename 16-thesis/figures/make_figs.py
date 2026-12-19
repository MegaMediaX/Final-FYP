import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = sys.argv[1]
OUT = ROOT + "/16-thesis/figures/"
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans"})
C1, C2, C3, GREY = "#2a6f97", "#c0392b", "#2e8b57", "#7f8c8d"

def box(ax, x, y, w, h, text, dashed=False, fc="#ffffff"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fc, ec="#333333",
                       ls="--" if dashed else "-", lw=1.3)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, wrap=True)

def arrow(ax, x1, y1, x2, y2, text=""):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.1, color="#333"))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, text, ha="center", fontsize=7.5, color="#333")

# Figure 1: architecture
fig, ax = plt.subplots(figsize=(10, 6.2)); ax.set_xlim(0, 10); ax.set_ylim(0, 6.2); ax.axis("off")
box(ax, 0.2, 4.3, 2.6, 1.5, "Sensors (bench-tested 10 Dec)\n2 x DS18B20, DHT22,\n2 soil probes, MH-Z14A CO2", fc="#eaf4ea")
box(ax, 3.6, 4.3, 2.8, 1.5, "Sensor/control board\nNodeMCU-32S\nfirmware: AUTO, hysteresis\n(AUTO ran on USB 16 Dec)", fc="#eaf4ea")
box(ax, 7.2, 4.3, 2.6, 1.5, "8-ch relay board, 4 used\n(click test PASS 11 Dec)", fc="#eaf4ea")
box(ax, 7.2, 2.3, 2.6, 1.6, "Loads\nhumidifier, fans: untested\npump: bench-tested 15 Dec\nPeltier cooler via 30 A relay:\ndesigned only", fc="#fff6e0")
box(ax, 0.2, 2.3, 2.6, 1.5, "Camera board (OFF)\nNodeMCU-32S + DS3231\n2 x ESP32-CAM (self-test 7 Dec)", dashed=True)
box(ax, 3.6, 2.3, 2.8, 1.5, "Laptop software (no board link)\nmold detection, fyplog,\nWi-Fi mock, control model", dashed=True, fc="#eef3fa")
box(ax, 3.6, 0.3, 2.8, 1.3, "Grower: read-only Wi-Fi\nstatus page (design only)", dashed=True)
box(ax, 7.2, 0.3, 2.6, 1.3, "12 V >= 25 A supply, XL4016\nbuck 5 V, fuse per load\n(supply rating open)", fc="#fff6e0")
arrow(ax, 2.8, 5.05, 3.6, 5.05, "readings")
arrow(ax, 6.4, 5.05, 7.2, 5.05); ax.text(6.8, 4.55, "GPIO18/\n19/23/25", ha="center", va="top", fontsize=7)
arrow(ax, 8.5, 4.3, 8.5, 3.9)
arrow(ax, 2.8, 3.05, 3.6, 3.05); ax.text(3.2, 3.95, "photos\n(planned)", ha="center", fontsize=7.5)
arrow(ax, 5.0, 4.3, 5.0, 3.8); ax.text(5.1, 4.02, "USB serial log", ha="left", va="center", fontsize=7.5, color="#333")
arrow(ax, 5.0, 2.3, 5.0, 1.6)
arrow(ax, 8.5, 1.6, 8.5, 2.3)
ax.text(0.2, 6.05, "Solid: built (status as labelled).  Dashed: off, designed or laptop-only.  The system has never run as a whole.", fontsize=8.5)
fig.savefig(OUT + "fig01-architecture.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# Figure 4: control bands
fig, axs = plt.subplots(1, 3, figsize=(11, 3.6))
def band(ax, lo_on, hi_off, tgt, unit, title, on_below=True, extra=None):
    ax.axhspan(tgt[0], tgt[1], color="#dff0d8", label="project target")
    ax.axhline(lo_on, color=C2, lw=2, label=f"ON at {lo_on}")
    ax.axhline(hi_off, color=C1, lw=2, ls="--", label=f"OFF at {hi_off}")
    if extra: ax.axhline(extra[0], color="#8e44ad", lw=1.5, ls=":", label=extra[1])
    ax.set_title(title, fontsize=10); ax.set_ylabel(unit); ax.set_xticks([]); ax.legend(fontsize=7.5, loc="best")
band(axs[0], 24, 21, (18, 25), "air temperature (°C)", "Cooler (3 min min. ON/OFF)")
axs[0].set_ylim(15, 28)
band(axs[1], 85, 90, (85, 90), "relative humidity (%)", "Humidifier (30 s min.)")
axs[1].set_ylim(75, 100)
band(axs[2], 1000, 800, (0, 1000), "CO2 (ppm)", "Fans (also ON if RH > 95 %)")
axs[2].set_ylim(400, 1300)
fig.suptitle("Firmware thresholds as read from the source (no measured data)", fontsize=10.5)
fig.tight_layout(); fig.savefig(OUT + "fig04-control-bands.png", dpi=170); plt.close(fig)

# Figure 7: v2.2 pipeline
fig, ax = plt.subplots(figsize=(11, 3.2)); ax.set_xlim(0, 11); ax.set_ylim(0, 3.2); ax.axis("off")
steps = ["Frame 640x480\n(per camera)", "Quality gate\ndark / blur /\nwatering ->\nPAUSED", "Card-based\ncolour\nnormalisation", "Green rule\nhue 80-200°,\nsat >= s_min\n(absolute)",
         "White growth\nregions vs rolling\nreference,\nmm² and mm²/day", "Decision\nA_min, g_on\nWATCH / ALARM\n(advisory only)"]
for i, s in enumerate(steps):
    box(ax, 0.1 + i * 1.82, 0.8, 1.6, 1.9, s, fc="#eef3fa")
    if i: arrow(ax, 0.1 + i * 1.82 - 0.22, 1.75, 0.1 + i * 1.82, 1.75)
ax.text(0.1, 0.3, "Frozen keys: s_min 0.08 (tuned 0.10, changed on instruction), f_G 0.15, k_w 4, A_min 600 mm², g_on 400 mm²/day.  Output: status JSON + annotated frame for the viewer.", fontsize=8)
fig.savefig(OUT + "fig07-v22-pipeline.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# Figure 9: photocheck rates with exact CIs (values from results register A1-A4)
rows = [("No-mold\n4/40", 10.0, 2.8, 23.7, GREY), ("Green mold\n2/57", 3.5, 0.4, 12.1, C3),
        ("Dark mold\n4/17", 100 * 4 / 17, 6.8, 49.9, "#6d4c41"), ("All mold\n6/74", 8.1, 3.0, 16.8, C2)]
fig, ax = plt.subplots(figsize=(7, 3.8))
for i, (lab, v, lo, hi, col) in enumerate(rows):
    ax.bar(i, v, color=col, alpha=0.8); ax.errorbar(i, v, yerr=[[v - lo], [hi - v]], color="k", capsize=5)
ax.set_xticks(range(len(rows))); ax.set_xticklabels([r[0] for r in rows])
ax.set_ylabel("photos flagged SUSPECT (%)"); ax.set_ylim(0, 55)
ax.set_title("v2.2 photo check, held-out public photos (95 % exact CI)\nAUC 0.598 [0.477, 0.693]; scene-level Fisher p = 1.0", fontsize=9.5)
fig.tight_layout(); fig.savefig(OUT + "fig09-photocheck-rates.png", dpi=170); plt.close(fig)

# Figure 10: PoC AUC vs N from result.json
res = json.load(open(ROOT + "/15-mold-v3/07-proof-of-concept/locked-run-1/result.json"))
fig, ax = plt.subplots(figsize=(7, 4))
xs = {"20": 20, "50": 50}
for dom, col in (("D-ZEN", C1), ("D-MEND", C2)):
    pn = res["domains"][dom]["per_N"]
    nall = res["domains"][dom]["n_train_healthy_photos"]
    xs_all = dict(xs, all=nall)
    means = []
    for key in ("20", "50", "all"):
        aucs = [s["all"]["auc"] for s in pn[key]["seeds"].values()]
        ax.scatter([xs_all[key]] * len(aucs), aucs, color=col, alpha=0.6, s=22)
        means.append((xs_all[key], sum(aucs) / len(aucs)))
    ax.plot([m[0] for m in means], [m[1] for m in means], color=col, lw=1.8, label=f"{dom} (N=all is {nall})")
ax.axhline(0.85, color="k", ls="--", lw=1, label="AUC gate 0.85"); ax.axhline(0.5, color=GREY, ls=":", lw=1, label="chance")
ax.set_xscale("log"); ax.set_xticks([20, 50, 164, 410]); ax.set_xticklabels(["20", "50", "164", "410"]); ax.minorticks_off(); ax.set_xlabel("healthy photos in the memory bank, N (log scale)"); ax.set_ylabel("cluster AUC (test)")
ax.set_ylim(0.4, 1.02); ax.legend(fontsize=8, loc="lower right")
ax.set_title("Healthy-only proof of concept: AUC per seed and mean, locked run", fontsize=9.5)
fig.tight_layout(); fig.savefig(OUT + "fig10-poc-auc-vs-n.png", dpi=170); plt.close(fig)

# Figure 11: approach comparison (values from FINAL-REPORT.md and result.json)
items = [("v3 variant A\n(Zenodo test)", 1.000, 1.000, 1.000, C1), ("PoC N=all\n(Zenodo test)", 0.999, 0.998, 1.000, C1),
         ("v3 variant A\n(Mendeley test)", 0.625, 0.548, 0.699, C2), ("v3 variant B\n(Mendeley, seen)", 0.893, 0.843, 0.937, "#e67e22"),
         ("PoC N=all\n(Mendeley test)", 0.782, 0.717, 0.843, C2), ("Control C1\nZenodo bank\non Mendeley", 0.43, 0.35, 0.50, GREY),
         ("Control C2\nMendeley bank\non Zenodo", 0.82, 0.79, 0.84, GREY)]
fig, ax = plt.subplots(figsize=(10, 4.2))
for i, (lab, v, lo, hi, col) in enumerate(items):
    ax.bar(i, v, color=col, alpha=0.8); ax.errorbar(i, v, yerr=[[v - lo], [hi - v]], color="k", capsize=4)
    ax.text(i, hi + 0.02, (f"{v:.2f}" if lab.startswith("Control") else f"{v:.3f}"), ha="center", fontsize=8)
ax.axhline(0.85, color="k", ls="--", lw=1); ax.axhline(0.5, color=GREY, ls=":", lw=1)
ax.set_xticks(range(len(items))); ax.set_xticklabels([x[0] for x in items], fontsize=8)
ax.set_ylabel("cluster AUC [95 % CI]"); ax.set_ylim(0, 1.12)
ax.set_title("Mold approaches on public photos. Dashed: AUC gate 0.85; dotted: chance. Zenodo = one cabin, Mendeley = other species/camera.", fontsize=9)
fig.tight_layout(); fig.savefig(OUT + "fig11-approach-comparison.png", dpi=170); plt.close(fig)
print("ok")
