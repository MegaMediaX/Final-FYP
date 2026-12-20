"""Build the humidifier test graph from a saved Serial Monitor log.

Usage: python humidifier_graph.py <serial_log.txt> <output_folder>
Reads the ALL,...rh=.. and CTRL,...hum=.. lines (one pair every 5 s) and writes
"humidifier test graph.png" and ".pdf": RH over time, with the humidifier ON
periods shaded and the 85 % / 90 % thresholds marked.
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
    m = re.search(r"ALL,.*rh=([\d.]+|ERR)", line)
    if m:
        last_rh = None if m.group(1) == "ERR" else float(m.group(1))
        continue
    m = re.search(r"CTRL,.*hum=(\d)", line)
    if m:
        t.append(len(t) * 5 / 60.0)          # one summary pair every 5 s -> minutes
        rh.append(last_rh)
        hum.append(int(m.group(1)))

fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(t, [r if r is not None else float("nan") for r in rh], color="#1f4e79", lw=1.6, label="Air RH (DHT22)")
for i in range(len(t) - 1):
    if hum[i]:
        ax.axvspan(t[i], t[i + 1], color="#9dc3e6", alpha=0.45, lw=0)
ax.axhline(85, color="#c00000", ls="--", lw=1, label="ON below 85 %")
ax.axhline(90, color="#548235", ls="--", lw=1, label="OFF at 90 %")
ax.fill_between([], [], color="#9dc3e6", alpha=0.45, label="Humidifier ON")
ax.set_xlabel("Time (min)"); ax.set_ylabel("Relative humidity (%)")
ax.set_title("Humidifier automatic control test: chamber RH and relay CH1 state")
ax.grid(alpha=0.3); ax.legend(loc="lower right", fontsize=8)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(out, "humidifier test graph." + ext), dpi=200)
print("wrote humidifier test graph.png / .pdf")
