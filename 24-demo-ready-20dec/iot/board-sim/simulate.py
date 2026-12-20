"""End-to-end test on this computer: real board link code -> local copy of the Chamber app server.

    python3 simulate.py SERVER_IOT_DIR      (the 20-iot folder of the server version to test)

Needs g++ and libssl-dev. No hardware, no internet. Uses a throwaway test key, never printed.
The server runs as the live one does: open mode, demo data, prefix /chamber, device added with admin.py.
"""
import json, pathlib, shutil, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
FW = HERE.parents[1] / "firmware" / "final"
IOT = pathlib.Path(sys.argv[1]).resolve()

# name, probes dht soil co2 warm manual fan hum cool heat pump blocked uptime reset age t1ok
SCENARIOS = [
    ("all sensors, just booted",        "2 1 1 1 0 0 1 1 1 0 0 0 30 0 1 1"),
    ("as on 20 Dec: no CO2, warming",   "2 1 1 0 1 0 0 1 0 0 0 0 900 0 1 1"),
    ("heating, running a while",        "2 1 1 1 0 0 0 0 0 1 0 0 5000 0 1 1"),
    ("manual, pump blocked",            "2 1 1 1 0 1 1 0 0 0 1 1 6000 0 1 1"),
    ("no sensor reads at all",          "0 0 0 0 1 0 0 0 0 0 0 0 7000 0 1 0"),
    ("sensor wire loose 20 s (stale)",  "2 1 1 1 0 0 0 0 0 0 0 0 8000 0 20 1"),
    ("longest case",                    "2 1 1 1 0 1 1 1 1 1 1 1 599 7 99999 1"),
]

def get(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        return json.load(r)

def post(url, headers, body):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=5) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    base = f"http://127.0.0.1:{port}/chamber"
    data = tmp / "data"
    admin = subprocess.run([sys.executable, str(IOT / "server/admin.py"), "--data", str(data), "add-device", "board1", "board"],
                           capture_output=True, text=True, check=True)
    key = admin.stdout.strip().splitlines()[-1]

    src = tmp / "src"; shutil.copytree(HERE / "stubs", src)
    shutil.copy(FW / "camera_board_final/iot_link.h", src)
    shutil.copy(HERE / "harness.cpp", src)
    (src / "secrets.h").write_text(f'#define WIFI_SSID "x"\n#define WIFI_PASS "x"\n#define SERVER_URL "{base}"\n'
                                   f'#define DEVICE_ID "board1"\n#define DEVICE_KEY "{key}"\n')
    ino = (FW / "sensor_board_final/sensor_board_final.ino").read_text()
    start = ino.index("// Name of the reason for the last reset"); end = ino.index("\nvoid setup()", start)
    (src / "link_send.inc").write_text(ino[start:end])
    subprocess.run(["g++", "-std=c++17", "-I", str(src), str(src / "harness.cpp"), "-o", str(tmp / "board"), "-lcrypto"], check=True)

    def board(rows):
        out = subprocess.run([str(tmp / "board")], input="\n".join(rows) + "\n", capture_output=True, text=True, check=True).stdout
        for block in filter(None, out.split("\n\n")):
            lines = block.split("\n")
            yield {"line": lines[0][5:], "url": lines[1][4:], "body": lines[-1][5:].encode(),
                   "headers": {"Content-Type": "application/json", **dict(h.split(": ", 1) for h in lines[2:-1])}}

    server = subprocess.Popen([sys.executable, str(IOT / "server/server.py"), "--port", str(port), "--data", str(data),
                               "--prefix", "/chamber", "--open", "--demo", "--bays", "1"], stdout=subprocess.DEVNULL)
    failed = 0
    try:
        for _ in range(50):
            try:
                get(base + "/api/v1/health"); break
            except OSError:
                time.sleep(0.2)
        assert get(base + "/api/v1/latest")["demo"] is True
        # A reset reason is fixed at boot, so run each reset kind as its own "boot" of the harness.
        requests = list(board([row for _, row in SCENARIOS[:-1]]))
        requests.append(next(board([SCENARIOS[-1][1]])))
        for n, ((name, _), req) in enumerate(zip(SCENARIOS, requests)):
            if n == len(SCENARIOS) - 1:       # separate boot: new boot id, signed again by the same C code
                import hashlib, hmac
                req["headers"]["X-FYP-Boot"] = "0000beef"
                msg = b"req\n0000beef\n" + req["headers"]["X-FYP-Counter"].encode() + b"\n" + req["body"]
                req["headers"]["X-FYP-Signature"] = hmac.new(key.encode(), msg, hashlib.sha256).hexdigest()
            code, text = post(req["url"], req["headers"], req["body"])
            sizes = f"line {len(req['line']) + 1} B, body {len(req['body'])} B"
            if code != 200:
                failed += 1; print(f"FAIL {code}  {name}  ({sizes})  {text[:200]}"); continue
            latest = get(base + "/api/v1/latest"); status = latest["status"]
            print(f"200  {name}  ({sizes})  heat={latest['actuators'].get('heat')}  alarms={[a['code'] for a in latest['alarms']]}")
            assert latest["demo"] is False and latest["board"]["online"] and not latest["board"]["simulated"]
            sent = json.loads(req["body"])["status"]
            assert status["sensors"] == sent["sensors"] and latest["actuators"]["cool"] == sent["control"]["cool"]
            assert latest["mode"]["remote_commands_enabled"] is False
        if not failed:
            req = requests[0]
            for what, headers in (("replayed request", req["headers"]),
                                  ("wrong signature", {**req["headers"], "X-FYP-Counter": "999", "X-FYP-Signature": "0" * 64})):
                code, _ = post(req["url"], headers, req["body"])
                print(f"{code}  {what} is refused"); assert code == 401
    finally:
        server.terminate(); server.wait(timeout=10)
print("FAILED" if failed else "PASS")
sys.exit(1 if failed else 0)
