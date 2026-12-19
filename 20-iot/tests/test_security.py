"""Authentication, replay, host/CORS, limits, static files, startup."""
import json
import os
import signal
import socket
import stat
import subprocess
import sys
import time
import urllib.request

import pytest

import board as board_module
import server as server_module
from conftest import KEYS, ROOT

SYNC = "/api/v1/device/sync"


@pytest.mark.parametrize("method,path", [
    ("GET", "/api/v1/latest"), ("GET", "/api/v1/history"), ("GET", "/api/v1/setpoints"), ("PUT", "/api/v1/mode"),
    ("POST", "/api/v1/commands"), ("PUT", "/api/v1/setpoints"), ("POST", "/api/v1/mold"),
    ("GET", "/api/v1/commands/1"),
])
@pytest.mark.parametrize("token", [None, "wrong-token-0123456789", KEYS["device_key"]])
def test_every_route_needs_the_user_token(rig, method, path, token):
    body = {"mode": "MANUAL"} if method != "GET" else None
    assert rig.call(method, path, body, token=token)[0] == 401
    assert rig.api("GET", "commands")["commands"] == []


def test_health_is_open_and_says_nothing_else(rig):
    status, body, headers = rig.call("GET", "/api/v1/health", token=None)
    assert status == 200 and set(body) == {"ok", "api", "server_time", "auth"}
    assert headers["Cache-Control"] == "no-store" and "Python" not in headers["Server"]


def test_token_guessing_is_rate_limited(rig):
    for _ in range(10):
        assert rig.call("GET", "/api/v1/latest", token="wrong-token-0123456789")[0] == 401
    assert rig.call("GET", "/api/v1/latest")[0] == 429
    rig.clock.now += 61
    assert rig.call("GET", "/api/v1/latest")[0] == 200


def test_writes_are_rate_limited(rig):
    codes = [rig.call("PUT", "/api/v1/setpoints", {"t_cool_on": 24})[0] for _ in range(61)]
    assert codes[-1] == 429 and codes[:60] == [200] * 60


def signed(rig, counter, boot="0a0b0c0d", key=KEYS["device_key"], body=None):
    body = body if body is not None else rig.board.request_body()
    headers = {"X-FYP-Boot": boot, "X-FYP-Counter": str(counter),
               "X-FYP-Signature": board_module.sign(key, "req", boot, counter, body)}
    return rig.call("POST", SYNC, token=None, headers=headers, raw=body)


def test_device_route_rejects_forged_replayed_and_token_only_messages(rig):
    assert signed(rig, 5, key="another-key-0123456789")[0] == 401
    assert rig.call("POST", SYNC, {"proto": "fyp-iot/1"})[0] == 401, "a user token is not a device key"
    body = rig.board.request_body()
    status, reply, headers = signed(rig, 5, body=body)
    assert status == 200 and reply.startswith(b"v=1")
    assert headers["X-FYP-Signature"] == board_module.sign(KEYS["device_key"], "rsp", "0a0b0c0d", 5, reply)
    assert signed(rig, 5, body=body)[0] == 401, "replay"
    assert signed(rig, 4)[0] == 401, "old counter"


@pytest.mark.parametrize("change", [
    lambda m: m["status"]["sensors"].update(airT=500), lambda m: m["status"]["sensors"].update(extra=1),
    lambda m: m["status"]["control"].update(mode="OFF"), lambda m: m["status"].update(alerts=[{"code": []}]),
    lambda m: m.update(acks=[{"id": -1, "result": "ok"}]), lambda m: m["setpoints"].pop("t_cool_on"),
    lambda m: m.update(manual_left_s=10**9), lambda m: m.update(proto="x"),
])
def test_signed_but_invalid_board_messages_are_rejected(rig, change):
    message = json.loads(rig.board.request_body())
    change(message)
    assert signed(rig, 9, body=json.dumps(message).encode())[0] == 400
    assert rig.api("GET", "latest")["status"]["sensors"]["airT"] < 50


def test_board_ignores_a_reply_with_a_bad_signature(rig):
    rig.api("PUT", "mode", {"mode": "MANUAL"}, expect=202)
    rig.board.key = "another-key-0123456789"
    assert rig.board.sync() is False
    assert not rig.board.flags()["manual"]


@pytest.mark.parametrize("raw,content_type,expected", [
    (b"{", "application/json", 400), (b'{"t_cool_on": NaN}', "application/json", 400),
    (b"[" * 5000 + b"]" * 5000, "application/json", 400), (b"{}", "text/plain", 415),
    (b" " * 20000, "application/json", 413),
])
def test_bad_bodies(rig, raw, content_type, expected):
    status = rig.call("PUT", "/api/v1/setpoints", raw=raw, headers={"Content-Type": content_type})[0]
    assert status == expected


def test_unknown_routes_and_methods(rig):
    assert rig.call("GET", "/api/v1/nope")[0] == 404
    assert rig.call("DELETE", "/api/v1/latest")[0] == 405
    assert rig.call("POST", "/api/v1/latest", {})[0] == 405
    assert rig.call("GET", "/api/v1/commands/999")[0] == 404
    assert rig.call("GET", "/")[0] == 404, "no front end configured"


def test_foreign_host_header_is_refused(rig):
    for method in ("GET", "OPTIONS"):
        status = rig.call(method, "/api/v1/latest", headers={"Host": "evil.example:8770"})[0]
        assert status == 403


def test_cors_only_for_the_configured_origin(make_rig):
    rig = make_rig(cors="http://127.0.0.1:5173")
    status, _, headers = rig.call("OPTIONS", "/api/v1/latest", headers={"Origin": "http://127.0.0.1:5173"})
    assert status == 204 and headers["Access-Control-Allow-Origin"] == "http://127.0.0.1:5173"
    headers = rig.call("GET", "/api/v1/latest", headers={"Origin": "http://evil.example"})[2]
    assert headers["Access-Control-Allow-Origin"] != "http://evil.example"


def test_static_front_end_cannot_escape_its_folder(make_rig, tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<p>farm</p>")
    (site / ".env").write_text("hidden")
    (tmp_path / "secret.txt").write_text("outside")
    (site / "link.txt").symlink_to(tmp_path / "secret.txt")
    rig = make_rig(static=str(site))
    assert rig.call("GET", "/", token=None)[1] == b"<p>farm</p>"
    assert rig.call("HEAD", "/index.html", token=None)[0] == 200
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/link.txt", "/.env", "/nope", "/%00"):
        assert rig.call("GET", path, token=None)[0] == 404, path
    assert rig.call("POST", "/index.html", {})[0] == 405


def test_secrets_are_generated_private_and_validated(tmp_path, monkeypatch):
    monkeypatch.delenv("FYP_API_TOKEN", raising=False)
    monkeypatch.delenv("FYP_DEVICE_KEY", raising=False)
    path = tmp_path / "data" / "secrets.json"
    first = server_module.load_secrets(path)
    assert server_module.load_secrets(path) == first and first["user_token"] != first["device_key"]
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    for bad in ("short", first["device_key"]):
        monkeypatch.setenv("FYP_API_TOKEN", bad)
        with pytest.raises(SystemExit):
            server_module.load_secrets(path)


def test_wildcard_bind_needs_an_allowed_host(capsys):
    with pytest.raises(SystemExit):
        server_module.main(["--host", "0.0.0.0"])
    assert "--allow-host" in capsys.readouterr().err


def test_real_processes_end_to_end(tmp_path):
    """Start server and simulator exactly as the run instructions say, on loopback."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("FYP_")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen([sys.executable, str(ROOT / "server" / "server.py"), "--port", str(port),
                               "--data", str(tmp_path)], stdout=subprocess.PIPE, text=True, env=env)
    board = None
    try:
        assert "127.0.0.1" in server.stdout.readline()
        board = subprocess.Popen([sys.executable, str(ROOT / "sim" / "board.py"), "--url", url, "--secrets",
                                  str(tmp_path / "secrets.json"), "--interval", "0.3", "--warmup", "0"], env=env)
        token = json.loads((tmp_path / "secrets.json").read_text())["user_token"]
        request = urllib.request.Request(url + "/api/v1/latest", headers={"Authorization": f"Bearer {token}"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline, latest = time.monotonic() + 60, {"status": None}
        while latest["status"] is None and time.monotonic() < deadline:
            time.sleep(0.3)
            latest = json.load(opener.open(request, timeout=5))
        assert latest["board"]["online"] and latest["board"]["simulated"]
    finally:
        for process in (board, server):
            if process:
                process.send_signal(signal.SIGINT)
                process.wait(timeout=10)


def test_static_files_are_compressed_and_revalidated(make_rig, tmp_path):
    import gzip
    site = tmp_path / "site"
    site.mkdir()
    (site / "app.js").write_text("const farm = 1;\n" * 200)
    rig = make_rig(static=str(site))
    plain = rig.call("GET", "/app.js", token=None)
    assert plain[2]["Content-Encoding"] is None and plain[2]["Cache-Control"] == "no-cache"
    _, data, headers = rig.call("GET", "/app.js", token=None, headers={"Accept-Encoding": "gzip, br"})
    assert headers["Content-Encoding"] == "gzip" and gzip.decompress(data) == plain[1] and len(data) < len(plain[1])
    again = {"Accept-Encoding": "gzip", "If-None-Match": headers["ETag"]}
    assert rig.call("GET", "/app.js", token=None, headers=again)[:2] == (304, b"")
    refused = rig.call("GET", "/app.js", token=None, headers={"Accept-Encoding": "gzip;q=0"})[2]
    assert refused["Content-Encoding"] is None
    (site / "app.js").write_text("changed")
    assert rig.call("GET", "/app.js", token=None, headers=again)[0] == 200
    assert rig.call("GET", "/api/v1/latest")[2]["Cache-Control"] == "no-store"
