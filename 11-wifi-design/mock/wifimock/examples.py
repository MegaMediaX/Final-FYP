"""Example payloads (examples/*.json), built from WP1 (08-control-sim) states.

Values are illustrative: what the board WOULD send in that state. heap_free and rssi_dbm
are plausible numbers, not measurements. Regenerate files with tools/gen_examples.py.
"""
from .status import build_status, empty_status

FW = "wp5-example"


def _row(**kw) -> dict:
    row = {"boot": 3, "t1": 22.31, "t2": 22.66, "tavg": 22.48, "airT": 22.4, "rh": 87.5,
           "soil1": 72, "soil2": 74, "soil": 73, "co2": 820, "co2warm": 0, "mode": "AUTO",
           "fan": 0, "hum": 0, "cool": 0, "pump": 0, "fanWhy": "-"}
    row.update(kw)
    return row


def _board(row: dict, **kw) -> dict:
    base = {"seq": 240, "age_s": 1.2, "uptime_s": 1201, "boot_count": 3, "source": "board",
            "net_mode": "STA", "rssi_dbm": -61, "reset_reason": "POWERON",
            "heap_free": 182340, "fw": FW}
    base.update(kw)
    return build_status(row, **base)


def build_examples() -> dict:
    return {
        "01-normal-auto": _board(_row()),
        # WP1 S1: H0 sent while the cooler ran, then DHT22 and both DS18B20 lost.
        "02-manual-after-h0-dht-and-ds-err": _board(
            _row(mode="MANUAL", cool=1, t1=None, t2=None, tavg=None, airT=None, rh=None),
            seq=300, uptime_s=1501),
        # WP1 S4: CO2 sensor ERR alone, fans follow RH only.
        "03-co2-err-fans-on-rh": _board(_row(co2=None, rh=95.4, fan=1, fanWhy="RH")),
        # WP1 R4/R2 context: 15 s after a brown-out reset, CO2 warming up, cooler already on.
        "04-boot-co2-warmup": _board(
            _row(co2=410, co2warm=1, airT=24.6, t1=24.40, t2=24.70, tavg=24.55, cool=1),
            seq=3, age_s=0.4, uptime_s=15, boot_count=7, reset_reason="BROWNOUT"),
        # Control loop alive but no new snapshot for 42 s (sensor cycle stuck).
        "05-stale": _board(_row(), age_s=42.0, uptime_s=1243),
        # Pump lockout active after a panic reset 6.7 min ago (proposal 08 WARN pump_blocked).
        "07-pump-blocked-after-panic": _board(
            _row(pump_blocked=1, soil=31, soil1=30, soil2=32),
            seq=80, uptime_s=400, boot_count=9, reset_reason="PANIC"),
        # First seconds after boot, running its own access point.
        "06-no-snapshot-yet": empty_status(uptime_s=2, source="board", boot_count=8,
                                           net_mode="AP"),
    }
