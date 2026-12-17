"""v2 evaluation harness (design-v2 section 8): event-level metrics with exact intervals, tune/test by camera.

    python evaluate2.py --config cfg.yaml [--frozen-hash SHA256] [--data DIR] [--runs DIR] [--reuse]

Data layout (from `python -m synth.generate_v2 --scenario all --out DIR`): DIR/<CAM>/<scenario>/...
For every camera x scenario the molddet2 CLI is run exactly as in design-v2:

    python -m molddet2.run --config CFG --frames DATA/<CAM>/<scenario> --out RUNS/<CAM>/<scenario>

and the frame log RUNS/.../log/<CAM>_frames.csv (columns timestamp, file, frame_status, system_status,
alarm_latched; same file name as v1) is read. An ALARM episode = a run of identical `ALARM_*` system_status
values. A status.json is not needed for scoring (it is only the final state), but must exist if --strict-status.

Metrics (never pooled across cameras):
  * per-event detection rate k/n with exact two-sided Clopper-Pearson 95 % CI and one-sided 95 % lower bound,
    per (substrate, speed), per start position, per speed, overall;
  * detection delay (hours from the first frame whose truth area reaches A_min to the first alarm episode);
  * false alarms per week on the 17-day no-mold run (episodes / camera-weeks) with exact Poisson CIs;
  * CAM1 = tune, CAM2 = test (roles overridable); the config SHA-256 is printed and can be enforced.
Plus a v1-vs-v2 comparison on the original nine scenarios (04-tests-and-results/synthetic).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import math
import os
import pathlib
import subprocess
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE.parent / "04-tests-and-results"
ENGINE_MODULES = {"molddet2": "molddet2.run", "molddet": "molddet.run"}
V1_SCENARIOS = ("clean_baseline", "green_slow", "green_fast", "cobweb", "lighting_drift_only", "fog_only",
                "watering_only", "mushroom_growth_only", "mixed")
EXPECTED_ALARM = {"green": "ALARM_GREEN", "teal": "ALARM_GREEN", "cobweb": "ALARM_WHITE"}


# ------------------------------------------------------------------------------------------ exact statistics
def _binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k), X ~ Bin(n, p)."""
    if k <= 0:
        return 1.0
    return float(sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def _bisect(f, lo, hi, iters=200):
    """Root of a monotone f on [lo, hi] with f(lo) and f(hi) of opposite sign."""
    flo = f(lo)
    for _ in range(iters):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def _check_kn(k, n):
    if not (0 <= k <= n) or n < 0:
        raise ValueError(f"need 0 <= k <= n, got k={k}, n={n}")


def cp_lower(k: int, n: int, conf: float = 0.95) -> float:
    """One-sided exact (Clopper-Pearson) lower bound with coverage `conf`."""
    _check_kn(k, n)
    if k == 0:
        return 0.0
    return _bisect(lambda p: _binom_sf(k, n, p) - (1 - conf), 0.0, 1.0)


def cp_upper(k: int, n: int, conf: float = 0.95) -> float:
    _check_kn(k, n)
    if k == n:
        return 1.0
    return _bisect(lambda p: _binom_sf(k + 1, n, p) - conf, 0.0, 1.0)


def cp_interval(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Two-sided exact interval."""
    _check_kn(k, n)
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else _bisect(lambda p: _binom_sf(k, n, p) - a, 0.0, 1.0)
    hi = 1.0 if k == n else _bisect(lambda p: _binom_sf(k + 1, n, p) - (1 - a), 0.0, 1.0)
    return lo, hi


def _pois_cdf(k: int, lam: float) -> float:
    return float(sum(math.exp(-lam + i * math.log(lam) - math.lgamma(i + 1)) for i in range(k + 1))) if lam > 0 else 1.0


def poisson_upper(k: int, conf: float = 0.95) -> float:
    """One-sided exact upper bound on the Poisson mean: P(X <= k; lam) = 1 - conf."""
    return _bisect(lambda lam: _pois_cdf(k, lam) - (1 - conf), 1e-12, 10.0 + 10 * k + 50)


def poisson_interval(k: int, conf: float = 0.95) -> tuple[float, float]:
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else _bisect(lambda lam: (1 - _pois_cdf(k - 1, lam)) - a, 1e-12, 10.0 + 10 * k + 50)
    hi = _bisect(lambda lam: _pois_cdf(k, lam) - a, 1e-12, 10.0 + 10 * k + 50)
    return lo, hi


def false_alarm_rate(episodes: int, camera_weeks: float) -> dict:
    if camera_weeks <= 0:
        raise ValueError("camera_weeks must be positive")
    lo, hi = poisson_interval(episodes)
    return {"episodes": episodes, "camera_weeks": camera_weeks, "per_week": episodes / camera_weeks,
            "ci_per_week": (lo / camera_weeks, hi / camera_weeks),
            "upper95_per_week": poisson_upper(episodes) / camera_weeks}


# ------------------------------------------------------------------------------------------ run outputs
def load_frame_log(run_dir: str, camera: str) -> list[dict]:
    p = pathlib.Path(run_dir) / "log" / f"{camera}_frames.csv"
    if not p.is_file():
        cands = sorted(glob.glob(str(pathlib.Path(run_dir) / "**" / f"{camera}*frames*.csv"), recursive=True))
        if not cands:
            raise FileNotFoundError(f"no frame log for {camera} under {run_dir}")
        p = pathlib.Path(cands[0])
    rows = []
    with p.open(newline="") as fh:
        for r in csv.DictReader(fh):
            try:
                ts = dt.datetime.fromisoformat(r["timestamp"])
            except (KeyError, ValueError):
                continue
            rows.append({"timestamp": ts, "file": r.get("file", ""), "system_status": (r.get("system_status") or "").strip(),
                         "frame_status": (r.get("frame_status") or "").strip(),
                         # v3 additions (extra keys only; v2/v2b scoring ignores them)
                         "reanchored": (r.get("reanchored") or "0").strip() in ("1", "True", "true"),
                         "message": r.get("message") or "", "ref_age": (r.get("reference_age_h") or "").strip(),
                         "ok_share": r.get("ok_share_24h") or ""})
    rows.sort(key=lambda r: r["timestamp"])
    return rows


def alarm_episodes(rows: list[dict]) -> list[dict]:
    """Runs of identical ALARM_* status; each run is one episode (start index, time, status)."""
    eps, prev = [], ""
    for i, r in enumerate(rows):
        s = r["system_status"]
        if s.startswith("ALARM") and s != prev:
            eps.append({"index": i, "timestamp": r["timestamp"], "status": s, "file": r["file"]})
        prev = s
    return eps


def score_sequence(gt: dict, rows: list[dict], a_min: int = 600) -> dict:
    """Score one run against its ground truth (v1 or v2 format)."""
    idx_of = {f["file"]: f["frame"] for f in gt["frames"]}
    for i, r in enumerate(rows):          # align by file name when present, else by position
        r["gt_index"] = idx_of.get(r["file"], i)
    by_idx = {r["gt_index"]: r for r in rows}
    eps = alarm_episodes(rows)
    for e in eps:
        e["gt_index"] = rows[e["index"]]["gt_index"]
    cadence = float(gt.get("cadence_h", 1.0))
    events = gt.get("events", [])
    first_start = min((e["start"] for e in events), default=None)
    fa = [e for e in eps if first_start is None or e["gt_index"] < first_start]
    out_events = []
    multi = len(events) > 1
    for ev in events:
        onset_map = ev.get("onset_frame")
        onset = ev["start"] if onset_map is None else onset_map.get(str(a_min))
        want = EXPECTED_ALARM.get(ev["type"])
        hits = [e for e in eps if e["gt_index"] >= ev["start"] and (not multi or e["status"] == want)]
        first = hits[0] if hits else None
        row = {"type": ev["type"], "substrate": ev.get("substrate"), "speed_mm_day": ev.get("speed_mm_day"),
               "position": ev.get("position"), "start": ev["start"], "onset_frame": onset,
               "evaluable": onset is not None, "detected": first is not None,
               "type_match": None if first is None else first["status"] == want, "delay_h": None}
        if first is not None and onset is not None and onset in by_idx:
            row["delay_h"] = (first["timestamp"] - by_idx[onset]["timestamp"]).total_seconds() / 3600.0
        elif first is not None and onset is not None:
            row["delay_h"] = (first["gt_index"] - onset) * cadence
        out_events.append(row)
    return {"events": out_events, "false_alarm_episodes": len(fa), "alarm_episodes": len(eps),
            "camera_weeks": len(rows) * cadence / 168.0, "frames": len(rows)}


# ------------------------------------------------------------------------------------------ aggregation
def _rate(k: int, n: int) -> dict:
    if n == 0:
        return {"k": 0, "n": 0, "rate": None, "ci": None, "lower95": None}
    return {"k": k, "n": n, "rate": k / n, "ci": cp_interval(k, n), "lower95": cp_lower(k, n)}


def _delay_stats(d: list[float]) -> dict | None:
    if not d:
        return None
    a = np.asarray(d, float)
    return {"n": len(d), "min": float(a.min()), "p25": float(np.percentile(a, 25)), "median": float(np.median(a)),
            "p75": float(np.percentile(a, 75)), "max": float(a.max())}


def _group(evs: list[dict]) -> dict:
    g = _rate(sum(e["detected"] for e in evs), len(evs))
    g["delay"] = _delay_stats([e["delay_h"] for e in evs if e["delay_h"] is not None])
    return g


def summarise_events(events: list[dict]) -> dict:
    ev = [e for e in events if e.get("evaluable", True)]
    out = {"overall": _group(ev), "by_group": {}, "by_position": {}, "by_speed": {}, "by_substrate": {},
           "position_spread_h": {}, "not_evaluable": len(events) - len(ev)}
    def bucket(key_fn):
        d: dict[str, list] = {}
        for e in ev:
            d.setdefault(key_fn(e), []).append(e)
        return d
    out["by_group"] = {k: _group(v) for k, v in sorted(bucket(lambda e: f"{e['substrate']}|{e['speed_mm_day']}").items())}
    out["by_position"] = {k: _group(v) for k, v in sorted(bucket(lambda e: str(e["position"])).items())}
    out["by_speed"] = {k: _group(v) for k, v in sorted(bucket(lambda e: str(e["speed_mm_day"])).items(), key=lambda kv: float(kv[0]) if kv[0] != "None" else 0)}
    out["by_substrate"] = {k: _group(v) for k, v in sorted(bucket(lambda e: str(e["substrate"])).items())}
    for k, v in bucket(lambda e: f"{e['substrate']}|{e['speed_mm_day']}").items():
        d = [e["delay_h"] for e in v if e["delay_h"] is not None]
        if len(d) >= 2:
            out["position_spread_h"][k] = max(d) - min(d)
    return out


# ------------------------------------------------------------------------------------------ running engines
def _engine_available(engine: str) -> bool:
    return subprocess.run([sys.executable, "-c", f"import importlib.util as u,sys;sys.exit(0 if u.find_spec('{engine}') else 1)"],
                       cwd=HERE).returncode == 0


def require_engine(engine: str) -> None:
    if not _engine_available(engine):
        raise SystemExit(f"engine package '{engine}' is not importable from {HERE}; build it first or use --reuse "
                         f"with existing outputs")


def run_engine(engine: str, cfg: str | None, frames: str, out: str, extra: list[str] | None = None) -> None:
    cmd = [sys.executable, "-m", ENGINE_MODULES[engine]]
    if cfg:
        cmd += ["--config", cfg]
    cmd += ["--frames", frames, "--out", out] + (extra or [])
    if engine == "molddet":
        cmd.append("--no-images")
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed ({r.returncode}):\n{r.stderr[-2000:]}")


def sha256_file(path: str) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def check_frozen(cfg_path: str, expected: str | None) -> str:
    h = sha256_file(cfg_path)
    if expected and h != expected.lower():
        raise SystemExit(f"config hash mismatch: {h} != frozen {expected}. Refusing to evaluate a re-tuned config.")
    return h


def _deep_update(base: dict, over: dict) -> dict:
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v
    return base


def config_for_camera(cfg: str | None, cam: str, dest_dir: pathlib.Path, overlay: str | None = None) -> str | None:
    """Per-camera derived config. The engine only reads `input.cameras` listed in its config, and the reference card
    sits at different pixels per camera (v2b data: CAMn/card_rects.yaml, same key names as the config). The derived
    copy differs from the frozen config only in `input.cameras` and the card/grid keys of the overlay; the hash is
    always taken on the original frozen file. (v2b change, logged in tuning-log.md.)"""
    import yaml
    d: dict = {}
    if cfg:
        text = pathlib.Path(cfg).read_text()
        d = (json.loads(text) if str(cfg).endswith(".json") else yaml.safe_load(text)) or {}
    if overlay is None:
        if cam in (d.get("input", {}) or {}).get("cameras", ["CAM1"] if cfg is None else []) and cfg:
            return cfg
        if cfg is None and cam == "CAM1":
            return None
    d = json.loads(json.dumps(d))
    if overlay is not None:
        _deep_update(d, yaml.safe_load(pathlib.Path(overlay).read_text()) or {})
    d.setdefault("input", {})["cameras"] = [cam]
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / f"{pathlib.Path(cfg).stem if cfg else 'defaults'}_{cam}.yaml"
    out.write_text(yaml.safe_dump(d, sort_keys=False))
    return str(out)


def _scenarios_in(data_cam: pathlib.Path, only: str | None) -> list[str]:
    ns = sorted(p.name for p in data_cam.iterdir() if (p / "ground_truth.json").is_file())
    return [n for n in ns if not only or only in n]


def evaluate_camera(data: pathlib.Path, runs: pathlib.Path, cam: str, engine: str, cfg: str | None, reuse: bool,
                    a_min: int, only: str | None, extra: list[str], card_rects: str | None = None,
                    events_name: str | None = None, jobs: int = 1) -> dict:
    """card_rects: file name under data/CAM (e.g. card_rects.yaml) merged into the per-camera config.
    events_name: file name inside each scenario folder passed as --events (e.g. events_no_casing.csv)."""
    import concurrent.futures as cf
    nomold, events, per = [], [], {}
    overlay = str(data / cam / card_rects) if card_rects else None
    cfg = config_for_camera(cfg, cam, runs / "_configs", overlay) if not reuse else cfg
    names = _scenarios_in(data / cam, only)

    def one(name):
        sdir, rdir = data / cam / name, runs / cam / name
        if not reuse:
            ex = list(extra) + (["--events", str(sdir / events_name)] if events_name else [])
            run_engine(engine, cfg, str(sdir), str(rdir), ex)
        gt = json.loads((sdir / "ground_truth.json").read_text())
        return name, gt, score_sequence(gt, load_frame_log(str(rdir), cam), a_min)

    with cf.ThreadPoolExecutor(max(1, jobs)) as ex_:
        results = list(ex_.map(one, names))
    for name, gt, sc in results:
        per[name] = sc
        if gt.get("no_mold"):
            nomold.append({"scenario": name, **sc})
        else:
            events += sc["events"]
    return {"nomold": nomold, "events": events, "scenarios": per}


# ------------------------------------------------------------------------------------------ v1 vs v2
def compare_v1_v2(v1_data: pathlib.Path, runs: pathlib.Path, v1_cfg: str | None, v2_cfg: str | None, reuse: bool,
                  extra2: list[str], a_min: int = 600) -> dict:
    out = {}
    for name in V1_SCENARIOS:
        d = v1_data / name
        if not (d / "ground_truth.json").is_file():
            continue
        gt = json.loads((d / "ground_truth.json").read_text())
        row = {}
        for engine, cfg, extra in (("molddet", v1_cfg, []), ("molddet2", v2_cfg, extra2)):
            rdir = runs / "v1-vs-v2" / engine / name
            if not reuse:
                run_engine(engine, cfg, str(d), str(rdir), extra)
            row[engine] = score_sequence(gt, load_frame_log(str(rdir), "CAM1"), a_min)
        out[name] = row
    return out


# ------------------------------------------------------------------------------------------ report
def _f(v, nd=2):
    return "n/a" if v is None else f"{v:.{nd}f}"


def _ci(g):
    return "n/a" if g["ci"] is None else f"[{g['ci'][0]:.2f}, {g['ci'][1]:.2f}]"


def _delay(g):
    d = g["delay"]
    return "n/a" if d is None else f"{d['median']:.0f} ({d['min']:.0f}-{d['max']:.0f}, n={d['n']})"


def _rate_table(title: str, groups: dict) -> list[str]:
    out = [f"| {title} | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |",
           "|---|---|---|---|---|---|"]
    for k, g in groups.items():
        out.append(f"| {k.replace('|', ' @ ')} | {g['k']}/{g['n']} | {_f(g['rate'])} | {_ci(g)} | {_f(g['lower95'])} | {_delay(g)} |")
    return out


def render_report(res: dict, engine: str, cfg_path: str | None, a_min: int, roles: dict, v1_cmp: dict | None = None) -> str:
    h = sha256_file(cfg_path) if cfg_path and os.path.isfile(cfg_path) else "none (engine defaults)"
    md = ["# Synthetic v2 evaluation", "",
          f"Engine `{engine}`; generated {dt.date.today()} by `03-code/evaluate2.py`. Config `{cfg_path or 'defaults'}`, "
          f"SHA-256 `{h}`. Delay is measured from the first frame whose true mold area reaches A_min = {a_min} mm2.", "",
          "**Rung 1 evidence only (design-v2 8.1):** synthetic data verifies logic; it says nothing about real mold, "
          "real fog or real false-alarm rates. Cameras are not pooled: CAM1 is the tuning stream, CAM2 the test stream, "
          "and CAM2 results are only meaningful if the config was frozen (hash above) before CAM2 was looked at.", ""]
    for cam, r in res.items():
        role = roles.get(cam, "")
        md += [f"## {cam} ({role})" if role else f"## {cam}", ""]
        weeks = sum(s["camera_weeks"] for s in r["nomold"])
        eps = sum(s["false_alarm_episodes"] for s in r["nomold"])
        md += ["### False alarms on the no-mold run", ""]
        if weeks > 0:
            fa = false_alarm_rate(eps, weeks)
            md += ["| no-mold runs | camera-weeks | false-alarm episodes | per week | two-sided 95 % CI | one-sided 95 % upper bound |",
                   "|---|---|---|---|---|---|",
                   f"| {len(r['nomold'])} | {weeks:.2f} | {eps} | {fa['per_week']:.2f} | "
                   f"[{fa['ci_per_week'][0]:.2f}, {fa['ci_per_week'][1]:.2f}] | {fa['upper95_per_week']:.2f} |", "",
                   "Episodes are runs of identical ALARM_* status; an alarm latch hides later false alarms until `ack`, "
                   "so the count is a lower count if the latch is never cleared.", ""]
        else:
            md += ["No no-mold run found.", ""]
        s = summarise_events(r["events"])
        md += ["### Per-event detection", "",
               f"Overall {s['overall']['k']}/{s['overall']['n']} events detected"
               + (f" (rate {_f(s['overall']['rate'])}, 95 % CI {_ci(s['overall'])}, lower bound {_f(s['overall']['lower95'])})"
                  if s["overall"]["n"] else "")
               + f"; {s['not_evaluable']} events never reached A_min and are excluded. "
               "Events within a group are start positions (centre / edge / corner), not independent replicates of the world: "
               "the intervals are exact for the binomial model but optimistic about generalisation.", ""]
        md += _rate_table("substrate @ speed mm/day", s["by_group"]) + [""]
        md += _rate_table("speed mm/day", s["by_speed"]) + [""]
        md += _rate_table("start position", s["by_position"]) + [""]
        if s["position_spread_h"]:
            md += ["Spread of detection delay over start positions (max - min, hours; small = grid-position independent):", ""]
            md += [f"- {k.replace('|', ' @ ')}: {v:.0f} h" for k, v in s["position_spread_h"].items()] + [""]
    if v1_cmp:
        md += ["## v1 vs v2 on the original nine scenarios", "",
               "Delay in hours from event start (v1 ground truth has no area levels). FA = alarm episodes before any mold exists.", "",
               "| scenario | truth | v1 FA | v1 detected (delay h) | v2 FA | v2 detected (delay h) |", "|---|---|---|---|---|---|"]
        for n, row in v1_cmp.items():
            def cell(sc):
                ev = sc["events"]
                return ", ".join(("yes" if e["detected"] else "NO") + (f" ({e['delay_h']:.0f})" if e["delay_h"] is not None else "")
                                 for e in ev) or "-"
            v1, v2 = row["molddet"], row["molddet2"]
            md.append(f"| {n} | {len(v1['events']) or 'no mold'} | {v1['false_alarm_episodes']} | {cell(v1)} | "
                      f"{v2['false_alarm_episodes']} | {cell(v2)} |")
        md.append("")
    return "\n".join(md)


# ------------------------------------------------------------------------------------------ v3 (CAM3-5, manifest.csv)
# Added for the one-shot v3 scoring (04-tests-and-results/synthetic-v3-evaluation.md). Scoring only: the engine and
# its config are untouched. Cobweb is scored as time-to-WATCH (white anomaly), never as alarm detection.
V3_NOT_FLAG = {"CLEAR", "MASKED", "WATCH", "PROBABLE_MUSHROOM", "UNKNOWN", ""}
DARK_5PCT = 0.05 / 0.55          # red-channel darkening = 0.55 * d (synth/effects.py apply_globals)


def _runs_of(rows: list[dict], pred) -> list[int]:
    out, prev = [], False
    for i, r in enumerate(rows):
        cur = pred(r)
        if cur and not prev:
            out.append(i)
        prev = cur
    return out


def _csv_rows(path: pathlib.Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def v3_run_metrics(sdir: pathlib.Path, rdir: pathlib.Path, cam: str, gt: dict, rows: list[dict], sc: dict) -> dict:
    """Per-run metrics beyond score_sequence. `rows` already carry gt_index (set by score_sequence)."""
    n = len(rows)
    cad = float(gt.get("cadence_h", 1.0))
    idx = [r["gt_index"] for r in rows]
    st = {}
    for r in rows:
        st[r["system_status"]] = st.get(r["system_status"], 0) + 1
    fs = {}
    for r in rows:
        fs[r["frame_status"]] = fs.get(r["frame_status"], 0) + 1
    dist = gt.get("disturbances", {})
    fog = dist.get("fog", [])
    fog_idx = {t for f in fog for t in range(f["start"], f["end"] + 1)}
    fog_win = {t for f in fog for t in range(f["start"] - 2, f["end"] + 13)}
    fog_frames = [r for r in rows if r["gt_index"] in fog_idx]
    wat = dist.get("watering", [])
    dark = 0
    for t in range(n):
        d = sum(w["depth"] * math.exp(-(t - w["frame"]) / w["decay"]) for w in wat if t >= w["frame"])
        dark += d > DARK_5PCT
    reanch = [r["gt_index"] for r in rows if r["reanchored"]]
    ok_ev = []
    for i, r in enumerate(rows):
        okshare = float(r["ok_share"]) if r["ok_share"] not in ("", None) else 0.0
        ok_ev.append(r["frame_status"] == "OK" and r["ref_age"] != "" and okshare >= 8 / 24)
    watch_starts = _runs_of(rows, lambda r: r["system_status"] == "WATCH")
    out = {"n": n, "weeks": n * cad / 168.0, "system_status": st, "frame_status": fs,
           "degraded_frames": st.get("DEGRADED", 0), "paused_sys_frames": st.get("PAUSED_WATERING", 0),
           "suppressed_frames": fs.get("SUPPRESSED_WATERING", 0), "watch_frames": st.get("WATCH", 0),
           "watch_episodes": len(watch_starts), "n_waterings": sum(1 for w in wat if w["frame"] < n),
           "physical_dark_frames": int(dark), "pause_budget_frames": int(dark) + 2 * sum(1 for w in wat if w["frame"] < n),
           "fog_frames": len(fog_frames), "reject_fog_on_fog_frames": sum(r["frame_status"] == "REJECT_FOG" for r in fog_frames),
           "reject_fog_total": fs.get("REJECT_FOG", 0),
           "reanchors": len(reanch), "reanchors_fog_attrib": sum(1 for i in reanch if i in fog_win),
           "white_evaluable_share": sum(ok_ev) / n if n else None,
           "alarm_episodes": [{"gt_index": e["gt_index"], "status": e["status"]} for e in sc.get("_eps", [])]}
    # mushrooms vs flagged cells; cobweb mislabelled as mushroom
    cells = _csv_rows(rdir / "log" / f"{cam}_cells.csv")
    mt = sdir / "mushroom_truth.json"
    caps = json.loads(mt.read_text())["caps"] if mt.is_file() else []
    npz = sdir / "masks.npz"
    cell_area = np.load(npz)["cell_area_mm2"] if npz.is_file() else None
    ts_idx = {r["timestamp"].strftime("%Y-%m-%dT%H:%M:%SZ"): r["gt_index"] for r in rows}
    flagged: dict[tuple, set] = {}
    watch_cells: dict[tuple, set] = {}
    pm_cells = []
    for c in cells:
        i = ts_idx.get(c["timestamp"])
        if i is None:
            continue
        rc = (int(c["row"]), int(c["col"]))
        lab = c["label"]
        if lab not in V3_NOT_FLAG:
            flagged.setdefault(rc, set()).add(i)
        if lab == "WATCH":
            watch_cells.setdefault(rc, set()).add(i)
        if lab == "PROBABLE_MUSHROOM":
            pm_cells.append((i, rc))
    capcell = [(int(c["cy"] // 80), int(c["cx"] // 80), c["t0"]) for c in caps]

    def mold_at(i, rc):
        return cell_area is not None and 0 <= i < len(cell_area) and cell_area[i, rc[0], rc[1]] > 0

    wrong = sum(1 for (r_, c_, t0) in capcell if any(i >= t0 and not mold_at(i, (r_, c_)) for i in flagged.get((r_, c_), ())))
    in_watch = sum(1 for (r_, c_, t0) in capcell if any(i >= t0 and not mold_at(i, (r_, c_)) for i in watch_cells.get((r_, c_), ())))
    cap_in = {}
    for (r_, c_, t0) in capcell:
        cap_in.setdefault((r_, c_), []).append(t0)
    cob_pm = sum(1 for (i, rc) in pm_cells if mold_at(i, rc) and not any(t0 <= i for t0 in cap_in.get(rc, [])))
    out.update({"caps": len(caps), "caps_wrongly_alarmed": wrong, "caps_in_watch_cells_no_mold": in_watch,
                "probable_mushroom_cellframes": len(pm_cells), "probable_mushroom_on_mold_no_cap_cellframes": cob_pm})
    # cobweb: WATCH timing, alarms
    cob = []
    watch_by_frame: dict[int, list] = {}
    for rc, fr in watch_cells.items():
        for i in fr:
            watch_by_frame.setdefault(i, []).append(rc)

    def _attributed(i):      # a WATCH-labelled cell that is, or touches, a cell with true cobweb area (post-hoc attribution)
        return any(mold_at(i, (rc[0] + a, rc[1] + b)) for rc in watch_by_frame.get(i, []) for a in (-1, 0, 1) for b in (-1, 0, 1)
                   if 0 <= rc[0] + a < 6 and 0 <= rc[1] + b < 8)

    for ev in gt.get("events", []):
        if not str(ev["type"]).startswith("cobweb"):
            continue
        start = ev["start"]
        on = ev.get("onset_frame") or {}
        w_after = [i for i, r in zip(idx, rows) if i >= start and r["system_status"] == "WATCH"]
        wa_msg = [i for i, r in zip(idx, rows) if i >= start and "white anomaly" in r["message"].lower()]
        first = w_after[0] if w_after else None
        attr = next((i for i in sorted(watch_by_frame) if i >= start and _attributed(i)), None)
        a_on = on.get("600")
        cob.append({"start": start, "watch_first": first, "watch_msg_first": wa_msg[0] if wa_msg else None, "watch_attr_first": attr,
                    "attr_delay_from_600_h": None if attr is None or a_on is None else (attr - a_on) * cad,
                    "delay_from_start_h": None if first is None else (first - start) * cad,
                    **{f"delay_from_{a}_h": (None if first is None or on.get(str(a)) is None else (first - on[str(a)]) * cad)
                       for a in (300, 600, 1200)},
                    "onset": {k: v for k, v in on.items()},
                    "watch_frames_after_start": len(w_after),
                    "watch_frames_before_start": sum(1 for i, r in zip(idx, rows) if i < start and r["system_status"] == "WATCH"),
                    "alarm_after_start": [e for e in out["alarm_episodes"] if e["gt_index"] >= start],
                    "white_evaluable_after_onset600": (sum(ok_ev[k] for k, i in enumerate(idx) if on.get("600") is not None and i >= on["600"])
                                                       / max(1, sum(1 for i in idx if on.get("600") is not None and i >= on["600"])))
                    if on.get("600") is not None else None})
    out["cobweb"] = cob
    return out


def evaluate_v3(data: pathlib.Path, runs: pathlib.Path, cams: list[str], cfg: str | None, reuse: bool, extra: list[str],
                card_rects: str | None, events_name: str | None, jobs: int, only: str | None, a_min: int = 600) -> dict:
    """Run (or reuse) every scenario once, score with score_sequence + v3 metrics; manifest.csv supplies labels."""
    import concurrent.futures as cf
    man = {(r["camera"], r["scenario"]): r for r in _csv_rows(data / "manifest.csv")}
    res = {}
    for cam in cams:
        overlay = str(data / cam / card_rects) if card_rects else None
        ccfg = config_for_camera(cfg, cam, runs / "_configs", overlay) if not reuse else cfg
        names = _scenarios_in(data / cam, only)

        def one(name):
            sdir, rdir = data / cam / name, runs / cam / name
            crash = None
            if not reuse:
                ex = list(extra) + (["--events", str(sdir / events_name)] if events_name else [])
                try:
                    run_engine("molddet2", ccfg, str(sdir), str(rdir), ex)
                except RuntimeError as exc:      # engine crash: recorded, never retried; the partial log is scored
                    crash = str(exc)[-1500:]
                    pathlib.Path(rdir).mkdir(parents=True, exist_ok=True)
                    (rdir / "engine_crash.txt").write_text(crash)
                print(f"[v3] done {cam}/{name}" + (" ENGINE CRASH" if crash else ""), flush=True)
            elif (rdir / "engine_crash.txt").is_file():
                crash = (rdir / "engine_crash.txt").read_text()
            gt = json.loads((sdir / "ground_truth.json").read_text())
            rows = load_frame_log(str(rdir), cam)
            sc = score_sequence(gt, rows, a_min)
            sc["_eps"] = alarm_episodes(rows)
            for e in sc["_eps"]:
                e["gt_index"] = rows[e["index"]]["gt_index"]
            m = v3_run_metrics(sdir, rdir, cam, gt, rows, sc)
            sc.pop("_eps")
            m["crash"] = crash
            m["frames_logged"] = len(rows)
            return name, {"manifest": man.get((cam, name), {}), "no_mold": bool(gt.get("no_mold")), "score": sc, "v3": m}

        with cf.ThreadPoolExecutor(max(1, jobs)) as ex_:
            res[cam] = dict(ex_.map(one, names))
    return res


# ------------------------------------------------------------------------------------------ v3 report
def _cp(k: int, n: int) -> str:
    if n == 0:
        return "n/a"
    lo, hi = cp_interval(k, n)
    return f"{k}/{n} ({k / n:.2f}) CI [{lo:.2f}, {hi:.2f}]"


def _med(v: list[float]) -> str:
    v = [x for x in v if x is not None]
    if not v:
        return "n/a"
    a = np.asarray(v, float)
    return f"{np.median(a):.0f} (min {a.min():.0f}, max {a.max():.0f}, n={len(a)})"


def _fa(eps: int, weeks: float) -> str:
    lo, hi = poisson_interval(eps)
    return f"{eps} ep / {weeks:.2f} cw = {eps / weeks:.2f}/wk, 95 % CI [{lo / weeks:.2f}, {hi / weeks:.2f}], upper95 {poisson_upper(eps) / weeks:.2f}/wk"


def _flat(res: dict) -> list[dict]:
    out = []
    for cam, runs in res["cameras"].items():
        for name, r in runs.items():
            m = r["manifest"]
            out.append({"cam": cam, "name": name, "m": m, "no_mold": r["no_mold"], "sc": r["score"], "v": r["v3"],
                        "set": m.get("set", ""), "model": m.get("watering_model", ""), "light": m.get("light_variant", ""),
                        "etype": m.get("event_type", ""), "faults": m.get("card_faults", "")})
    return out


def _light_label(l: str) -> str:
    return {"v2": "old (harsh drift)", "gentle": "gentle", "moderate": "moderate 1.4x"}.get(l, l)


def render_v3(res: dict, nocasing: dict | None, cfg_hash: str | None) -> str:
    F = _flat(res)
    md = ["## 0. Pre-registered criteria, scored once", ""]
    healthy = [x for x in F if x["no_mold"] and x["name"].startswith("nomold_") and not x["faults"]]
    indep = [x for x in healthy if x["name"] == "nomold_A_17d"]
    nm_all = [x for x in F if x["no_mold"]]
    crit = []

    def add(cid, text, ok, num):
        crit.append((cid, text, ok, num))

    crashed = [x for x in F if x["v"].get("crash")]
    add("C0", "(implicit) the engine processes every scenario without crashing", not crashed,
        f"{len(crashed)} of {len(F)} runs crashed" + "".join(f"; {x['cam']}/{x['name']} stopped after {x['v']['frames_logged']} of {x['m'].get('n_frames')} frames" for x in crashed))
    ep_i = sum(len(x["v"]["alarm_episodes"]) for x in indep)
    wk_i = sum(x["v"]["weeks"] for x in indep)
    add("C1", "No-mold alarm episodes = 0 (independent beds: nomold_A_17d on CAM3, CAM4, CAM5)", ep_i == 0, _fa(ep_i, wk_i))
    ep_h = sum(len(x["v"]["alarm_episodes"]) for x in nm_all)
    wk_h = sum(x["v"]["weeks"] for x in nm_all)
    add("C1b", "(supplementary) alarm episodes on ALL no-mold, card-fault and white-control runs (not independent)", ep_h == 0, _fa(ep_h, wk_h))
    deg = [(x["cam"], x["name"], 100 * x["v"]["degraded_frames"] / x["v"]["n"]) for x in healthy]
    bad = [d for d in deg if d[2] > 5]
    add("C2", "Healthy runs: DEGRADED <= 5 % of frames, every run", not bad,
        f"{len(deg) - len(bad)}/{len(deg)} runs pass; max {max(d[2] for d in deg):.1f} %, mean {np.mean([d[2] for d in deg]):.1f} %")
    pb = [(x["cam"], x["name"], x["v"]["suppressed_frames"], x["v"]["pause_budget_frames"]) for x in healthy]
    badp = [p for p in pb if p[2] > p[3]]
    add("C3", "Healthy runs: paused frames (frame_status SUPPRESSED_WATERING) <= physical time above 5 % darkening + 2 h per watering", not badp,
        f"{len(pb) - len(badp)}/{len(pb)} runs pass; total paused {sum(p[2] for p in pb)} vs budget {sum(p[3] for p in pb)} frames")
    fogrun = [x for x in healthy if x["v"]["fog_frames"] > 0]
    nofog = [x for x in fogrun if x["v"]["reject_fog_on_fog_frames"] == 0]
    add("C4a", "REJECT_FOG > 0 on fog frames (every healthy run with fog)", not nofog and bool(fogrun),
        f"{len(fogrun) - len(nofog)}/{len(fogrun)} runs; REJECT_FOG on fog frames {sum(x['v']['reject_fog_on_fog_frames'] for x in fogrun)} of {sum(x['v']['fog_frames'] for x in fogrun)} fog-window frames")
    ra = sum(x["v"]["reanchors_fog_attrib"] for x in healthy)
    add("C4b", "Re-anchors attributable to fog = 0 (re-anchor from 2 h before to 12 h after a fog window)", ra == 0,
        f"{ra} fog-attributable of {sum(x['v']['reanchors'] for x in healthy)} re-anchors in healthy runs")
    G = [x for x in F if x["etype"] in ("green", "teal") and x["set"] == "primary"]
    gev = [(x, e) for x in G for e in x["sc"]["events"] if e["evaluable"]]
    gk = sum(e["detected"] and e["type_match"] for x, e in gev)
    add("C5a", "Green recall not worse than v2b (8/8): all primary green/teal events (peat, mycelium, teal; 3, 10 mm/day; centre, edge, corner)",
        gk == len(gev), _cp(gk, len(gev)))
    gd = [e["delay_h"] for x, e in gev if e["delay_h"] is not None]
    add("C5b", "Green median delay (hours from true area 600 mm2) below the v2b 19 h", bool(gd) and float(np.median(gd)) < 19, _med(gd))
    wb = [x for x in F if x["name"].endswith("_wB") and x["etype"] in ("green", "teal")]
    wb_pre = sum(x["sc"]["false_alarm_episodes"] for x in wb)
    green_nm = sum(1 for x in nm_all for e in x["v"]["alarm_episodes"] if e["status"] == "ALARM_GREEN")
    add("C5c", "No green activation on wet casing: 0 alarms before the event in the wB runs and 0 ALARM_GREEN in all no-mold runs",
        wb_pre == 0 and green_nm == 0, f"wB pre-event alarms {wb_pre} (n={len(wb)} runs); ALARM_GREEN on no-mold runs {green_nm}")
    C = [x for x in F if str(x["etype"]).startswith("cobweb")]
    cev = [(x, c) for x in C for c in x["v"]["cobweb"] if any(e["evaluable"] for e in x["sc"]["events"])]
    wk = sum(c["watch_first"] is not None for x, c in cev)
    add("C6a", "Cobweb WATCH recall by speed (no numeric threshold was pre-registered; reported only, see section 5)", None, "overall " + _cp(wk, len(cev)))
    soft = [x for x in C if x["etype"] == "cobweb_soft"]
    pm = sum(x["v"]["probable_mushroom_on_mold_no_cap_cellframes"] for x in soft)
    pmr = sum(1 for x in soft if x["v"]["probable_mushroom_on_mold_no_cap_cellframes"] > 0)
    add("C6b", "PROBABLE_MUSHROOM on halo-rendered (soft) cobweb = 0 (cell-frames with true cobweb area and no cap in the cell)", pm == 0,
        f"{pm} cell-frames in {pmr}/{len(soft)} soft runs")
    ca = sum(len(c["alarm_after_start"]) for x, c in [(x, c) for x in C for c in x["v"]["cobweb"]])
    add("C6c", "Cobweb never raises an alarm (any ALARM_* episode at or after cobweb start, all cobweb runs)", ca == 0, f"{ca} alarm episodes in {len(C)} runs")
    wes = [x["v"]["white_evaluable_share"] for x in healthy]
    add("C7", "White-evaluable share reported per run (standing metric)", None, f"healthy runs median {100 * np.median(wes):.1f} %, min {100 * min(wes):.1f} %, max {100 * max(wes):.1f} %")
    cap_w = sum(x["v"]["caps_wrongly_alarmed"] for x in F)
    cap_n = sum(x["v"]["caps"] for x in F)
    add("C8", "(from v2) mushrooms wrongly alarmed = 0 (caps in alarm-flagged cells with no true mold there)", cap_w == 0, f"{cap_w} of {cap_n} caps over {len(F)} runs")
    md += ["| id | criterion | result | number (exact CI) |", "|---|---|---|---|"]
    for cid, t, ok, num in crit:
        md.append(f"| {cid} | {t} | {'PASS' if ok else 'FAIL' if ok is False else 'REPORTED'} | {num} |")
    md.append("")
    if bad:
        md += ["C2 failures: " + "; ".join(f"{c}/{n} {p:.1f} %" for c, n, p in bad), ""]
    if badp:
        md += ["C3 failures: " + "; ".join(f"{c}/{n} paused {a} > budget {b}" for c, n, a, b in badp), ""]
    if nofog:
        md += ["C4a runs with fog but no REJECT_FOG: " + ", ".join(f"{x['cam']}/{x['name']}" for x in nofog), ""]

    # ---- 1 no-mold beds
    md += ["## 1. No-mold and white-control runs, per camera and per run", "",
           "| cam | run | model | light | alarm ep | WATCH ep | WATCH/wk | DEGRADED % | paused frames (SUPPRESSED) | budget | PAUSED_WATERING sys % | REJECT_FOG on fog / fog frames | re-anchors (fog-attrib) | white-evaluable % | caps wrong / caps |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in [y for y in F if y["no_mold"]]:
        v = x["v"]
        md.append(f"| {x['cam']} | {x['name']} | {x['model']} | {_light_label(x['light'])} | {len(v['alarm_episodes'])} | {v['watch_episodes']} | "
                  f"{v['watch_episodes'] / v['weeks']:.2f} | {100 * v['degraded_frames'] / v['n']:.1f} | {v['suppressed_frames']} | {v['pause_budget_frames']} | "
                  f"{100 * v['paused_sys_frames'] / v['n']:.1f} | {v['reject_fog_on_fog_frames']}/{v['fog_frames']} | {v['reanchors']} ({v['reanchors_fog_attrib']}) | "
                  f"{100 * v['white_evaluable_share']:.1f} | {v['caps_wrongly_alarmed']}/{v['caps']} |")
    md.append("")
    md += ["Per camera, independent beds (nomold_A_17d), alarm episodes:", ""]
    for cam in res["cameras"]:
        xs = [x for x in indep if x["cam"] == cam]
        if xs:
            md.append(f"- {cam}: " + _fa(len(xs[0]["v"]["alarm_episodes"]), xs[0]["v"]["weeks"]))
    md.append("")

    # ---- 2 light / model splits (healthy runs)
    md += ["## 2. Split by light level and watering model (healthy no-mold runs, card healthy)", "",
           "| group | runs | camera-weeks | alarm ep | alarm rate (exact) | WATCH ep/wk | DEGRADED % (mean, max) | paused % of frames (SUPPRESSED, mean) | PAUSED_WATERING sys % (mean) |", "|---|---|---|---|---|---|---|---|---|"]

    def grow(label, xs):
        if not xs:
            return
        wk_ = sum(x["v"]["weeks"] for x in xs)
        e_ = sum(len(x["v"]["alarm_episodes"]) for x in xs)
        dg = [100 * x["v"]["degraded_frames"] / x["v"]["n"] for x in xs]
        sp = [100 * x["v"]["suppressed_frames"] / x["v"]["n"] for x in xs]
        ps = [100 * x["v"]["paused_sys_frames"] / x["v"]["n"] for x in xs]
        w_ = sum(x["v"]["watch_episodes"] for x in xs)
        md.append(f"| {label} | {len(xs)} | {wk_:.2f} | {e_} | {_fa(e_, wk_)} | {w_ / wk_:.2f} | {np.mean(dg):.1f}, {max(dg):.1f} | {np.mean(sp):.1f} | {np.mean(ps):.1f} |")

    for lv in ("v2", "gentle", "moderate"):
        grow(f"light {_light_label(lv)}", [x for x in healthy if x["light"] == lv])
    for mo in ("A", "B"):
        grow(f"watering model {mo}", [x for x in healthy if x["model"] == mo])
    for cam in res["cameras"]:
        grow(f"camera {cam}", [x for x in healthy if x["cam"] == cam])
    md.append("")

    # ---- 3 card faults
    md += ["## 3. Card faults (CAM3, no-mold, model A)", "", "| run | alarm ep | WATCH ep | DEGRADED % | frame_status counts | caps wrong |", "|---|---|---|---|---|---|"]
    for x in [y for y in F if y["faults"]]:
        v = x["v"]
        md.append(f"| {x['name']} | {len(v['alarm_episodes'])} | {v['watch_episodes']} | {100 * v['degraded_frames'] / v['n']:.1f} | {json.dumps(v['frame_status'])} | {v['caps_wrongly_alarmed']}/{v['caps']} |")
    md.append("")

    # ---- 4 green
    md += ["## 4. Green and teal mold (alarm detection; delay from true area 600 mm2, hours)", "",
           "| run | set | model | light | detected | type | delay h (600 mm2) | pre-event alarm ep |", "|---|---|---|---|---|---|---|---|"]
    for x in [y for y in F if y["etype"] in ("green", "teal")]:
        e = x["sc"]["events"][0]
        md.append(f"| {x['name']} | {x['set']} | {x['model']} | {_light_label(x['light'])} | {'yes' if e['detected'] else 'NO'} | "
                  f"{'GREEN' if e['type_match'] else ('other' if e['detected'] else '-')} | {_f(e['delay_h'], 0)} | {x['sc']['false_alarm_episodes']} |")
    md.append("")

    def gtab(title, keyfn, xs):
        md.extend([f"| {title} | detected (CP 95 %) | delay h median (min, max) |", "|---|---|---|"])
        d: dict = {}
        for x in xs:
            d.setdefault(keyfn(x), []).append(x)
        for k, v in sorted(d.items(), key=lambda kv: str(kv[0])):
            evs = [x["sc"]["events"][0] for x in v]
            md.append(f"| {k} | {_cp(sum(e['detected'] and bool(e['type_match']) for e in evs), len(evs))} | {_med([e['delay_h'] for e in evs])} |")
        md.append("")

    gprim = [x for x in F if x["etype"] in ("green", "teal") and x["set"] == "primary"]
    md += ["Primary green runs (model A, old light), grouped. Events in a group are start positions and speeds of one bed, not independent replicates.", ""]
    gtab("substrate", lambda x: x["m"]["event_type"] + "/" + (x["m"]["ground"] or ""), gprim)
    gtab("speed mm/day", lambda x: x["m"]["speed_mm_day"], gprim)
    gtab("start position", lambda x: x["m"]["position"], gprim)
    gtab("all primary", lambda x: "all", gprim)
    gtab("model/light of run (wB = B + gentle, sensitivity)", lambda x: x["model"] + "/" + x["light"], [x for x in F if x["etype"] in ("green", "teal")])

    # ---- 5 cobweb
    md += ["## 5. Cobweb: time-to-WATCH (white anomaly), NOT alarm detection", "",
           "WATCH = first frame at or after the cobweb start (cropping phase) whose system_status is WATCH. Delay = hours from the true cobweb area reaching 300 / 600 / 1200 mm2 to that frame (negative = WATCH before the area was reached; WATCH can also come from non-cobweb causes, see the no-mold WATCH rate in section 1). 'alarm' = any ALARM_* episode at or after the cobweb start.", "",
           "| run | edge | ground | rim mm | speed | position | model | engine crash | WATCH frame | delay h from 300 | from 600 | from 1200 | WATCH frames before start | 'white anomaly' msg frame | cobweb-attributed WATCH frame (post hoc) | attributed delay from 600 | alarm ep after start | PROB_MUSHROOM cell-frames on cobweb |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in C:
        for c in x["v"]["cobweb"]:
            m = x["m"]
            md.append(f"| {x['name']} | {m['edge']} | {m['ground']} | {m['rim_mm']} | {m['speed_mm_day']} | {m['position']} | {x['model']} | {'CRASH at ' + str(x['v']['frames_logged']) if x['v'].get('crash') else ''} | "
                      f"{c['watch_first'] if c['watch_first'] is not None else 'none'} | {_f(c['delay_from_300_h'], 0)} | {_f(c['delay_from_600_h'], 0)} | {_f(c['delay_from_1200_h'], 0)} | "
                      f"{c['watch_frames_before_start']} | {c['watch_msg_first'] if c['watch_msg_first'] is not None else 'none'} | {c['watch_attr_first'] if c['watch_attr_first'] is not None else 'none'} | {_f(c['attr_delay_from_600_h'], 0)} | {len(c['alarm_after_start'])} | {x['v']['probable_mushroom_on_mold_no_cap_cellframes']} |")
    md.append("")

    def ctab(title, keyfn, xs):
        md.extend([f"| {title} | WATCH after start (CP 95 %) | delay h from 600 mm2 median (min, max) | alarms | white-evaluable share after 600 mm2 (median) |", "|---|---|---|---|---|"])
        d: dict = {}
        for x in xs:
            d.setdefault(keyfn(x), []).append(x)
        for k, v in sorted(d.items(), key=lambda kv: str(kv[0])):
            cs = [c for x in v for c in x["v"]["cobweb"]]
            ws = [c["white_evaluable_after_onset600"] for c in cs if c["white_evaluable_after_onset600"] is not None]
            md.append(f"| {k} | {_cp(sum(c['watch_first'] is not None for c in cs), len(cs))} | {_med([c['delay_from_600_h'] for c in cs])} | "
                      f"{sum(len(c['alarm_after_start']) for c in cs)} | {(f'{100 * float(np.median(ws)):.1f} %') if ws else 'n/a'} |")
        md.append("")

    cp = [x for x in C if x["set"] == "primary"]
    ctab("speed mm/day (primary soft runs)", lambda x: f"{int(x['m']['speed_mm_day']):02d}", cp)
    md += ["Cobweb-attributed WATCH (post hoc, defined after seeing that mycelium backdrops carry WATCH before the cobweb starts): first WATCH-labelled cell that is or touches a cell with true cobweb area, at or after the cobweb start. 'complete' = runs where the engine did not crash. Delay from true area 600 mm2.", "",
           "| group | attributed WATCH, all runs (CP 95 %) | attributed WATCH, complete runs only | delay h median (min, max), all | system WATCH any time after start, all runs |", "|---|---|---|---|---|"]
    for lab, sel in (("speed 5", lambda x: x["m"]["speed_mm_day"] == "5"), ("speed 10", lambda x: x["m"]["speed_mm_day"] == "10"),
                     ("speed 20", lambda x: x["m"]["speed_mm_day"] == "20"), ("speed 40", lambda x: x["m"]["speed_mm_day"] == "40"),
                     ("bare ground (soft, primary)", lambda x: x["m"]["ground"] == "bare" and x["m"]["edge"] == "soft"),
                     ("mycelium ground (soft, primary)", lambda x: x["m"]["ground"] == "mycelium" and x["m"]["edge"] == "soft"),
                     ("sharp edge (4 contrast runs)", lambda x: x["m"]["edge"] == "sharp"), ("all primary soft", lambda x: x["m"]["edge"] == "soft")):
        xs = [x for x in cp + [y for y in C if y["set"] == "contrast"] if sel(x)]
        cs = [(x, c) for x in xs for c in x["v"]["cobweb"]]
        cc = [(x, c) for x, c in cs if not x["v"].get("crash")]
        md.append(f"| {lab} | {_cp(sum(c['watch_attr_first'] is not None for x, c in cs), len(cs))} | {_cp(sum(c['watch_attr_first'] is not None for x, c in cc), len(cc))} | "
                  f"{_med([c['attr_delay_from_600_h'] for x, c in cs])} | {_cp(sum(c['watch_first'] is not None for x, c in cs), len(cs))} |")
    md.append("")
    ctab("edge type (all non-wB runs)", lambda x: x["m"]["edge"] + "/" + x["m"]["ground"], [x for x in C if not x["name"].endswith("_wB")])
    ctab("start position (primary soft)", lambda x: x["m"]["position"], cp)
    ctab("ground (primary soft)", lambda x: x["m"]["ground"], cp)
    ctab("model/light", lambda x: x["model"] + "/" + x["light"], C)
    ctab("soft vs sharp (matched: centre, 5 and 20 mm/day, bare and mycelium)",
         lambda x: x["m"]["edge"], [x for x in C if x["m"]["position"] == "centre" and x["m"]["speed_mm_day"] in ("5", "20") and not x["name"].endswith("_wB") and "capcover" not in x["name"]])

    # ---- 6 white controls
    md += ["## 6. White negative controls (CAM3)", "", "| run | alarm ep | WATCH ep | WATCH frames | caps wrong | caps in WATCH cells with no mold |", "|---|---|---|---|---|---|"]
    for x in [y for y in F if y["set"] == "white_control"]:
        v = x["v"]
        md.append(f"| {x['name']} | {len(v['alarm_episodes'])} | {v['watch_episodes']} | {v['watch_frames']} | {v['caps_wrongly_alarmed']}/{v['caps']} | {v['caps_in_watch_cells_no_mold']} |")
    md.append("")

    # ---- 7 mushrooms and pre-event alarms in mold runs
    md += ["## 7. Mushrooms and pre-event alarms in mold runs", "",
           f"Caps in alarm-flagged cells with no true mold there: {cap_w} of {cap_n} caps over {len(F)} runs. Caps in WATCH cells with no true mold (WATCH is a lesser flag): {sum(x['v']['caps_in_watch_cells_no_mold'] for x in F)}.",
           f"Alarm episodes before the event started in green/teal/cobweb runs (false alarms on the no-mold stretch): {sum(x['sc']['false_alarm_episodes'] for x in F if not x['no_mold'])} in {sum(1 for x in F if not x['no_mold'])} runs.", ""]

    # ---- 8 status budget
    md += ["## 8. Where the time goes (all runs, frame and system status counts)", ""]
    tot_n = sum(x["v"]["n"] for x in F)
    sts: dict = {}
    fss: dict = {}
    for x in F:
        for k, v in x["v"]["system_status"].items():
            sts[k] = sts.get(k, 0) + v
        for k, v in x["v"]["frame_status"].items():
            fss[k] = fss.get(k, 0) + v
    md += ["| system_status | frames | % |", "|---|---|---|"] + [f"| {k} | {v} | {100 * v / tot_n:.1f} |" for k, v in sorted(sts.items(), key=lambda kv: -kv[1])] + [""]
    md += ["| frame_status | frames | % |", "|---|---|---|"] + [f"| {k} | {v} | {100 * v / tot_n:.1f} |" for k, v in sorted(fss.items(), key=lambda kv: -kv[1])] + [""]
    hn = sum(x["v"]["n"] for x in healthy)
    hs: dict = {}
    for x in healthy:
        for k, v in x["v"]["frame_status"].items():
            hs[k] = hs.get(k, 0) + v
    hss: dict = {}
    for x in healthy:
        for k, v in x["v"]["system_status"].items():
            hss[k] = hss.get(k, 0) + v
    md += [f"Healthy no-mold runs only ({len(healthy)} runs, {hn} frames): frame_status " + ", ".join(f"{k} {100 * v / hn:.1f} %" for k, v in sorted(hs.items(), key=lambda kv: -kv[1])) + ".",
           f"system_status " + ", ".join(f"{k} {100 * v / hn:.1f} %" for k, v in sorted(hss.items(), key=lambda kv: -kv[1])) + ".", ""]

    # ---- 9 no-casing
    if nocasing:
        NC = _flat(nocasing)
        md += ["## 9. No-casing variant (no-mold beds only, events_no_casing.csv)", "", "| cam | run | alarm ep | WATCH ep | DEGRADED % | paused frames | caps wrong |", "|---|---|---|---|---|---|---|"]
        for x in NC:
            v = x["v"]
            md.append(f"| {x['cam']} | {x['name']} | {len(v['alarm_episodes'])} | {v['watch_episodes']} | {100 * v['degraded_frames'] / v['n']:.1f} | {v['suppressed_frames']} | {v['caps_wrongly_alarmed']}/{v['caps']} |")
        ncin = [x for x in NC if x["name"] == "nomold_A_17d"]
        md += ["", "Independent beds (nomold_A_17d) without the casing event: " + _fa(sum(len(x['v']['alarm_episodes']) for x in ncin), sum(x['v']['weeks'] for x in ncin)), ""]
    return "\n".join(md)


def v3_report_main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--nocasing")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = json.loads(pathlib.Path(a.results).read_text())
    nc = json.loads(pathlib.Path(a.nocasing).read_text()) if a.nocasing else None
    pathlib.Path(a.out).write_text(render_v3(res, nc, res.get("config_sha256")))
    print("wrote", a.out)
    return 0


def main(argv=None) -> int:
    if "--v3-report" in (argv if argv is not None else sys.argv[1:]):
        return v3_report_main([x for x in (argv if argv is not None else sys.argv[1:]) if x != "--v3-report"])
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", help="molddet2 config (the frozen one)")
    ap.add_argument("--frozen-hash", help="expected SHA-256 of --config; abort on mismatch")
    ap.add_argument("--engine", default="molddet2", choices=sorted(ENGINE_MODULES))
    ap.add_argument("--engine-args", default="", help="extra CLI args passed to the engine, quoted")
    ap.add_argument("--data", default=str(RESULTS / "synthetic-v2b-data"))
    ap.add_argument("--runs", default=str(RESULTS / "synthetic-v2b-run"))
    ap.add_argument("--report", default=str(RESULTS / "synthetic-v2b-harness-report.md"))
    ap.add_argument("--card-rects", default="card_rects.yaml", help="per-camera card overlay under DATA/CAM ('' = none)")
    ap.add_argument("--events-name", default="", help="events file inside each scenario folder ('' = events.csv); "
                    "events_no_casing.csv = casing-missing variant")
    ap.add_argument("--jobs", type=int, default=6, help="scenarios run in parallel")
    ap.add_argument("--json")
    ap.add_argument("--cams", default="CAM1,CAM2")
    ap.add_argument("--roles", default="CAM1=tune,CAM2=test")
    ap.add_argument("--a-min", type=int, default=600, choices=(300, 600, 1200))
    ap.add_argument("--only", help="substring filter on scenario names")
    ap.add_argument("--reuse", action="store_true", help="score existing outputs, do not run the engine")
    ap.add_argument("--v3", action="store_true", help="v3 mode: manifest.csv labels, per-run v3 metrics, JSON only (no v2 report)")
    ap.add_argument("--no-v1-compare", action="store_true", default=True)
    ap.add_argument("--v1-data", default=str(RESULTS / "synthetic"))
    ap.add_argument("--v1-config", default=str(HERE / "configs" / "synthetic.yaml"))
    a = ap.parse_args(argv)
    cfg_hash = check_frozen(a.config, a.frozen_hash) if a.config else None
    if not a.reuse:
        require_engine(a.engine)
        if not a.no_v1_compare:
            require_engine("molddet")
    extra = a.engine_args.split()
    if a.v3:
        data_, runs_ = pathlib.Path(a.data), pathlib.Path(a.runs)
        r3 = evaluate_v3(data_, runs_, [c for c in a.cams.split(",") if (data_ / c).is_dir()], a.config, a.reuse, extra,
                         a.card_rects or None, a.events_name or None, a.jobs, a.only, a.a_min)
        pathlib.Path(a.json).write_text(json.dumps({"config_sha256": cfg_hash, "cameras": r3}, indent=1, default=str))
        print(f"v3 json: {a.json}")
        return 0
    roles = dict(kv.split("=") for kv in a.roles.split(",") if "=" in kv)
    data, runs = pathlib.Path(a.data), pathlib.Path(a.runs)
    res = {cam: evaluate_camera(data, runs, cam, a.engine, a.config, a.reuse, a.a_min, a.only, extra,
                           a.card_rects or None, a.events_name or None, a.jobs)
           for cam in a.cams.split(",") if (data / cam).is_dir()}
    if not res:
        raise SystemExit(f"no camera folders under {data}")
    cmp_ = None
    if not a.no_v1_compare and pathlib.Path(a.v1_data).is_dir():
        cmp_ = compare_v1_v2(pathlib.Path(a.v1_data), runs, a.v1_config, a.config, a.reuse, extra, a.a_min)
    pathlib.Path(a.report).write_text(render_report(res, a.engine, a.config, a.a_min, roles, cmp_))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"config_sha256": cfg_hash, "engine": a.engine, "cameras": res,
                                                    "v1_vs_v2": cmp_}, indent=1, default=str))
    print(f"report: {a.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
