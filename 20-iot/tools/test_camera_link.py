"""Check that the camera board's upload is accepted by the server.

Takes the body format straight from iot_link.h, fills it with sample readings, signs it like the
board does, and posts it to a server started on this computer. No hardware needed.

    python tools/test_camera_link.py [path/to/iot_link.h]

The header defaults to the final camera-board sketch; pass another one (e.g. the older one's) to
check that instead.
"""
import hashlib
import hmac
import json
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

IOT = pathlib.Path(__file__).resolve().parents[1]
HEADER = (pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else
          IOT.parent / "23-firmware" / "final" / "camera_board_final" / "iot_link.h")


def c_strings(text):
    return "".join(json.loads('"%s"' % part) for part in re.findall(r'"((?:[^"\\]|\\.)*)"', text))


def body_format():
    src = HEADER.read_text(encoding="utf-8")
    points = c_strings(re.search(r"#define IOT_SETPOINTS (.*?)\n\n", src, re.S).group(1))
    block = re.search(r"IOT_BODY\[\] =(.*?);\n\n", src, re.S).group(1)
    return c_strings(block.replace("IOT_SETPOINTS", json.dumps(points)))


def body(seq, water_ok=True, missing_co2=False, reset_reason=None):
    alerts = [] if water_ok else ['{"code":"WATER_LOW","level":"alarm"}']
    if reset_reason:
        alerts.append('{"code":"REBOOTED","level":"%s"}' % ("warn" if reset_reason in ("POWERON", "SW", "EXT")
                                                             else "alarm"))
    fmt = body_format()
    has_reset = '"reset_reason":%s' in fmt     # the older header has a fixed null here
    return fmt % ((120,) + (('"%s"' % reset_reason if reset_reason else "null",) if has_reset else ()) + (
        200000, -55, seq, 1.0, "false",
        "22.31", "22.44", "22.38", "22.6", "87.4", "66", "68", "67", "null" if missing_co2 else "912", "false",
        '"co2"' if missing_co2 else "",
        "AUTO", "false", "false", "true", "false", "false", "-", "22.6", '"airT"', "false",
        "true" if water_ok else "false", ",".join(alerts)))


def main():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with tempfile.TemporaryDirectory() as data:
        server = subprocess.Popen([sys.executable, str(IOT / "server" / "server.py"), "--port", str(port),
                                   "--data", data], stdout=subprocess.DEVNULL)
        try:
            base = f"http://127.0.0.1:{port}/api/v1"
            for _ in range(50):
                try:
                    urllib.request.urlopen(base + "/health", timeout=1)
                    break
                except OSError:
                    time.sleep(0.2)
            key = json.loads((pathlib.Path(data) / "secrets.json").read_text())["device_key"]
            for counter, kwargs in enumerate(({}, {"water_ok": False}, {"missing_co2": True},
                                                   {"reset_reason": "BROWNOUT"}), 1):
                payload = body(counter, **kwargs)
                boot = "0badcafe"
                signature = hmac.new(key.encode(), f"req\n{boot}\n{counter}\n{payload}".encode(),
                                     hashlib.sha256).hexdigest()
                urllib.request.urlopen(urllib.request.Request(base + "/device/sync", payload.encode(), {
                    "Content-Type": "application/json", "X-FYP-Device": "board1", "X-FYP-Boot": boot,
                    "X-FYP-Counter": str(counter), "X-FYP-Signature": signature}), timeout=5)
                token = json.loads((pathlib.Path(data) / "secrets.json").read_text())["user_token"]
                latest = json.load(urllib.request.urlopen(urllib.request.Request(
                    base + "/latest", headers={"Authorization": "Bearer " + token}), timeout=5))
                codes = [a["code"] for a in latest["alarms"]]
                assert latest["board"]["online"] and latest["actuators"]["heat"] is False
                assert latest["actuators"]["cool"] is True
                assert ("WATER_LOW" in codes) == (not kwargs.get("water_ok", True)), codes
                assert (latest["status"]["sensors"]["co2"] is None) == kwargs.get("missing_co2", False)
                print("accepted", kwargs or "normal readings", codes)
        finally:
            server.terminate()
            server.wait(timeout=10)
    print("PASS")


if __name__ == "__main__":
    main()
