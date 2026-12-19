"""Build the fan test graph from a saved Serial Monitor log.

Usage: python fans_graph.py <serial_log.txt> <output_folder>
Reads the ALL,...rh=.. and CTRL,...hum=.. lines (one pair every 5 s) and writes
"fans test graph.png" and ".pdf": CO2 over time, with the fan ON
periods shaded and the 1000 / 800 ppm thresholds marked.
Run it only after the bench test, on the log copied from the Serial Monitor.
"""
import re, sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

log, out = sys.argv[1], sys.argv[2]
t, rh, hum = [], [], []
last_rh = None
for line in open(log, encoding="utf-8", errors="ignore"):
    m = re.search(r"ALL,.*co2=([\d]+|ERR)", line)
    if m:
        last_rh = None if m.group(1) == "ERR" else float(m.group(1))
        continue
    m = re.search(r"CTRL,.*fan=(\d)", line)
    if m:
        t.append(len(t) * 5 / 60.0)          # one summary pair every 5 s -> minutes
        rh.append(last_rh)
        hum.append(int(m.group(1)))

fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(t, [r if r is not None else float("nan") for r in rh], color="#1f4e79", lw=1.6, label="CO2 (MH-Z14A)")
for i in range(len(t) - 1):
    if hum[i]:
        ax.axvspan(t[i], t[i + 1], color="#9dc3e6", alpha=0.45, lw=0)
ax.axhline(1000, color="#c00000", ls="--", lw=1, label="Demand ON above 1000 ppm")
ax.axhline(800, color="#548235", ls="--", lw=1, label="Demand OFF below 800 ppm")
ax.fill_between([], [], color="#9dc3e6", alpha=0.45, label="Fans ON")
ax.set_xlabel("Time (min)"); ax.set_ylabel("CO2 (ppm)")
ax.set_title("Chamber fan test: CO2 and relay CH2 state")
ax.grid(alpha=0.3); ax.legend(loc="lower right", fontsize=8)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(out, "fans test graph." + ext), dpi=200)
print("wrote fans test graph.png / .pdf")
