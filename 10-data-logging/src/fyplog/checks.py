"""Pass/fail checks for plan steps 2-6 and 8 on a parsed Table.

Statuses: PASS, FAIL, WARN (evidence is weak or a known risk), NODATA (log does not cover it).
Samples are 5 s apart, so a state change is judged against the previous AND current sample.
"""
import re
from dataclasses import dataclass
from typing import List

from .targets import Targets

STATUSES = ("PASS", "FAIL", "WARN", "NODATA")


@dataclass(frozen=True)
class CheckResult:
    step: int
    name: str
    status: str
    detail: str


def _r(step, name, status, detail):
    return CheckResult(step, name, status, detail)


def _auto(rows):
    return [r for r in rows if r["mode"] == "AUTO"]


def _pairs(rows):
    """Consecutive AUTO row pairs inside one boot (a reset is not a control decision)."""
    return [(a, b) for a, b in zip(rows, rows[1:])
            if a["mode"] == "AUTO" and b["mode"] == "AUTO" and a["boot"] == b["boot"]]


def _vals(*vs):
    return [v for v in vs if v is not None]


def _co2_ok(r):
    return r["co2"] is not None and r["co2warm"] == 0


def _fmt(v):
    return f"{v:.1f}"


# ------------------------------------------------------------------ steps 2 and 3
def _manual_command_check(t, step, name, label, on_cmd, off_cmd, key):
    seen = {on_cmd: 0, off_cmd: 0}
    bad = []
    for e in t.events:
        if e["kind"] != "MODE" or e["cmd"] not in seen or e["after_row"] >= len(t.rows):
            continue
        row = t.rows[e["after_row"]]
        if row[key] is None:
            continue
        want = 1 if e["cmd"] == on_cmd else 0
        if row[key] == want:
            seen[e["cmd"]] += 1
        else:
            bad.append(f"{e['cmd']} at row {e['after_row']} gave {key}={row[key]}")
    if bad:
        return [_r(step, name, "FAIL", f"{label} did not follow command: " + "; ".join(bad))]
    if not any(seen.values()):
        return [_r(step, name, "NODATA", f"no {on_cmd}/{off_cmd} command followed by a CTRL line")]
    detail = f"{on_cmd} ok x{seen[on_cmd]}, {off_cmd} ok x{seen[off_cmd]}"
    status = "PASS" if all(seen.values()) else "WARN"
    return [_r(step, name, status, detail + ("" if status == "PASS" else " (one direction missing)"))]


def step2_fans(t, tg=Targets()):
    return _manual_command_check(t, 2, "fans.manual_commands", "fans", "F1", "F0", "fan")


def step3_humidifier(t, tg=Targets()):
    return _manual_command_check(t, 3, "humidifier.manual_commands", "humidifier", "H1", "H0", "hum")


# ------------------------------------------------------------------ step 4 pump
def _pulses(rows):
    out, prev = [], 0
    for r in rows:
        if r["pump"] == 1 and prev != 1:
            out.append(r)
        prev = r["pump"] if r["pump"] is not None else prev
    return out


def step4_pump(t, tg=Targets()):
    res = []
    cmds = [e for e in t.events if e["kind"] == "MODE" and e["cmd"]
            and re.fullmatch(r"P\d*", e["cmd"]) and e["cmd"] != "P0" and e["after_row"] < len(t.rows)]
    if not cmds:
        res.append(_r(4, "pump.manual_pulse", "NODATA", "no manual P/P<n> command with a CTRL line after it"))
    else:
        hits = sum(1 for e in cmds if t.rows[e["after_row"]]["pump"] == 1)
        if hits:
            res.append(_r(4, "pump.manual_pulse", "PASS", f"pump=1 seen after {hits}/{len(cmds)} pulse command(s)"))
        else:
            res.append(_r(4, "pump.manual_pulse", "WARN",
                          "pump=1 never seen; a 5 s pulse can fall between two 5 s prints"))
    pulses = _pulses(t.rows)
    auto = [p for p in pulses if p["mode"] == "AUTO"]
    res.append(_lockout(pulses, auto, tg))
    res.append(_only_when_dry(t.rows, auto, tg))
    res.append(_boot_pulse(t, tg))
    return res


def _lockout(pulses, auto, tg):
    if len(auto) < 1 or len(pulses) < 2:
        return _r(4, "pump.lockout_10min", "NODATA", "fewer than two pump pulses in the log")
    bad = []
    for a, b in zip(pulses, pulses[1:]):
        gap = b["t_s"] - a["t_s"]
        if b["mode"] == "AUTO" and gap < tg.pump_lockout_s - tg.sample_tol_s:
            note = " across a reset" if a["boot"] != b["boot"] else ""
            bad.append(f"pulses {gap:.0f} s apart{note} (t={b['t_s']:.0f})")
    if bad:
        return _r(4, "pump.lockout_10min", "FAIL", "; ".join(bad))
    return _r(4, "pump.lockout_10min", "PASS", f"{len(pulses)} pulses, all AUTO gaps >= {tg.pump_lockout_s:.0f} s")


def _only_when_dry(rows, auto, tg):
    if not auto:
        return _r(4, "pump.only_when_dry", "NODATA", "no AUTO pump pulse")
    bad = []
    for p in auto:
        prev = rows[p["row"] - 1] if p["row"] > 0 else p
        soils = _vals(p["soil"], prev["soil"])
        if soils and min(soils) >= tg.soil_pump_on:
            bad.append(f"t={p['t_s']:.0f} soil={min(soils)}")
    if bad:
        return _r(4, "pump.only_when_dry", "FAIL", f"AUTO pulse with soil >= {tg.soil_pump_on}: " + "; ".join(bad))
    return _r(4, "pump.only_when_dry", "PASS", f"{len(auto)} AUTO pulse(s), soil < {tg.soil_pump_on} each time")


def _boot_pulse(t, tg):
    hits, checked = [], 0
    for e in (e for e in t.events if e["kind"] == "BOOT"):
        after = [r for r in t.rows[e["after_row"]:] if r["boot"] == t.rows[e["after_row"]]["boot"]] \
            if e["after_row"] < len(t.rows) else []
        if not after:
            continue
        checked += 1
        t0 = after[0]["t_s"]
        for r in after:
            if r["t_s"] - t0 > tg.boot_holdoff_s:
                break
            if r["mode"] == "AUTO" and r["pump"] == 1:
                hits.append(f"AUTO pump pulse {r['t_s'] - t0:.0f} s after reset (t={r['t_s']:.0f})")
                break
    if not checked:
        return _r(4, "pump.boot_pulse", "NODATA", "no reset (boot banner) followed by rows in the log")
    if hits:
        return _r(4, "pump.boot_pulse", "WARN", "; ".join(hits) + " (lockout is RAM-only, known risk)")
    return _r(4, "pump.boot_pulse", "PASS", f"{checked} reset(s), no pulse in first {tg.boot_holdoff_s:.0f} s")


# ------------------------------------------------------------------ step 5 cooler
def step5_cooler(t, tg=Targets()):
    return [_cooler_thresholds(t.rows, tg), _cooler_min_times(t.rows, tg), _pulldown(t.rows, tg)]


def _cooler_thresholds(rows, tg):
    n, bad = 0, []
    for a, b in _pairs(rows):
        if a["cool"] is None or b["cool"] is None or a["cool"] == b["cool"]:
            continue
        n += 1
        temps = _vals(a["temp_ctrl"], b["temp_ctrl"])
        if b["cool"] == 1 and not (temps and max(temps) > tg.t_cool_on - tg.round_tol):
            bad.append(f"ON at t={b['t_s']:.0f} with T={_fmt(max(temps)) if temps else 'ERR'}")
        if b["cool"] == 0 and temps and min(temps) > tg.t_cool_off + tg.round_tol:
            bad.append(f"OFF at t={b['t_s']:.0f} with T={_fmt(min(temps))}")
    if not n:
        return _r(5, "cooler.thresholds", "NODATA", "no cooler state change in AUTO mode")
    if bad:
        return _r(5, "cooler.thresholds", "FAIL", "; ".join(bad))
    return _r(5, "cooler.thresholds", "PASS", f"{n} change(s) respect ON > {tg.t_cool_on} / OFF <= {tg.t_cool_off} C")


def _cooler_min_times(rows, tg):
    limit = tg.cooler_min_s - tg.sample_tol_s
    run, prev, verdicts, bad = None, None, 0, []
    for r in rows:
        if r["cool"] is None or r["mode"] != "AUTO":
            run, prev = None, None
            continue
        new_boot = prev is None or r["boot"] != prev["boot"]
        if new_boot:
            known = r["boot"] > 0
            run = {"state": r["cool"], "t": r["t_s"], "known": known, "reset": known}
            if known and r["cool"] == 1:
                bad.append(f"cooler ON in the first sample after a reset (t={r['t_s']:.0f})")
                verdicts += 1
        elif r["cool"] != run["state"]:
            if run["known"]:
                dur, verdicts = r["t_s"] - run["t"], verdicts + 1
                if dur < limit:
                    kind = "OFF" if run["state"] == 0 else "ON"
                    after = " after a reset" if run["reset"] else ""
                    bad.append(f"{kind} for only {dur:.0f} s{after} (t={run['t']:.0f}-{r['t_s']:.0f})")
            run = {"state": r["cool"], "t": r["t_s"], "known": True, "reset": False}
        prev = r
    if not verdicts:
        return _r(5, "cooler.min_times_3min", "NODATA", "no complete ON or OFF period in AUTO mode")
    if bad:
        return _r(5, "cooler.min_times_3min", "FAIL", "; ".join(bad))
    return _r(5, "cooler.min_times_3min", "PASS", f"{verdicts} period(s) all >= {tg.cooler_min_s:.0f} s")


def _pulldown(rows, tg):
    name = "cooler.pulldown_25_to_18"
    start = next((r for r in rows if r["temp_ctrl"] is not None
                  and r["temp_ctrl"] >= tg.pulldown_start_c - 0.5), None)
    if start is None:
        return _r(5, name, "NODATA", f"temperature never reached {tg.pulldown_start_c} C")
    end = next((r for r in rows[start["row"]:] if r["temp_ctrl"] is not None
                and r["temp_ctrl"] <= tg.pulldown_target_c), None)
    if end is None:
        low = min(_vals(*(r["temp_ctrl"] for r in rows[start["row"]:])))
        return _r(5, name, "WARN", f"{tg.pulldown_target_c} C not reached in the log (min {_fmt(low)} C)")
    dt = end["t_s"] - start["t_s"]
    return _r(5, name, "PASS", f"{dt:.0f} s ({dt / 60:.1f} min) from {_fmt(start['temp_ctrl'])} to {_fmt(end['temp_ctrl'])} C")


# ------------------------------------------------------------------ step 6 auto mode
def _band(rows, key, lo, hi, label, unit, frac_min, name=None, valid=lambda r: True, hi_incl=True):
    vals = [r[key] for r in rows if r[key] is not None and valid(r)]
    if not vals:
        return _r(6, name, "NODATA", f"no valid {label} samples in AUTO mode")
    inside = [v for v in vals if (lo is None or v >= lo) and (hi is None or (v <= hi if hi_incl else v < hi))]
    frac = len(inside) / len(vals)
    detail = f"{frac * 100:.1f}% of {len(vals)} samples in band (min {_fmt(min(vals))}, max {_fmt(max(vals))} {unit})"
    return _r(6, name, "PASS" if frac >= frac_min else "FAIL", detail)


def step6_auto(t, tg=Targets()):
    rows = _auto(t.rows)
    res = [
        _band(rows, "temp_ctrl", tg.t_min, tg.t_max, "temperature", "C", tg.min_fraction, name="auto.temp_18_25"),
        _band(rows, "rh", tg.rh_min, tg.rh_max, "RH", "%", tg.min_fraction, name="auto.rh_85_90"),
        _band(rows, "co2", None, tg.co2_max, "CO2", "ppm", tg.min_fraction, name="auto.co2_below_1000",
              valid=_co2_ok, hi_incl=False),
        _run_length(rows, tg),
        _fan(rows, tg), _humidifier(rows, tg), _failsafe(rows), _warmup(rows),
        _unknown_cmds(t), _manual_time(t),
    ]
    return res


def _run_length(rows, tg):
    if not rows:
        return _r(6, "auto.run_length", "NODATA", "no AUTO rows")
    dur = rows[-1]["t_s"] - rows[0]["t_s"] + tg.sample_tol_s
    status = "PASS" if dur >= tg.min_run_s else "WARN"
    return _r(6, "auto.run_length", status, f"{dur / 3600:.2f} h of AUTO data (full run needs >= {tg.min_run_s / 3600:.1f} h)")


def _fan(rows, tg):
    n, bad = 0, []
    for a, b in _pairs(rows):
        if a["fan"] is None or b["fan"] is None or a["fan"] == b["fan"]:
            continue
        n += 1
        co2s = [r["co2"] for r in (a, b) if _co2_ok(r)]
        rhs = _vals(a["rh"], b["rh"])
        if b["fan"] == 1:
            if not ((co2s and max(co2s) > tg.co2_fan_on) or (rhs and max(rhs) > tg.rh_fan_on - tg.round_tol)):
                bad.append(f"ON at t={b['t_s']:.0f} without CO2 > {tg.co2_fan_on} or RH > {tg.rh_fan_on}")
        else:
            if (co2s and min(co2s) >= tg.co2_fan_off) or (rhs and min(rhs) >= tg.rh_fan_off + tg.round_tol):
                bad.append(f"OFF at t={b['t_s']:.0f} while CO2 >= {tg.co2_fan_off} or RH >= {tg.rh_fan_off}")
    return _result_changes("relay.fan_hysteresis", n, bad, "fan", "CO2 1000/800 ppm, RH 95/90 %")


def _humidifier(rows, tg):
    n, bad = 0, []
    for a, b in _pairs(rows):
        if a["hum"] is None or b["hum"] is None or a["hum"] == b["hum"]:
            continue
        n += 1
        rhs = _vals(a["rh"], b["rh"])
        if b["hum"] == 1 and not (rhs and min(rhs) < tg.rh_hum_on + tg.round_tol):
            bad.append(f"ON at t={b['t_s']:.0f} with RH {_fmt(min(rhs)) if rhs else 'ERR'}")
        if b["hum"] == 0 and rhs and max(rhs) < tg.rh_hum_off - tg.round_tol:
            bad.append(f"OFF at t={b['t_s']:.0f} with RH {_fmt(max(rhs))} < {tg.rh_hum_off}")
    return _result_changes("relay.humidifier_85_90", n, bad, "humidifier", "ON < 85 %, OFF >= 90 %")


def _result_changes(name, n, bad, label, rule):
    if not n:
        return _r(6, name, "NODATA", f"no {label} state change in AUTO mode")
    if bad:
        return _r(6, name, "FAIL", "; ".join(bad))
    return _r(6, name, "PASS", f"{n} change(s) match {rule}")


def _failsafe(rows):
    err_rows, bad = 0, []
    prev = {}
    for r in rows:
        checks = {"humidifier": r["hum"] == 1 and r["rh"] is None,
                  "cooler": r["cool"] == 1 and r["temp_ctrl"] is None,
                  "fans": r["fan"] == 1 and r["rh"] is None and not _co2_ok(r)}
        if r["rh"] is None or r["temp_ctrl"] is None:
            err_rows += 1
        for dev, violated in checks.items():
            if violated and prev.get(dev) is not None and prev[dev]["boot"] == r["boot"]:
                bad.append(f"{dev} still ON with its sensor ERR (t={r['t_s']:.0f})")
            prev[dev] = r if violated else None
    if not err_rows:
        return _r(6, "relay.failsafe_err", "NODATA", "no sensor ERR in AUTO rows")
    if bad:
        return _r(6, "relay.failsafe_err", "FAIL", "; ".join(bad[:5]))
    return _r(6, "relay.failsafe_err", "PASS", f"devices off whenever their sensor was ERR ({err_rows} row(s))")


def _warmup(rows):
    warm = [r for r in rows if r["co2warm"] == 1 and r["fan"] is not None]
    if not warm:
        return _r(6, "relay.co2_warmup_ignored", "NODATA", "no CO2 warm-up rows")
    bad = [r for r in warm if r["fanWhy"] and "CO2" in r["fanWhy"]]
    if bad:
        return _r(6, "relay.co2_warmup_ignored", "FAIL", f"fan driven by CO2 during warm-up (t={bad[0]['t_s']:.0f})")
    return _r(6, "relay.co2_warmup_ignored", "PASS", f"{len(warm)} warm-up row(s), fans ignored CO2")


def _unknown_cmds(t):
    unk = [e["cmd"] for e in t.events if e["kind"] == "CMD_UNKNOWN"]
    if unk:
        return _r(6, "auto.no_unknown_commands", "WARN",
                  f"{len(unk)} unknown serial command(s) {unk[:3]}: firmware enters MANUAL on any input")
    return _r(6, "auto.no_unknown_commands", "PASS", "no CMD,unknown lines")


def _manual_time(t):
    n = sum(1 for r in t.rows if r["mode"] == "MANUAL")
    sw = sum(1 for e in t.events if e["kind"] == "MODE" and e["mode"] == "MANUAL")
    if n or sw:
        return _r(6, "auto.manual_time", "WARN", f"{n} row(s) in MANUAL, {sw} switch(es) to MANUAL in the log")
    return _r(6, "auto.manual_time", "PASS", "log stayed in AUTO")


# ------------------------------------------------------------------ step 8
def step8_pulldown(t, tg=Targets()):
    rows = [r for r in t.rows if r["temp_ctrl"] is not None]
    if not rows:
        msg = "no temperature samples"
        return [_r(8, "pulldown.time_to_band", "NODATA", msg), _r(8, "pulldown.hold_18_25", "NODATA", msg)]
    hot = next((r for r in rows if r["temp_ctrl"] > tg.t_max), None)
    if hot is None:
        res = [_r(8, "pulldown.time_to_band", "NODATA", f"temperature never above {tg.t_max} C")]
        entry = rows[0]
    else:
        entry = next((r for r in rows[rows.index(hot):] if r["temp_ctrl"] <= tg.t_max), None)
        if entry is None:
            return [_r(8, "pulldown.time_to_band", "FAIL", f"never back to <= {tg.t_max} C (min "
                       f"{_fmt(min(r['temp_ctrl'] for r in rows))} C)"),
                    _r(8, "pulldown.hold_18_25", "NODATA", "band never entered")]
        dt = entry["t_s"] - hot["t_s"]
        res = [_r(8, "pulldown.time_to_band", "PASS", f"{dt:.0f} s ({dt / 60:.1f} min) from {_fmt(hot['temp_ctrl'])} to <= {tg.t_max} C")]
    after = rows[rows.index(entry):]
    inside = [r for r in after if tg.t_min <= r["temp_ctrl"] <= tg.t_max]
    frac = len(inside) / len(after)
    temps = [r["temp_ctrl"] for r in after]
    detail = f"{frac * 100:.1f}% of {len(after)} samples in {tg.t_min:.0f}-{tg.t_max:.0f} C (min {_fmt(min(temps))}, max {_fmt(max(temps))})"
    res.append(_r(8, "pulldown.hold_18_25", "PASS" if frac >= tg.min_fraction else "FAIL", detail))
    return res


# ------------------------------------------------------------------ aggregate
def run_all(t, tg=Targets()) -> List[CheckResult]:
    out = []
    for fn in (step2_fans, step3_humidifier, step4_pump, step5_cooler, step6_auto, step8_pulldown):
        out += fn(t, tg)
    return out


def summarize(results):
    s = {k: 0 for k in STATUSES}
    for r in results:
        s[r.status] += 1
    return s


def format_results(results) -> str:
    lines = [f"{'step':<5}{'status':<8}{'check':<30}detail"]
    for r in results:
        lines.append(f"{r.step:<5}{r.status:<8}{r.name:<30}{r.detail}")
    s = summarize(results)
    lines.append("summary: " + ", ".join(f"{k}={v}" for k, v in s.items()))
    return "\n".join(lines)
