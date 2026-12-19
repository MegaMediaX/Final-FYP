"""Thesis figures (v3). Run: 15-mold-v3/.venv/bin/python -I make_figs_v3.py
Reads project result files only; writes PNGs (300 dpi, A4 text width) next to this script."""
import csv, json, itertools
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
POC = ROOT / "15-mold-v3/07-proof-of-concept/locked-run-1"
RES = json.loads((POC / "result.json").read_text())

W = 6.3  # inches: A4 text width, so font sizes print at true size
# Okabe-Ito (colour-blind safe)
BLUE, ORANGE, GREEN, RED, PURPLE, SKY, INK, GREY = ("#0072B2", "#E69F00", "#009E73", "#D55E00",
                                                   "#CC79A7", "#56B4E9", "#222222", "#777777")
F_BLUE, F_GREEN, F_ORANGE, F_GREY = "#e5f1f8", "#e3f3ee", "#fdf2da", "#f2f2f2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.titlesize": 9,
                     "axes.labelsize": 8.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "legend.fontsize": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 300, "legend.frameon": False})


def check_layout(fig, name, boxed):
    """Report text that overlaps other text or spills out of its box."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    texts = [t for t in fig.findobj(matplotlib.text.Text) if t.get_visible() and t.get_text().strip()]
    bbs = [(t, t.get_window_extent(r).expanded(0.98, 0.9)) for t in texts]
    for (a, x), (b, y) in itertools.combinations(bbs, 2):
        if x.overlaps(y):
            print(f"[{name}] OVERLAP {a.get_text()!r} / {b.get_text()!r}")
    for t, p in boxed:
        x, y = t.get_window_extent(r), p.get_window_extent(r)
        if x.x0 < y.x0 or x.x1 > y.x1 or x.y0 < y.y0 or x.y1 > y.y1:
            print(f"[{name}] SPILL {t.get_text()!r} {x.width / y.width:.2f}w {x.height / y.height:.2f}h")


def save(fig, name, boxed=()):
    check_layout(fig, name, boxed)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


class Canvas:
    """Diagram canvas whose data units are tenths of an inch."""
    def __init__(self, h):
        self.fig = plt.figure(figsize=(W, h))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W * 10); self.ax.set_ylim(0, h * 10); self.ax.axis("off")
        self.boxed = []

    def box(self, x, y, w, h, text, fc="#ffffff", ec=INK, dashed=False, size=7.5, bold_first=True):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", fc=fc, ec=ec,
                           lw=1.0, ls=(0, (4, 2)) if dashed else "-")
        self.ax.add_patch(p)
        lines = text.split("\n")
        step = size * 1.38 / 7.2  # line pitch in canvas units
        top = y + h / 2 + step * (len(lines) - 1) / 2
        for i, line in enumerate(lines):
            t = self.ax.text(x + w / 2, top - i * step, line, ha="center", va="center", fontsize=size,
                             fontweight="bold" if (bold_first and i == 0) else "normal", color=INK)
            self.boxed.append((t, p))

    def arrow(self, a, b, dashed=False, rad=0.0, color=INK):
        self.ax.annotate("", xy=b, xytext=a, arrowprops=dict(
            arrowstyle="-|>", lw=0.9, color=color, shrinkA=0, shrinkB=0, ls=(0, (4, 2)) if dashed else "-",
            connectionstyle=f"arc3,rad={rad}"))

    def label(self, x, y, text, size=7, **kw):
        kw.setdefault("ha", "center"); kw.setdefault("va", "center"); kw.setdefault("color", INK)
        self.ax.text(x, y, text, fontsize=size, **kw)

    def save(self, name):
        save(self.fig, name, self.boxed)


def architecture():
    c = Canvas(4.9)
    c.box(1, 34, 17, 11, "Sensors\n2 × DS18B20, DHT22\n2 soil probes\nMH-Z14A (CO2)\nbench-tested 10 Dec", F_GREEN)
    c.box(23, 34, 17, 11, "Sensor / control board\nNodeMCU-32S\nAUTO control with\nhysteresis\nran on USB 16 Dec", F_GREEN)
    c.box(45, 34, 17, 11, "Relay board\n8 channels, 4 used\nclick test passed\n11 Dec", F_GREEN)
    c.box(45, 17, 17, 12, "Loads\nhumidifier, fans:\nnever tested as loads\npump: bench 15 Dec\ncooler (30 A relay):\ndesigned only", F_ORANGE)
    c.box(1, 2, 17, 11, "Camera board (OFF)\nNodeMCU-32S + DS3231\n2 × ESP32-CAM\nself-test 7 Dec", F_GREY, dashed=True)
    c.box(1, 18, 17, 11, "Laptop software\nmold detection\nlog checker (fyplog)\ncontrol model\nno board link yet", F_BLUE, dashed=True)
    c.box(23, 2, 17, 11, "Grower\nread-only Wi-Fi status\npage from the board\ndesign and mock only", F_GREY, dashed=True)
    c.box(45, 2, 17, 9, "Power\n12 V ≥ 25 A, 5 V buck,\nfuse per load\n(rating still open)", F_ORANGE)
    c.arrow((18, 39.5), (23, 39.5)); c.arrow((40, 39.5), (45, 39.5)); c.label(42.5, 41, "GPIO")
    c.arrow((53.5, 34), (53.5, 29)); c.arrow((53.5, 11), (53.5, 17), dashed=True); c.label(55, 14, "power", ha="left")
    c.arrow((25, 34), (13, 29), dashed=True); c.label(20.5, 31.5, "USB serial log", ha="left")
    c.arrow((9.5, 13), (9.5, 18), dashed=True); c.label(11, 15.5, "photos (planned)", ha="left")
    c.arrow((31.5, 34), (31.5, 13), dashed=True); c.label(33, 23.5, "Wi-Fi", ha="left")
    c.label(31.5, 47.2, "Solid: built (test status in each box).   Dashed: switched off, designed or laptop-only.", size=7.5)
    c.save("v3_01_architecture")


def control_bands():
    fig, axs = plt.subplots(1, 3, figsize=(W, 3.4))
    specs = [  # title, unit, ylim, target, on, off, on_text, off_text
        ("Cooler", "air temperature (°C)", (15, 29), (18, 25), 24, 21, "ON > 24", "OFF ≤ 21"),
        ("Humidifier", "relative humidity (%)", (75, 100), (85, 90), 85, 90, "ON < 85", "OFF ≥ 90"),
        ("Fans (CO2 rule)", "CO2 (ppm)", (400, 1400), (400, 1000), 1000, 800, "ON > 1000", "OFF < 800")]
    for ax, (title, unit, ylim, tgt, on, off, on_t, off_t) in zip(axs, specs):
        ax.axhspan(*tgt, color=GREEN, alpha=0.16, lw=0, label="project target")
        ax.axhline(on, color=RED, lw=1.8, label="switch-ON threshold")
        ax.axhline(off, color=BLUE, lw=1.8, ls="--", label="switch-OFF threshold")
        ax.set_ylim(*ylim); ax.set_xlim(0, 1); ax.set_xticks([])
        ax.set_title(title); ax.set_ylabel(unit, labelpad=2)
        pad = (ylim[1] - ylim[0]) * 0.015
        for v, t, other, col in ((on, on_t, off, RED), (off, off_t, on, BLUE)):
            ax.text(0.5, v + (pad if v > other else -pad), t, ha="center",
                    va="bottom" if v > other else "top", fontsize=7.5, color=col)
    fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", ncol=3)
    fig.text(0.5, 0.115, "Fans also switch ON if RH > 95 %, and stay on until CO2 < 800 ppm and RH < 90 %.",
             ha="center", fontsize=7.5)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.92, bottom=0.2, wspace=0.52)
    save(fig, "v3_02_control_bands")


def state_machine():
    c = Canvas(6.4)
    c.label(31.5, 62.5, "Mode (serial command)", size=8.5, fontweight="bold")
    c.box(5, 52, 15, 7, "AUTO\nstate after boot", F_GREEN)
    c.box(43, 52, 15, 7, "MANUAL\nno rules, no timeout", F_ORANGE)
    c.arrow((20, 57.5), (43, 57.5)); c.label(31.5, 59, "any other non-empty line")
    c.arrow((43, 53.5), (20, 53.5)); c.label(31.5, 52, 'line "A"')
    c.label(31.5, 48, "Actuator rules (run only in AUTO, once per second)", size=8.5, fontweight="bold")
    rows = [("Humidifier", "RH < 85 %", "RH ≥ 90 %, or DHT22 invalid (at once)", "30 s min. between changes"),
            ("Fans", "CO2 > 1000 ppm or RH > 95 %", "CO2 < 800 ppm and RH < 90 %", "30 s min.; CO2 ignored for 3 min"),
            ("Cooler", "T > 24 °C", "T ≤ 21 °C, or no temperature (at once)", "3 min min. ON and OFF"),
            ("Pump", "soil < 60 % and 10 min since last pulse*", "5 s elapsed", "5 s pulse")]
    for i, (name, on, off, note) in enumerate(rows):
        y = 35.5 - i * 10.2
        c.label(1, y + 5, name, size=8, ha="left", fontweight="bold")
        c.label(1, y + 1.8, note.replace("; ", "\n").replace("min. between", "min.\nbetween")
                .replace("min. ON and", "min.\nON and"), size=6.3, ha="left", va="top", color=GREY)
        c.box(14, y, 8, 7, "OFF", F_GREY); c.box(52, y, 8, 7, "ON", F_BLUE)
        c.arrow((22, y + 5.2), (52, y + 5.2)); c.label(37, y + 6.5, on)
        c.arrow((52, y + 1.8), (22, y + 1.8)); c.label(37, y + 0.5, off)
    c.label(31.5, 1.4, "* The lockout is held in RAM, so the first dry reading after any reset pulses at once. "
                       "All relays are OFF at boot.", size=6.5)
    c.save("v3_03_control_state_machine")


def pipeline():
    c = Canvas(4.5)
    w, h = 17, 10
    xs = [2, 23, 44]
    top = [("1  Frame\n640 × 480 RGB,\none per camera", F_GREY), ("2  Linearise\ninverse gamma 2.2", F_BLUE),
           ("3  Reference card\nread white and black,\ncheck card health", F_BLUE)]
    mid = [("6  Fast-change gates\nvs rolling 24 h frame:\nlight, tint, fog, water", F_ORANGE),
           ("5  Sub-cell statistics\n16 px: mean colour,\ngreen pixel fraction", F_BLUE),
           ("4  Two-point correction\ncard units\n(white 1, black 0)", F_BLUE)]
    low = [("7  Rules\nabsolute green rule;\nlocal white brightening", F_GREEN),
           ("8  Regions\nconnected sub-cells,\narea in mm²", F_GREEN),
           ("9  Growth and class\nmm²/day; mushroom\nsplit at fruiting", F_GREEN)]
    for x, (t, f) in zip(xs, top): c.box(x, 33, w, h, t, f)
    for x, (t, f) in zip(xs, mid): c.box(x, 18, w, h, t, f)
    for x, (t, f) in zip(xs, low): c.box(x, 3, w, h, t, f)
    c.arrow((19, 38), (23, 38)); c.arrow((40, 38), (44, 38)); c.arrow((52.5, 33), (52.5, 28))
    c.arrow((44, 23), (40, 23)); c.arrow((23, 23), (19, 23)); c.arrow((10.5, 18), (10.5, 13))
    c.arrow((19, 8), (23, 8)); c.arrow((40, 8), (44, 8))
    c.label(31.5, 0.9, "10  Persistence: CLEAR → WATCH → FLAGGED.   11  Outputs: CSV, annotated image, "
                       "status.json (advisory only).", size=7)
    c.save("v3_04_detector_pipeline")


def protocol_flow():
    c = Canvas(5.3)
    c.box(8, 45, 34, 6.5, "Choose method on validation data\nVAL prototype and dry run; no TEST score computed", F_GREY)
    c.box(8, 35, 34, 6.5, "Freeze protocol\nmethod, splits, seeds, threshold rule, gates", F_BLUE)
    c.box(8, 25, 34, 6.5, "Hash and commit\nSHA-256 of protocol, code, splits and weights", F_BLUE)
    c.box(8, 15, 34, 6.5, "Locked run, scored once\nrefuses on hash mismatch or an earlier locked run", F_ORANGE)
    c.box(8, 5, 34, 6.5, "Saved outputs\nresult.json, per-photo.csv, run.log, SHA256SUMS", F_GREEN)
    for y in (45, 35, 25, 15): c.arrow((25, y), (25, y - 3.5))
    c.box(46, 5, 16, 6.5, "Independent audit\nrecomputes numbers\nfrom saved scores", F_GREEN)
    c.arrow((42, 8.25), (46, 8.25))
    c.box(46, 33, 16, 10.5, "Limits\nnot blind: v3 test\nresults seen first;\ntimestamps are\nself-asserted", "#ffffff", RED, True)
    c.box(46, 17, 16, 9.5, "No re-runs\nno change of threshold,\nseed or N after\nresults are seen", "#ffffff", RED, True)
    c.label(31.5, 2, "Healthy-only proof of concept (15-mold-v3/07-proof-of-concept).", size=7)
    c.save("v3_05_poc_protocol_flow")


def photocheck():
    rows = [("No mold\n4/40", 10.0, 2.8, 23.7, GREY), ("Green mold\n2/57", 3.5, 0.4, 12.1, GREEN),
            ("Dark mold\n4/17", 23.5, 6.8, 49.9, ORANGE), ("All mold\n6/74", 8.1, 3.0, 16.8, RED)]
    fig, ax = plt.subplots(figsize=(W, 3.0))
    for i, (_, v, lo, hi, col) in enumerate(rows):
        ax.bar(i, v, 0.6, color=col)
        ax.errorbar(i, v, yerr=[[v - lo], [hi - v]], color=INK, capsize=4, lw=1)
        ax.text(i + 0.06, hi + 1, f"{v:.1f} %", ha="center", va="bottom")
    ax.set_xticks(range(4), [r[0] for r in rows]); ax.set_ylim(0, 58)
    ax.set_ylabel("photos flagged SUSPECT (%)")
    fig.tight_layout()
    save(fig, "v3_06_photocheck_rates")


def poc_vs_n():
    fig, axs = plt.subplots(1, 2, figsize=(W, 3.1))
    for ax, dom, col, ylim in ((axs[0], "D-ZEN", BLUE, (0.98, 1.002)), (axs[1], "D-MEND", RED, (0.45, 0.9))):
        d = RES["domains"][dom]
        for i, n in enumerate(("20", "50", "all")):
            seeds = list(d["per_N"][n]["seeds"].values())
            for j, s in enumerate(seeds):
                m = s["all"]; x = i + (j - (len(seeds) - 1) / 2) * 0.13
                ax.errorbar(x, m["auc"], yerr=[[m["auc"] - m["auc_lo"]], [m["auc_hi"] - m["auc"]]],
                            fmt="o", ms=3.5, color=col, capsize=2, lw=0.9)
        ax.set_xticks(range(3), ["20", "50", f"all ({d['n_train_healthy_photos']})"])
        ax.set_xlim(-0.55, 2.55); ax.set_ylim(*ylim); ax.set_xlabel("healthy photos in bank, N")
        ax.set_title(f"{dom}: {'PASS' if dom == 'D-ZEN' else 'FAIL'}")
    axs[0].set_ylabel("cluster AUC [95 % CI]")
    axs[1].axhline(0.85, color=INK, ls="--", lw=0.9); axs[1].text(-0.45, 0.86, "AUC gate 0.85", fontsize=7.5)
    axs[0].text(-0.45, 0.981, "zoomed axis; gate 0.85 is far below", fontsize=7, color=GREY)
    fig.tight_layout(w_pad=2)
    save(fig, "v3_07_poc_auc_vs_n")


def cluster_scores(dom):
    groups = defaultdict(list)
    with open(POC / "per-photo.csv", newline="") as f:
        for r in csv.DictReader(f):
            if (r["domain_or_control"], r["N"], r["seed"], r["split"]) == (dom, "all", "0", "TEST"):
                groups[(r["cluster_key"], r["cls"] != "healthy")].append(float(r["score"]))
    neg = [sum(v) / len(v) for (_, p), v in groups.items() if not p]
    pos = [sum(v) / len(v) for (_, p), v in groups.items() if p]
    ref = RES["domains"][dom]["per_N"]["all"]["seeds"]["0"]["all"]
    auc = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))
    assert abs(auc - ref["auc"]) < 1e-6, (dom, auc, ref["auc"])
    assert sum(p > ref["threshold"] for p in pos) == ref["recall"]["k"]
    assert sum(n > ref["threshold"] for n in neg) == ref["false_alarm"]["k"]
    return neg, pos, ref


def histograms_and_roc():
    data = {d: cluster_scores(d) for d in ("D-ZEN", "D-MEND")}
    fig, axs = plt.subplots(2, 1, figsize=(W, 4.4))
    for ax, (dom, (neg, pos, ref)) in zip(axs, data.items()):
        lo, hi = min(neg + pos), max(neg + pos)
        bins = [lo + (hi - lo) * i / 45 for i in range(46)]
        for vals, col, lab, style in ((neg, BLUE, f"healthy (n = {len(neg)})", None),
                                      (pos, ORANGE, f"diseased (n = {len(pos)})", "///")):
            ax.hist(vals, bins, weights=[1 / len(vals)] * len(vals), color=col, alpha=0.6, label=lab,
                    hatch=style, edgecolor=col)
        ax.axvline(ref["threshold"], color=INK, ls="--", lw=1.1, label=f"threshold {ref['threshold']:.2f}")
        ax.set_title(f"{dom}: recall {ref['recall']['k']}/{ref['recall']['n']}, "
                     f"false alarm {ref['false_alarm']['k']}/{ref['false_alarm']['n']}")
        ax.set_ylabel("share of class"); ax.legend(loc="upper right")
    axs[1].set_xlabel("cluster anomaly score (distance to healthy memory bank)")
    fig.tight_layout()
    save(fig, "v3_08_poc_score_histograms")

    fig, ax = plt.subplots(figsize=(W * 0.7, 3.9))
    for (dom, (neg, pos, ref)), col, ls in zip(data.items(), (BLUE, RED), ("-", "-.")):
        ts = [float("inf")] + sorted(set(neg + pos), reverse=True) + [float("-inf")]
        ax.plot([sum(n > t for n in neg) / len(neg) for t in ts],
                [sum(p > t for p in pos) / len(pos) for t in ts], color=col, ls=ls, lw=1.6,
                label=f"{dom}: AUC {ref['auc']:.3f} [{ref['auc_lo']:.3f}, {ref['auc_hi']:.3f}]")
        fa, rc = ref["false_alarm"], ref["recall"]
        ax.errorbar(fa["rate"], rc["rate"], xerr=[[fa["rate"] - fa["lo"]], [fa["hi"] - fa["rate"]]],
                    yerr=[[rc["rate"] - rc["lo"]], [rc["hi"] - rc["rate"]]], fmt="o", ms=5, color=col, capsize=3)
    ax.plot([0, 1], [0, 1], color=GREY, ls=":", lw=1, label="chance")
    ax.set_xlim(-0.02, 1); ax.set_ylim(0, 1.03); ax.set_aspect("equal")
    ax.set_xlabel("false-alarm rate (healthy clusters)"); ax.set_ylabel("recall (diseased clusters)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    save(fig, "v3_09_poc_roc")


def results_summary():
    rows = [  # label, auc, lo, hi, verdict, note  (FINAL-REPORT.md, POC-REPORT.md, THESIS Table 8)
        ("v2.2 photo check, HF", 0.598, 0.477, 0.693, "NO SEPARATION", ""),
        ("v3 CNN, Zenodo (in-domain)", 1.000, 1.000, 1.000, "PASS †", ""),
        ("v3 CNN, Mendeley (cross-domain)", 0.625, 0.548, 0.699, "FAIL", ""),
        ("v3 CNN, Mendeley (seen domain)", 0.893, 0.843, 0.937, "FAIL", "recall 0.71"),
        ("v3 CNN, HF", None, None, None, "INCONCLUSIVE", "4 + 5 clusters"),
        ("v3 CNN, M18K healthy", None, None, None, "FAIL", "95.6 % photos flagged"),
        ("Healthy-only, Zenodo", 0.999, 0.998, 1.000, "PASS", ""),
        ("Healthy-only, Mendeley", 0.782, 0.717, 0.843, "FAIL", ""),
        ("Healthy-only, HF", 0.35, 0.00, 0.75, "INCONCLUSIVE", ""),
        ("Healthy-only, M18K healthy", None, None, None, "NOT MET ‡", "35/45 photos flagged"),
        ("Control: Zenodo bank on Mendeley", 0.43, 0.35, 0.50, "control", ""),
        ("Control: Mendeley bank on Zenodo", 0.82, 0.79, 0.84, "control", "")]
    style = {"PASS": (GREEN, "o"), "PASS †": (GREEN, "o"), "FAIL": (RED, "X"), "NO SEPARATION": (RED, "X"),
             "INCONCLUSIVE": (GREY, "s"), "control": (PURPLE, "D"), "NOT MET ‡": (RED, "X")}
    fig = plt.figure(figsize=(W, 4.6))
    ax = fig.add_axes([0.34, 0.2, 0.46, 0.77])
    for i, (lab, v, lo, hi, verdict, note) in enumerate(rows):
        col, mk = style[verdict]
        if v is None:
            ax.text(0.02, i, (f"AUC not reported: {note}" if "clusters" in note else f"no AUC: {note}"), va="center", fontsize=7, color=GREY)
        else:
            ax.errorbar(v, i, xerr=[[v - lo], [hi - v]], fmt=mk, color=col, ms=5, capsize=3, lw=1)
        ax.text(1.06, i, verdict, va="center", fontsize=7.5, fontweight="bold", color=col, clip_on=False)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=7.5)
    ax.set_ylim(len(rows) - 0.4, -0.6); ax.set_xlim(0, 1.04)
    for y in (0.5, 5.5, 9.5): ax.axhline(y, color="#cccccc", lw=0.8)
    ax.axvline(0.5, color=GREY, ls=":", lw=1); ax.axvline(0.85, color=INK, ls="--", lw=0.9)
    ax.set_xlabel("cluster AUC [95 % CI]   (dotted: chance; dashed: gate 0.85)")
    fig.text(0.01, 0.015, "Verdicts apply all pre-registered gates, not AUC alone. v3 overall: NOT PASSED. The v2.2 check "
             "had no AUC gate.\n† point estimates; false-alarm upper bound 0.115 > 0.10; shortcut warning.   "
             "‡ 15 % line, reported but not a gate.", fontsize=6.6)
    save(fig, "v3_10_results_summary")


def recall_false_alarm():
    def poc(dom):
        m = RES["domains"][dom]["per_N"]["all"]["seeds"]["0"]["all"]
        return [(m[k]["rate"], m[k]["lo"], m[k]["hi"]) for k in ("recall", "false_alarm")]
    z, md = poc("D-ZEN"), poc("D-MEND")
    groups = ["v3 CNN\nZenodo", "v3 CNN\nMendeley\ncross", "v3 CNN\nMendeley\nseen", "Healthy-only\nZenodo",
              "Healthy-only\nMendeley"]
    recall = [(1.000, 0.994, 1.000), (0.852, 0.778, 0.908), (0.711, 0.624, 0.788), z[0], md[0]]
    fa = [(0.066, 0.033, 0.115), (0.820, 0.725, 0.894), (0.090, 0.040, 0.169), z[1], md[1]]
    fig, axs = plt.subplots(2, 1, figsize=(W, 4.3), sharex=True)
    for ax, vals, col, lab, gate, gt in ((axs[0], recall, BLUE, "recall", 0.75, "gate: ≥ 0.75"),
                                         (axs[1], fa, ORANGE, "false-alarm rate", 0.20, "gate: ≤ 0.20")):
        for i, (v, lo, hi) in enumerate(vals):
            ax.bar(i, v, 0.55, color=col)
            if lo is not None:
                ax.errorbar(i, v, yerr=[[v - lo], [hi - v]], color=INK, capsize=4, lw=1)
            ax.text(i + 0.31, v, f"{v:.2f}", va="center", fontsize=7.5)
        ax.axhline(gate, color=INK, ls="--", lw=0.9)
        ax.set_ylim(0, 1.08); ax.set_ylabel(lab); ax.set_xlim(-0.5, 4.75); ax.set_title(gt, loc="right", fontsize=7.5)
    axs[1].set_xticks(range(5), groups, fontsize=7.5)
    fig.tight_layout()
    save(fig, "v3_11_recall_false_alarm")


for fn in (architecture, control_bands, state_machine, pipeline, protocol_flow, photocheck, poc_vs_n,
           histograms_and_roc, results_summary, recall_false_alarm):
    fn()
print("done")
