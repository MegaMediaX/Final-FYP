"""Local HTTP server for fyp-iot-api/1 (see ../API.md). Python standard library only."""
import argparse
import calendar
import gzip
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import validate
from accounts import Accounts
from check import MAX_UPLOAD, CheckFlow, Mailer, load_opinion
from demo import Demo
from store import Refused, Store, iso

ROOT = Path(__file__).resolve().parent.parent
MAX_BODY = 16 * 1024
CAMERAS = ("CAM1", "CAM2")
CAMERA_FRESH_S = 200  # a photo is scored about every minute; older than this means the check is not running
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
ROUTES = {"health": "GET", "latest": "GET", "history": "GET", "actuators": "GET", "alarms": "GET",
          "mode": "PUT", "commands": "GET POST", "setpoints": "GET PUT", "mold": "GET POST",
          "mold/history": "GET", "mold/cameras": "GET", "mold-schedule": "GET PUT", "device/sync": "POST",
          "check": "GET POST", "check/next": "GET", "check/step": "POST", "check/result": "POST"}
HOSTED_ROUTES = {"login": "POST", "logout": "POST"}
LOGIN_FILES = Path(__file__).resolve().parent / "login"


def load_secrets(path: Path) -> dict:
    """Environment first, else the secrets file (created with random values, mode 0600)."""
    values = {"user_token": os.environ.get("FYP_API_TOKEN"), "device_key": os.environ.get("FYP_DEVICE_KEY")}
    if not all(values.values()):
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as handle:
                json.dump({"user_token": secrets.token_urlsafe(24), "device_key": secrets.token_hex(32)}, handle)
        stored = json.loads(path.read_text())
        values = {k: v or stored.get(k) for k, v in values.items()}
    for name, value in values.items():
        if not isinstance(value, str) or len(value) < 16 or not value.isascii():
            raise SystemExit(f"{name} must be at least 16 ASCII characters")
    if values["user_token"] == values["device_key"]:
        raise SystemExit("user token and device key must differ")
    return values


class Limiter:
    """At most `count` events per `window` seconds for each key."""

    def __init__(self, count: int, window: float, clock):
        self.count, self.window, self.clock = count, window, clock
        self.events: dict = {}
        self.lock = threading.Lock()

    def _recent(self, key) -> list:
        now = self.clock()
        self.events[key] = [t for t in self.events.get(key, []) if now - t < self.window]
        return self.events[key]

    def blocked(self, key) -> bool:
        with self.lock:
            return len(self._recent(key)) >= self.count

    def add(self, key) -> None:
        with self.lock:
            self._recent(key).append(self.clock())


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code = status, code


class App:
    def __init__(self, store: Store, keys: dict, hosts: set, cors: str = None, static: str = None,
                 clock=time.time, accounts: Accounts = None, trust_proxy: bool = False, prefix="",
                 open_mode: bool = False, bays: int = 2, demo: bool = False):
        self.prefix = "/" + prefix.strip("/") if prefix.strip("/") else ""
        if not re.fullmatch(r"(/[A-Za-z0-9_-]+)*", self.prefix):
            raise ValueError("prefix may only hold letters, digits, - and _ between slashes")
        """With `accounts` the server is in hosted mode: people sign in and `keys` is not used."""
        self.store, self.keys, self.clock = store, keys, clock
        self.accounts, self.trust_proxy = accounts, trust_proxy
        if open_mode and accounts is None:
            raise ValueError("open mode needs the accounts database for the device keys")
        if not 1 <= bays <= validate.MAX_BAYS:
            raise ValueError(f"bays must be 1 to {validate.MAX_BAYS}")
        self.open, self.bays = open_mode, bays
        self.auth = "open" if open_mode else "accounts" if accounts else "token"
        self.demo = Demo(store, clock, bays) if demo else None
        self.schedule_writes = Limiter(10, 60, clock)  # anonymous in open mode: per address and in total
        self.all_schedule_writes = Limiter(30, 60, clock)
        self.checks = CheckFlow(clock, load_opinion(), Mailer())
        self.check_starts = Limiter(4, 60, clock)  # anonymous in open mode: per address and in total
        self.all_check_starts = Limiter(10, 60, clock)
        self.hosts = {h.lower() for h in hosts}
        self.cors = cors
        self.static = Path(static).resolve() if static else None
        self.bad_auth = Limiter(10, 60, clock)
        self.writes = Limiter(60, 60, clock)
        self.bad_device = Limiter(20, 60, clock)
        self.bad_login = Limiter(5, 300, clock)  # per address and per user name

    # ---- views ----
    def view(self) -> Store:
        """What readers see: demo data only until a real board has ever reported. Never mixed."""
        return self.demo.store if self.demo and not self.store.board_seen() else self.store

    def mode_view(self):
        last = self.view().last
        if not last:
            return None
        return {"value": last["status"]["control"]["mode"], "manual_left_s": last["manual_left_s"],
                "remote_commands_enabled": last["remote"] and not self.open}

    def actuator_view(self):
        last = self.view().last
        if not last:
            return None
        control = last["status"]["control"]
        return {k: control[k] for k in ("fan", "hum", "cool", "heat", "pump") if k in control}

    def setpoint_view(self) -> dict:
        store = self.view()
        desired, reported = store.desired(), store.reported()
        if self.open:  # nothing is sent to the board here, so its own targets are the targets
            desired = reported or desired
        return {"desired": desired, "reported": reported, "in_sync": desired == reported,
                "limits": {k: list(v) for k, v in validate.LIMITS.items()}}

    def schedule_view(self) -> dict:
        view, now = self.view(), self.clock()
        saved = self.store.schedule(self.bays)
        interval = saved["interval_hours"] * 3600
        bays = []
        for bay in range(1, self.bays + 1):
            last = self.store.bay_result(bay) or (view.bay_result(bay) if view is not self.store else None)
            checked = last.pop("t") if last else None
            selected = bay in saved["selected_bays"]
            due = max(checked + interval, now) if checked else now
            bays.append({"bay": bay, "selected": selected, "last_check": iso(checked) if checked else None,
                         "next_check": iso(due) if saved["enabled"] and selected else None, "last_result": last})
        return {"server_time": iso(now), **saved, "bay_count": self.bays,
                "limits": {"interval_hours": list(validate.INTERVAL_HOURS)}, "bays": bays}

    def latest(self) -> dict:
        store = self.view()
        with store.lock:
            last, now = store.last, self.clock()
            age = status = None
            if last:
                age = round(now - store.last_t, 1)
                sample = last["status"]["sample"]
                total = round(sample["age_s"] + age, 1)
                sample = {**sample, "age_s": total, "stale": sample["stale"] or total > 15}
                status = {**last["status"], "sample": sample}
            mold = store.mold_results(1)
            return {"server_time": iso(now),
                    "board": {"online": store.online(), "last_seen": iso(store.last_t) if last else None,
                              "age_s": age,
                              "simulated": last["status"]["source"] != "board" if last else None},
                    "status": status, "actuators": self.actuator_view(), "mode": self.mode_view(),
                    "setpoints_in_sync": self.setpoint_view()["in_sync"],
                    "read_only": self.open, "demo": store is not self.store,
                    "alarms": store.alarms(), "mold": mold[0] if mold else None}


def query_int(query: dict, name: str, default: int, low: int, high: int) -> int:
    raw = query.get(name, [str(default)])[0]
    validate.require(re.fullmatch(r"[0-9]{1,9}", raw) and low <= int(raw) <= high,
                     f"{name} must be an integer from {low} to {high}", name)
    return int(raw)


def query_time(query: dict, name: str, default: float) -> float:
    if name not in query:
        return default
    try:
        return calendar.timegm(time.strptime(query[name][0], "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, OverflowError):
        raise validate.Invalid(f"{name} must look like 2026-12-19T10:00:00Z", name) from None


class Handler(BaseHTTPRequestHandler):
    server_version = "fyp-iot/1"
    sys_version = ""
    timeout = 10  # drops stalled clients

    @property
    def app(self) -> App:
        return self.server.app

    def log_message(self, fmt, *args):
        if self.server.verbose:
            super().log_message(fmt, *args)

    # ---- output ----
    def _send(self, status: int, data: bytes, content_type: str, extra: dict = None):
        self.send_response(status)
        hosted = {"Strict-Transport-Security": "max-age=31536000"} if self.app.accounts and not self.app.prefix else {}  # HSTS covers the whole host
        headers = {"Content-Type": content_type, "Content-Length": str(len(data)), "Cache-Control": "no-store",
                   "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                   **hosted, **(extra or {})}
        if self.app.cors and self.headers.get("Origin") == self.app.cors:
            headers.update({"Access-Control-Allow-Origin": self.app.cors, "Vary": "Origin",
                            "Access-Control-Allow-Headers": "Authorization, Content-Type",
                            "Access-Control-Allow-Methods": "GET, POST, PUT"})
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _redirect(self, location: str):
        self._send(308, b"", "text/plain", {"Location": location})

    def _json(self, status: int, body: dict):
        self._send(status, json.dumps(body, allow_nan=False).encode(), "application/json; charset=utf-8")

    def _error(self, status: int, code: str, message: str, field: str = None):
        error = {"code": code, "message": message}
        if field:
            error["field"] = field
        self._json(status, {"error": error})

    # ---- input ----
    def _raw_body(self, limit: int = MAX_BODY) -> bytes:
        length = self.headers.get("Content-Length", "")
        if not re.fullmatch(r"[0-9]{1,9}", length):
            raise ApiError(400, "bad_json", "Content-Length is required")
        if int(length) > limit:
            raise ApiError(413, "too_large", f"body is limited to {limit} bytes")
        if self.headers.get_content_type() != "application/json":
            raise ApiError(415, "unsupported_media_type", "Content-Type must be application/json")
        return self.rfile.read(int(length))

    @staticmethod
    def _parse(raw: bytes):
        def reject(_):
            raise ValueError("NaN and Infinity are not allowed")
        try:
            return json.loads(raw.decode("utf-8"), parse_constant=reject)
        except (ValueError, RecursionError):
            raise ApiError(400, "bad_json", "body is not valid JSON") from None

    def _check_host(self):
        host = self.headers.get("Host", "")
        name = host[1:].split("]")[0] if host.startswith("[") else host.rsplit(":", 1)[0]
        if name.lower() not in self.app.hosts:
            raise ApiError(403, "forbidden_host", "this Host name is not allowed")

    def _client(self) -> str:
        """The caller's address. Behind our own proxy, the entry that proxy appended."""
        if self.app.trust_proxy:
            forwarded = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
            if forwarded:
                return forwarded[:64]
        return self.client_address[0]

    def _bearer(self) -> str:
        given = self.headers.get("Authorization", "")
        return given[len("Bearer "):] if given.startswith("Bearer ") else ""

    def _check_token(self, route: str):
        client = self._client()
        if self.app.bad_auth.blocked(client):
            raise ApiError(429, "rate_limited", "too many wrong tokens, wait a minute")
        given = self.headers.get("Authorization", "")
        accounts = self.app.accounts
        if self.app.open:  # no sign-in: everyone may look and set the camera timer, nothing else
            if self.command == "GET" or (self.command == "PUT" and route == "mold-schedule"):
                return
            if not (self.command == "POST" and route == "mold"):
                raise ApiError(403, "read_only", "this server has no sign-in, so it sends nothing to the equipment")
        if accounts:
            token = self._bearer()
            camera_route = (self.command, route) in (("POST", "mold"), ("GET", "mold-schedule"))
            good = bool(token) and ((not self.app.open and accounts.session_user(token) is not None)
                                    or (camera_route and accounts.is_camera(token)))
        else:
            expected = f"Bearer {self.app.keys['user_token']}"
            good = hmac.compare_digest(given.encode("utf-8", "replace"), expected.encode())
        if not good:
            if given:
                self.app.bad_auth.add(client)
            raise ApiError(401, "unauthorized", "a valid token is required")

    # ---- routing ----
    def _dispatch(self):
        try:
            self._check_host()
            url = urlsplit(self.path)
            path, prefix = url.path, self.app.prefix
            if prefix:  # published as a folder of a shared site: answer nothing outside it
                if path == prefix:
                    return self._redirect(prefix + "/")
                if not path.startswith(prefix + "/"):
                    raise ApiError(404, "not_found", "no such file")
                path = path[len(prefix):]
            if path.startswith("/api/v1/"):
                self._api(path[len("/api/v1/"):], parse_qs(url.query))
            else:
                self._static(path)
        except ApiError as error:
            self._error(error.status, error.code, str(error))
        except validate.Invalid as error:
            self._error(400, "validation", str(error), error.field)
        except Refused as error:
            self._error(429 if error.code == "rate_limited" else 409, error.code, str(error))
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as error:  # never leak details to the client
            print(f"internal error: {type(error).__name__}: {error}", file=sys.stderr)
            self._error(500, "internal", "internal error")

    do_GET = do_POST = do_PUT = do_HEAD = do_DELETE = do_PATCH = _dispatch

    def do_OPTIONS(self):
        try:
            self._check_host()
        except ApiError as error:
            return self._error(error.status, error.code, str(error))
        self._send(204, b"", "text/plain")

    def _api(self, route: str, query: dict):
        item = re.fullmatch(r"commands/([0-9]{1,10})", route)
        allowed = "GET" if item else ROUTES.get(route) or (HOSTED_ROUTES.get(route) if self.app.auth == "accounts" else None)
        if allowed is None:
            raise ApiError(404, "not_found", "no such route")
        if self.command not in allowed.split():
            raise ApiError(405, "method_not_allowed", f"use {allowed}")
        if route == "health":
            return self._json(200, {"ok": True, "api": "fyp-iot-api/1", "server_time": iso(self.app.clock()),
                                    "auth": self.app.auth})
        if route == "device/sync":
            return self._sync()
        if route == "login":
            return self._login()
        if route == "check" or route.startswith("check/"):
            return self._check_flow(route)
        self._check_token(route)
        if route == "logout":
            self.app.accounts.logout(self._bearer())
            return self._json(200, {"ok": True})
        if self.command == "GET":
            return self._json(200, self._read(route, query, item))
        return self._write(route)

    def _check_flow(self, route: str):
        app, flow, client = self.app, self.app.checks, self._client()
        if route == "check":
            if not app.open:
                self._check_token(route)
            if self.command == "GET":
                return self._json(200, flow.view())
            self._parse(self._raw_body())
            if app.check_starts.blocked(client) or app.all_check_starts.blocked("all"):
                raise ApiError(429, "rate_limited", "too many checks, wait a minute")
            app.check_starts.add(client)
            app.all_check_starts.add("all")
            return self._json(202, flow.start())
        # The other three belong to the camera computer and always need its key.
        if app.bad_device.blocked(client):
            raise ApiError(429, "rate_limited", "too many bad device messages, wait a minute")
        token = self._bearer()
        good = bool(token) and (app.accounts.is_camera(token) if app.accounts else
                                hmac.compare_digest(token.encode("utf-8", "replace"), app.keys["device_key"].encode()))
        if not good:
            app.bad_device.add(client)
            raise ApiError(401, "unauthorized", "the camera key is required")
        if route == "check/next":
            return self._json(200, flow.next_job())
        body = self._parse(self._raw_body(MAX_UPLOAD if route == "check/result" else MAX_BODY))
        validate.require(isinstance(body, dict), "send a JSON object", "body")
        return self._json(200, flow.step(body) if route == "check/step" else flow.result(body))

    def _login(self):
        body = self._parse(self._raw_body())
        validate.require(isinstance(body, dict) and set(body) == {"user", "password"}
                         and all(isinstance(v, str) and 0 < len(v) <= 128 for v in body.values()),
                         "send user and password", "user")
        keys = (self._client(), "user:" + body["user"].lower())
        if any(self.app.bad_login.blocked(k) for k in keys):
            raise ApiError(429, "rate_limited", "too many failed sign-ins, wait a few minutes")
        token = self.app.accounts.login(body["user"], body["password"])
        if token is None:
            for key in keys:
                self.app.bad_login.add(key)
            raise ApiError(401, "unauthorized", "wrong user or password")
        self._json(200, {"token": token})

    def _write(self, route: str):
        client = self._client()
        body = self._parse(self._raw_body())
        stop = isinstance(body, dict) and (body.get("action") == "off" if route == "commands"
                                           else route == "mode" and body.get("mode") == "AUTO")
        if route == "mold-schedule":
            if self.app.schedule_writes.blocked(client) or self.app.all_schedule_writes.blocked("all"):
                raise ApiError(429, "rate_limited", "too many changes, wait a minute")
            self.app.schedule_writes.add(client)
            self.app.all_schedule_writes.add("all")
            self.app.store.set_schedule(validate.mold_schedule(body, self.app.bays))
            return self._json(200, self.app.schedule_view())
        if not stop and self.app.writes.blocked(client):
            raise ApiError(429, "rate_limited", "too many changes, wait a minute")
        self.app.writes.add(client)
        store = self.app.store
        if route == "mode":
            return self._json(202, {"command": store.add_command(*validate.mode(body))})
        if route == "commands":
            return self._json(202, {"command": store.add_command(*validate.command(body))})
        if route == "setpoints":
            store.set_desired(lambda current: validate.setpoints(body, current))
            return self._json(200, self.app.setpoint_view())
        result = validate.mold(body)
        validate.require(result["bay"] is None or result["bay"] <= self.app.bays,
                         f"bay must be 1 to {self.app.bays}", "bay")
        return self._json(201, {"result": store.add_mold(result)})

    def _read(self, route: str, query: dict, item) -> dict:
        app, store = self.app, self.app.view()
        if route == "mold-schedule":
            return app.schedule_view()
        if item:
            found = store.commands(cid=int(item.group(1)))
            if not found:
                raise ApiError(404, "not_found", "no such command")
            return {"command": found[0]}
        if route == "latest":
            return app.latest()
        if route == "actuators":
            return {"online": store.online(), "actuators": app.actuator_view(), "mode": app.mode_view(),
                    "pending": store.pending()}
        if route == "setpoints":
            return app.setpoint_view()
        if route == "commands":
            return {"commands": store.commands(query_int(query, "limit", 20, 1, 100))}
        if route == "alarms":
            return {"alarms": store.alarms(query_int(query, "active", 1, 0, 1) == 1,
                                           query_int(query, "limit", 100, 1, 500))}
        if route == "mold":
            found = store.mold_results(1)
            return {"result": found[0] if found else None}
        if route == "mold/cameras":  # the real store: a camera result is never mixed with demo data
            return {"fresh_s": CAMERA_FRESH_S, "cameras": app.store.camera_results(CAMERAS)}
        if route == "mold/history":
            return {"results": store.mold_results(query_int(query, "limit", 20, 1, 100))}
        end = query_time(query, "to", app.clock())
        start = query_time(query, "from", end - 86400)
        step = query_int(query, "step", 0, 0, 86400)
        points, truncated = store.history(start, end + 1, step, query_int(query, "limit", 1000, 1, 5000))
        return {"from": iso(start), "to": iso(end), "step": step, "truncated": truncated, "points": points}

    def _sync(self):
        raw = self._raw_body()
        boot = self.headers.get("X-FYP-Boot", "")
        counter = self.headers.get("X-FYP-Counter", "")
        given = self.headers.get("X-FYP-Signature", "")
        client = self._client()
        if self.app.bad_device.blocked(client):
            raise ApiError(429, "rate_limited", "too many bad device messages, wait a minute")
        if self.app.accounts:
            key = self.app.accounts.board_key(self.headers.get("X-FYP-Device", ""))
        else:
            key = self.app.keys["device_key"]

        def signature(kind: str, data: bytes) -> str:
            message = f"{kind}\n{boot}\n{counter}\n".encode() + data
            return hmac.new(key.encode(), message, hashlib.sha256).hexdigest()

        if not (key and re.fullmatch(r"[0-9a-f]{8}", boot) and re.fullmatch(r"[0-9]{1,10}", counter)
                and hmac.compare_digest(given.encode("utf-8", "replace"), signature("req", raw).encode())):
            self.app.bad_device.add(client)
            raise ApiError(401, "unauthorized", "bad device signature")
        body = self._parse(raw)
        validate.sync(body)
        with self.app.store.lock:
            if not self.app.store.accept_counter(boot, int(counter)):
                raise ApiError(401, "unauthorized", "message already used")
            reply = self.app.store.sync(boot, body, deliver=not self.app.open).encode()
        self._send(200, reply, "text/plain; charset=utf-8", {"X-FYP-Signature": signature("rsp", reply)})

    def _static(self, path: str):
        root = self.app.static
        if self.command not in ("GET", "HEAD"):
            raise ApiError(405, "method_not_allowed", "use GET")
        relative = unquote(path).lstrip("/") or "index.html"
        if self.app.auth == "accounts" and relative == "login":
            return self._redirect("login/")  # relative, so it stays under any prefix
        if self.app.auth == "accounts" and relative.split("/")[0] == "login":
            root, relative = LOGIN_FILES, relative[len("login"):].lstrip("/") or "index.html"
        if root is None:
            raise ApiError(404, "not_found", "no front end folder configured")
        if "\0" in relative or any(part.startswith(".") for part in relative.split("/")):
            raise ApiError(404, "not_found", "no such file")
        target = (root / relative).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise ApiError(404, "not_found", "no such file")
        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self._send_file(target.read_bytes(), kind)

    def _send_file(self, data: bytes, kind: str):
        """Static files: gzip for text, and an ETag so an unchanged file costs only a 304."""
        text = kind.startswith("text/") or kind in ("application/json", "application/javascript", "image/svg+xml")
        zipped = text and len(data) > 512 and re.search(r"\bgzip\b(?!\s*;\s*q=0(\.0*)?\s*(,|$))",
                                                        self.headers.get("Accept-Encoding", ""))
        tag = f'"{hashlib.sha256(data).hexdigest()[:20]}{"-gz" if zipped else ""}"'
        headers = {"Cache-Control": "no-cache", "ETag": tag}  # may be stored, must be revalidated
        if text:
            headers["Vary"] = "Accept-Encoding"
        if tag in self.headers.get("If-None-Match", ""):
            return self._send(304, b"", kind, headers)
        if zipped:
            data, headers["Content-Encoding"] = gzip.compress(data, 6, mtime=0), "gzip"
        self._send(200, data, kind, headers)


def make_server(app: App, host: str, port: int, verbose: bool = False) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.app, server.verbose = app, verbose
    return server


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="FYP growing box local server")
    parser.add_argument("--host", default="127.0.0.1", help="address to bind (default: this computer only)")
    parser.add_argument("--port", type=int, default=8770)
    parser.add_argument("--allow-host", action="append", default=[],
                        help="extra Host name clients may use, e.g. the laptop's LAN IP")
    parser.add_argument("--data", default=os.environ.get("FYP_DATA", str(ROOT / "data")), help="folder for the database and secrets")
    parser.add_argument("--static", help="front end folder to serve at /")
    parser.add_argument("--prefix", default=os.environ.get("FYP_PREFIX", ""),
                        help="serve everything under this path, such as /finalyearproj (the proxy must not strip it)")
    parser.add_argument("--cors-origin", help="one exact origin allowed to call the API from a browser")
    parser.add_argument("--retain-days", type=int, default=30)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--accounts", action="store_true", default=os.environ.get("FYP_AUTH") == "accounts",
                        help="hosted mode: people sign in, devices have their own keys (see admin.py)")
    parser.add_argument("--trust-proxy", action="store_true", default=os.environ.get("FYP_TRUST_PROXY") == "1",
                        help="read the caller's address from X-Forwarded-For (only behind your own proxy)")
    parser.add_argument("--open", action="store_true", default=os.environ.get("FYP_AUTH") == "open",
                        help="no sign-in: view and camera timer only; devices still need keys")
    parser.add_argument("--demo", action="store_true", default=os.environ.get("FYP_DEMO") == "1",
                        help="show simulated data until a real board has reported")
    parser.add_argument("--bays", type=int, default=int(os.environ.get("FYP_BAYS", "2")), help="camera bays")
    args = parser.parse_args(argv)
    if os.environ.get("FYP_AUTH") not in (None, "", "accounts", "open"):
        parser.error("FYP_AUTH must be accounts or open")
    args.accounts = args.accounts and not args.open
    args.allow_host += [h.strip() for h in os.environ.get("FYP_ALLOW_HOSTS", "").split(",") if h.strip()]
    if args.host == "0.0.0.0" and not args.allow_host:
        parser.error("--host 0.0.0.0 also needs --allow-host <this laptop's LAN IP>")
    data = Path(args.data)
    data.mkdir(parents=True, exist_ok=True)
    if args.accounts or args.open:
        os.umask(0o077)
        keys, accounts = {}, Accounts(str(data / "accounts.sqlite3"))
    else:
        keys, accounts = load_secrets(data / "secrets.json"), None
    store = Store(str(data / "fyp-iot.sqlite3"), retain_days=args.retain_days)
    hosts = LOOPBACK | set(args.allow_host) | ({args.host} - {"0.0.0.0"})
    app = App(store, keys, hosts, cors=args.cors_origin, static=args.static,
              accounts=accounts, trust_proxy=args.trust_proxy, prefix=args.prefix,
              open_mode=args.open, bays=args.bays, demo=args.demo)
    server = make_server(app, args.host, args.port, args.verbose)
    where = "accounts" if accounts else "secrets"
    print(f"fyp-iot server on http://{args.host}:{args.port}  ({where} in {data})", flush=True)
    if args.host not in LOOPBACK and not accounts:
        print("WARNING: reachable from the network over plain HTTP. Private WPA2 network only.", flush=True)

    def watch():
        while True:
            time.sleep(5)
            store.update_alarms()
    threading.Thread(target=watch, daemon=True).start()
    if app.demo:
        def feed():
            while True:
                app.demo.tick()
                time.sleep(5)
        app.demo.tick()
        threading.Thread(target=feed, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
