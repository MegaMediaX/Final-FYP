"""Shared fixtures: a real server on a free loopback port, a simulated board, and a fake clock."""
import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "server"), str(ROOT / "sim"), str(ROOT / "tools")]

import board as board_module  # noqa: E402
import server as server_module  # noqa: E402
from store import Store  # noqa: E402

KEYS = {"user_token": "test-user-token-0123456789", "device_key": "test-device-key-0123456789"}


class Clock:
    def __init__(self, start=1_800_000_000.0):
        self.now = start

    def __call__(self):
        return self.now


class Rig:
    """Server + simulated board sharing one fake clock."""

    def __init__(self, tmp_path, lib, static=None, cors=None, remote=True):
        self.clock = Clock()
        self.store = Store(str(tmp_path / "test.sqlite3"), clock=self.clock)
        self.app = server_module.App(self.store, KEYS, server_module.LOOPBACK, cors=cors, static=static,
                                     clock=self.clock)
        self.server = server_module.make_server(self.app, "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()
        chamber = board_module.Chamber(noise=False)
        self.board = board_module.Board(lib, self.url, KEYS["device_key"], chamber=chamber, remote=remote,
                                        clock=self.clock)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.store.close()

    def run(self, seconds, sync=True, dt=1.0):
        """Advance time, running the board's loop and (every 2 s) its server call."""
        for i in range(int(seconds / dt)):
            self.clock.now += dt
            self.board.step()
            if sync and i % max(int(2 / dt), 1) == 0:
                self.board.sync()

    def call(self, method, path, body=None, token=KEYS["user_token"], headers=None, raw=None):
        data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
        all_headers = {"Content-Type": "application/json"} if data is not None else {}
        if token:
            all_headers["Authorization"] = f"Bearer {token}"
        all_headers.update(headers or {})
        request = urllib.request.Request(self.url + path, data=data, headers=all_headers, method=method)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=5) as response:
                status, payload, got = response.status, response.read(), response.headers
        except urllib.error.HTTPError as error:
            status, payload, got = error.code, error.read(), error.headers
        if got.get_content_type() == "application/json" and payload:
            return status, json.loads(payload), got
        return status, payload, got

    def api(self, method, route, body=None, expect=200):
        status, payload, _ = self.call(method, "/api/v1/" + route, body)
        assert status == expect, (status, payload)
        return payload

    def command(self, body, route="commands"):
        """Send a command, let the board pick it up and answer, return its final record."""
        method = "PUT" if route == "mode" else "POST"
        cid = self.api(method, route, body, expect=202)["command"]["id"]
        self.board.sync()
        self.board.sync()
        return self.api("GET", f"commands/{cid}")["command"]

    def manual(self, seconds=300):
        assert self.command({"mode": "MANUAL", "duration_s": seconds}, "mode")["state"] == "applied"


@pytest.fixture(scope="session")
def lib(tmp_path_factory):
    return board_module.build_core(tmp_path_factory.mktemp("core"))


@pytest.fixture
def make_rig(tmp_path, lib):
    rigs = []

    def make(**kwargs):
        rigs.append(Rig(tmp_path, lib, **kwargs))
        return rigs[-1]
    yield make
    for rig in rigs:
        rig.close()


@pytest.fixture
def rig(make_rig):
    rig = make_rig()
    rig.run(10)
    return rig
