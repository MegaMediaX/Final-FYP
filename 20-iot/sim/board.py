"""Device simulator: acts as the ESP32. Control and command safety are the sketch's fyp_core.h.

The chamber physics below is a crude toy to make values move. It predicts nothing about the box.
"""
import argparse
import ctypes
import hashlib
import hmac
import json
import math
import os
import random
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAN = float("nan")


def build_core(out_dir: Path) -> ctypes.CDLL:
    """Compile sim_core.cpp + fyp_core.h into a shared library and load it."""
    src, header = ROOT / "sim" / "sim_core.cpp", ROOT / "sketch" / "fyp_iot_client" / "fyp_core.h"
    tag = hashlib.sha256(src.read_bytes() + header.read_bytes()).hexdigest()[:12]
    lib_path = out_dir / f"fyp_core_{tag}.so"
    if not lib_path.exists():
        out_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC",
                        "-o", str(lib_path), str(src)], check=True)
    lib = ctypes.CDLL(str(lib_path))
    p, u, i, f, s = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_float, ctypes.c_char_p
    out = ctypes.POINTER(ctypes.c_char_p)
    signatures = {
        "fyp_new": ([u], p), "fyp_free": ([p], None), "fyp_link_ok": ([p, u], None),
        "fyp_tick": ([p, u, f, f, f, i, i, i], None), "fyp_state": ([p], i), "fyp_fan_why": ([p], s),
        "fyp_manual_left": ([p, u], u), "fyp_command": ([p, u, s, f, f, f, i, i, i, out], u),
        "fyp_set_setpoints": ([p, s], i), "fyp_setpoint": ([p, i, out], i),
    }
    for name, (args, result) in signatures.items():
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, result
    return lib


class Chamber:
    """Toy physics. A name in `faults` makes that sensor read ERR."""

    def __init__(self, seed: int = 1, noise: bool = True):
        self.rng = random.Random(seed)
        self.noise = noise
        self.temp, self.rh, self.co2, self.soil = 22.5, 87.0, 900.0, 66.0
        self.faults: set = set()  # any of "dht", "ds", "co2", "soil"

    def step(self, dt: float, fan: bool, hum: bool, cool: bool, pump: bool) -> None:
        self.temp += dt * (0.0030 * (27.0 - self.temp) / 5 - (0.012 if cool else 0.0))
        self.rh += dt * ((0.15 if hum else 0.0) - (0.06 if fan else 0.0) - 0.010)
        self.co2 += dt * (1.2 - (0.004 * max(self.co2 - 450, 0) if fan else 0.0))
        self.soil += dt * ((1.2 if pump else 0.0) - 0.004)
        self.rh, self.soil = min(max(self.rh, 30.0), 99.0), min(max(self.soil, 0.0), 100.0)

    def read(self) -> dict:
        def n(sigma):
            return self.rng.gauss(0, sigma) if self.noise else 0.0
        dht, ds = "dht" not in self.faults, "ds" not in self.faults
        t1 = round(self.temp - 0.3 + n(0.05), 2) if ds else None
        t2 = round(self.temp - 0.2 + n(0.05), 2) if ds else None
        soil = None if "soil" in self.faults else int(round(self.soil))
        return {"t1": t1, "t2": t2, "tavg": round((t1 + t2) / 2, 2) if ds else None,
                "airT": round(self.temp + n(0.05), 1) if dht else None,
                "rh": round(min(self.rh + n(0.3), 100), 1) if dht else None,
                "soil1": soil, "soil2": soil, "soil": soil,
                "co2": None if "co2" in self.faults else min(max(int(self.co2 + n(5)), 0), 10000)}


def sign(key: str, kind: str, boot: str, counter: int, body: bytes) -> str:
    message = f"{kind}\n{boot}\n{counter}\n".encode() + body
    return hmac.new(key.encode(), message, hashlib.sha256).hexdigest()


class Board:
    WARMUP_S = 180

    def __init__(self, lib, url: str, key: str, chamber: Chamber = None, remote: bool = True,
                 clock=time.monotonic, warmup_s: float = WARMUP_S, device: str = "board1"):
        self.device = device
        self.lib, self.url, self.key, self.remote, self.clock = lib, url.rstrip("/"), key, remote, clock
        self.chamber = chamber or Chamber()
        self.warmup_s = warmup_s
        self.boot_count = 0
        self.ctl = None
        self.reboot()

    def reboot(self) -> None:
        """Power cycle: RAM is lost (manual mode, acks, last command id). Set points are in NVS."""
        saved = self.setpoints() if self.ctl else None
        if self.ctl:
            self.lib.fyp_free(self.ctl)
        self.start = self.clock()
        self.ctl = self.lib.fyp_new(self._ms())
        if saved:
            self.lib.fyp_set_setpoints(self.ctl, ",".join(f"{k}:{v}" for k, v in saved.items()).encode())
        self.boot_count += 1
        self.boot = secrets.token_hex(4)
        self.counter = self.seq = self.last_id = 0
        self.acks: list = []
        self.values = self.chamber.read()
        self.last_step = self.start

    def _ms(self) -> int:
        return int(self.clock() * 1000) & 0xFFFFFFFF

    def _inputs(self):
        v = self.values

        def f(x):
            return NAN if x is None else float(x)
        return (f(v["airT"]), f(v["rh"]), f(v["tavg"]), -1 if v["co2"] is None else v["co2"],
                int(self.clock() - self.start < self.warmup_s), -1 if v["soil"] is None else v["soil"])

    def flags(self) -> dict:
        bits = self.lib.fyp_state(self.ctl)
        names = ("fan", "hum", "cool", "pump", "manual", "pump_blocked")
        return {name: bool(bits >> i & 1) for i, name in enumerate(names)}

    def setpoints(self) -> dict:
        out, name = {}, ctypes.c_char_p()
        for i in range(64):
            value = self.lib.fyp_setpoint(self.ctl, i, ctypes.byref(name))
            if name.value is None:
                break
            out[name.value.decode()] = value
        return out

    def step(self) -> None:
        """One pass of loop(): advance the chamber, read sensors, run the control rules."""
        now = self.clock()
        state = self.flags()
        self.chamber.step(max(now - self.last_step, 0.0), state["fan"], state["hum"], state["cool"], state["pump"])
        self.last_step = now
        self.values = self.chamber.read()
        self.lib.fyp_tick(self.ctl, self._ms(), *self._inputs())

    def status(self) -> dict:
        v, c, inputs = self.values, self.flags(), self._inputs()
        warm = bool(inputs[4])
        temp, src = (v["airT"], "airT") if v["airT"] is not None else (v["tavg"], "tavg")
        alerts = []

        def alert(condition, code, level):
            if condition:
                alerts.append({"code": code, "level": level})
        errors = [k for k, value in v.items() if value is None]
        uptime = int(self.clock() - self.start)
        alert(uptime < 600, "REBOOTED", "warn")
        alert(c["pump_blocked"], "PUMP_BLOCKED", "alarm")
        alert(c["manual"], "MANUAL_MODE", "alarm")
        alert(errors, "SENSOR_ERR", "warn")
        alert(warm, "CO2_WARMUP", "info")
        alert(v["co2"] is not None and not warm and v["co2"] > 1000, "CO2_HIGH", "warn")
        alert(temp is not None and temp > 25, "T_HIGH", "warn")
        alert(temp is not None and temp < 18, "T_LOW", "warn")
        alert(v["rh"] is not None and v["rh"] > 90, "RH_HIGH", "info")
        alert(v["rh"] is not None and v["rh"] < 85, "RH_LOW", "info")
        self.seq += 1
        return {
            "schema": "fyp-sensor-status/1", "source": "mock-synthetic",
            "device": {"uptime_s": uptime, "boot_count": self.boot_count, "reset_reason": "POWERON",
                       "heap_free": None, "fw": "fyp-iot-sim"},
            "net": {"mode": "STA", "rssi_dbm": -55},
            "sample": {"seq": self.seq, "age_s": 0.0, "stale": False, "time": None},
            "sensors": {**v, "co2warm": warm},
            "sensor_err": errors,
            "control": {"mode": "MANUAL" if c["manual"] else "AUTO", "fan": c["fan"], "hum": c["hum"],
                        "cool": c["cool"], "pump": c["pump"], "pump_blocked": c["pump_blocked"],
                        "fanWhy": self.lib.fyp_fan_why(self.ctl).decode(),
                        "temp_ctrl": temp, "temp_src": src if temp is not None else None},
            "alerts": alerts,
        }

    def request_body(self) -> bytes:
        return json.dumps({"proto": "fyp-iot/1", "status": self.status(), "setpoints": self.setpoints(),
                           "manual_left_s": self.lib.fyp_manual_left(self.ctl, self._ms()),
                           "remote": self.remote, "acks": self.acks}, allow_nan=False).encode()

    def handle_reply(self, text: str) -> None:
        self.lib.fyp_link_ok(self.ctl, self._ms())
        for line in text.splitlines():
            if line.startswith("sp=") and self.remote:
                self.lib.fyp_set_setpoints(self.ctl, line[3:].encode())
            elif line.startswith("cmd="):
                self._run(line[4:])

    def _run(self, line: str) -> None:
        head = line.split(",", 1)[0]
        if not (head.isascii() and head.isdigit()) or int(head) <= self.last_id:
            return  # unreadable or already handled
        if not self.remote:
            self.last_id = int(head)
            self.acks.append({"id": int(head), "result": "disabled"})
            return
        result = ctypes.c_char_p()
        cid = self.lib.fyp_command(self.ctl, self._ms(), line.encode(), *self._inputs(), ctypes.byref(result))
        if cid:
            self.last_id = cid
            self.acks.append({"id": cid, "result": result.value.decode()})

    def sync(self, timeout: float = 3.0) -> bool:
        """One call to the server. False on any failure; control is unaffected."""
        self.counter += 1
        body, sent = self.request_body(), list(self.acks)
        request = urllib.request.Request(self.url + "/api/v1/device/sync", data=body, headers={
            "Content-Type": "application/json", "X-FYP-Device": self.device, "X-FYP-Boot": self.boot, "X-FYP-Counter": str(self.counter),
            "X-FYP-Signature": sign(self.key, "req", self.boot, self.counter, body)})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via a proxy
        try:
            with opener.open(request, timeout=timeout) as response:
                answer = response.read(4096)
                signature = response.headers.get("X-FYP-Signature", "")
        except (urllib.error.URLError, OSError):
            return False
        expected = sign(self.key, "rsp", self.boot, self.counter, answer)
        if not hmac.compare_digest(signature.encode(), expected.encode()):
            return False
        self.acks = [a for a in self.acks if a not in sent]
        self.handle_reply(answer.decode())
        return True


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Simulated sensor board")
    parser.add_argument("--url", default="http://127.0.0.1:8770")
    parser.add_argument("--secrets", default=str(ROOT / "data" / "secrets.json"))
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between server calls")
    parser.add_argument("--device-id", default="board1", help="hosted server: the id from admin.py add-device")
    parser.add_argument("--no-remote", action="store_true", help="refuse all commands")
    parser.add_argument("--fault", action="append", default=[], choices=["dht", "ds", "co2", "soil"])
    parser.add_argument("--warmup", type=float, default=Board.WARMUP_S, help="CO2 warm-up seconds (demo: 10)")
    args = parser.parse_args(argv)
    key = os.environ.get("FYP_DEVICE_KEY")
    if not key:
        try:
            key = json.loads(Path(args.secrets).read_text())["device_key"]
        except (OSError, ValueError, KeyError):
            print(f"no device key: start the server first, or set FYP_DEVICE_KEY ({args.secrets})", file=sys.stderr)
            return 1
    with tempfile.TemporaryDirectory(prefix="fyp-iot-") as build_dir:
        lib = build_core(Path(build_dir))
    board = Board(lib, args.url, key, remote=not args.no_remote, warmup_s=args.warmup,
                  device=args.device_id)
    board.chamber.faults = set(args.fault)
    print(f"SIMULATED board -> {args.url} (Ctrl+C to stop)")
    last_sync, online = -math.inf, None
    try:
        while True:
            board.step()
            if time.monotonic() - last_sync >= args.interval:
                last_sync = time.monotonic()
                ok = board.sync()
                if ok != online:
                    print("server reachable" if ok else "server unreachable or rejected; control continues")
                    online = ok
            time.sleep(0.2)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
