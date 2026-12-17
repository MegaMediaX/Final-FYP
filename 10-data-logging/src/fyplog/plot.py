"""PNG plots (matplotlib, Agg backend, no display needed)."""
from pathlib import Path

from .targets import Targets

NAN = float("nan")
RELAYS = [("fan", "Fans", "tab:blue"), ("hum", "Humidifier", "tab:cyan"),
          ("cool", "Cooler", "tab:red"), ("pump", "Pump", "tab:green")]


def _load_pyplot():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("matplotlib is required for plots (pip install matplotlib) "
                           "or run with --no-plots") from exc
    return plt


def _flat(axes):
    return axes.ravel().tolist() if hasattr(axes, "ravel") else list(axes)


def _num(values):
    return [NAN if v is None else float(v) for v in values]


def _runs(xs, vals):
    """(start, width) for each run of consecutive samples with value 1."""
    out, i, n = [], 0, len(xs)
    while i < n:
        if vals[i] != 1:
            i += 1
            continue
        j = i
        while j + 1 < n and vals[j + 1] == 1:
            j += 1
        end = xs[j + 1] if j + 1 < n else xs[j] + (xs[j] - xs[j - 1] if j > 0 else 5.0)
        out.append((xs[i], end - xs[i]))
        i = j + 1
    return out


def _axis_unit(rows):
    span = rows[-1]["t_s"] - rows[0]["t_s"]
    return (3600.0, "time (h)") if span >= 7200 else (60.0, "time (min)")


def _boot_lines(ax, rows, xs):
    for i in range(1, len(rows)):
        if rows[i]["boot"] != rows[i - 1]["boot"]:
            ax.axvline(xs[i], color="k", linestyle=":", linewidth=1)


def _overview(plt, rows, xs, label, tg):
    fig, axes = plt.subplots(4, 1, sharex=True, figsize=(11, 9), squeeze=False)
    ax_t, ax_rh, ax_co2, ax_soil = _flat(axes)
    col = lambda k: _num([r[k] for r in rows])
    for key, c in (("t1", "tab:orange"), ("t2", "tab:brown"), ("tavg", "tab:gray"), ("airT", "tab:red")):
        ax_t.plot(xs, col(key), label=key, color=c, linewidth=1.2 if key == "airT" else 0.8)
    ax_t.axhspan(tg.t_min, tg.t_max, color="tab:green", alpha=0.12, label="target 18-25 C")
    ax_t.set_ylabel("temperature (C)")
    ax_rh.plot(xs, col("rh"), color="tab:blue", label="RH")
    ax_rh.axhspan(tg.rh_min, tg.rh_max, color="tab:green", alpha=0.12, label="target 85-90 %")
    ax_rh.set_ylabel("RH (%)")
    ax_co2.plot(xs, col("co2"), color="tab:purple", label="CO2")
    ax_co2.axhline(tg.co2_max, color="tab:red", linestyle="--", label="1000 ppm")
    ax_co2.axhline(tg.co2_fan_off, color="tab:orange", linestyle="--", label="800 ppm")
    warm = [(x, r) for x, r in zip(xs, rows) if r["co2warm"] == 1]
    for x, _ in warm[:1]:
        ax_co2.axvline(x, color="gray", linestyle="-.", label="CO2 warm-up starts")
    ax_co2.set_ylabel("CO2 (ppm)")
    for key, c in (("soil1", "tab:olive"), ("soil2", "tab:green"), ("soil", "k")):
        ax_soil.plot(xs, col(key), label=key, color=c, linewidth=1.0)
    ax_soil.axhline(tg.soil_pump_on, color="tab:red", linestyle="--", label="pump below 60 %")
    ax_soil.set_ylabel("soil (%)")
    ax_soil.set_xlabel(label)
    for ax in (ax_t, ax_rh, ax_co2, ax_soil):
        _boot_lines(ax, rows, xs)
        ax.grid(alpha=0.3)
        ax.legend(loc="upper right", fontsize=7)
    fig.suptitle("Sensor board log overview (dotted line = reset)")
    fig.tight_layout()
    return fig


def _relays(plt, rows, xs, label):
    fig, axes = plt.subplots(len(RELAYS) + 1, 1, sharex=True, figsize=(11, 5), squeeze=False)
    axs = _flat(axes)
    for ax, (key, title, color) in zip(axs, RELAYS):
        ax.broken_barh(_runs(xs, [r[key] for r in rows]), (0, 1), facecolors=color)
        ax.set_ylabel(title, rotation=0, labelpad=40, fontsize=8)
        ax.set_yticks([])
        ax.set_xlim(xs[0], xs[-1] + (xs[-1] - xs[0]) / max(len(xs), 1))
    manual = [1 if r["mode"] == "MANUAL" else 0 for r in rows]
    axs[-1].broken_barh(_runs(xs, manual), (0, 1), facecolors="tab:orange")
    axs[-1].set_ylabel("MANUAL", rotation=0, labelpad=40, fontsize=8)
    axs[-1].set_yticks([])
    axs[-1].set_xlabel(label)
    for ax in axs:
        _boot_lines(ax, rows, xs)
    fig.suptitle("Relay states (bar = ON) and mode")
    fig.tight_layout()
    return fig


def make_plots(table, outdir, plt=None, tg=Targets()):
    """Write overview.png and relays.png into outdir. Returns the written paths."""
    rows = table.rows
    if not rows:
        return []
    plt = plt or _load_pyplot()
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    scale, label = _axis_unit(rows)
    xs = [r["t_s"] / scale for r in rows]
    paths = []
    for name, fig in (("overview.png", _overview(plt, rows, xs, label, tg)),
                      ("relays.png", _relays(plt, rows, xs, label))):
        fig.savefig(out / name, dpi=110)
        plt.close(fig)
        paths.append(out / name)
    return paths
