"""Hosted mode (people sign in, devices have keys) and the fixes from the safety review."""
import threading

import pytest

import admin
import board as board_module
import server as server_module
from accounts import SESSION_S, Accounts
from store import Store

PASSWORD = "correct horse battery"


class Hosted:
    def __init__(self, tmp_path, lib, clock_type, rig_type):
        self.clock = clock_type()
        self.store = Store(str(tmp_path / "s.sqlite3"), clock=self.clock)
        self.accounts = Accounts(str(tmp_path / "a.sqlite3"), clock=self.clock)
        self.accounts.set_user("marven", PASSWORD)
        self.board_key = self.accounts.add_device("board1", "board")
        self.camera_key = self.accounts.add_device("camera1", "camera")
        self.app = server_module.App(self.store, {}, server_module.LOOPBACK, clock=self.clock,
                                     accounts=self.accounts, trust_proxy=True)
        self.server = server_module.make_server(self.app, "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()
        self.board = board_module.Board(lib, self.url, self.board_key, clock=self.clock,
                                        chamber=board_module.Chamber(noise=False))
        self.call = rig_type.call.__get__(self)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.store.close()
        self.accounts.close()

    def login(self, password=PASSWORD, address="1.2.3.4", user="marven"):
        return self.call("POST", "/api/v1/login", {"user": user, "password": password}, token=None,
                         headers={"X-Forwarded-For": address})


@pytest.fixture
def hosted(tmp_path, lib):
    from conftest import Clock, Rig
    server = Hosted(tmp_path, lib, Clock, Rig)
    yield server
    server.close()


def test_sign_in_use_sign_out_and_expiry(hosted):
    assert hosted.board.sync()
    status, body, headers = hosted.login()
    assert status == 200 and "max-age" in headers["Strict-Transport-Security"]
    token = body["token"]
    assert hosted.call("GET", "/api/v1/latest", token=token)[0] == 200
    assert hosted.call("POST", "/api/v1/logout", {}, token=token)[0] == 200
    assert hosted.call("GET", "/api/v1/latest", token=token)[0] == 401
    second = hosted.login()[1]["token"]
    hosted.clock.now += SESSION_S + 1
    assert hosted.call("GET", "/api/v1/latest", token=second)[0] == 401


def test_changing_a_password_closes_sessions(hosted):
    token = hosted.login()[1]["token"]
    hosted.accounts.set_user("marven", "another long password")
    assert hosted.call("GET", "/api/v1/latest", token=token)[0] == 401
    assert hosted.accounts.delete_user("marven") and not hosted.accounts.delete_user("marven")


def test_password_guessing_is_limited_per_address_and_per_name(hosted):
    for _ in range(5):
        assert hosted.login("wrong password!!", address="9.9.9.9")[0] == 401
    assert hosted.login(address="9.9.9.9")[0] == 429
    assert hosted.login(address="8.8.8.8")[0] == 429, "the name is limited too"
    assert hosted.login(user="nobody", address="8.8.8.8")[0] == 401
    hosted.clock.now += 301
    assert hosted.login()[0] == 200


@pytest.mark.parametrize("body", [{}, {"user": "marven"}, {"user": "marven", "password": 5}, []])
def test_bad_login_bodies(hosted, body):
    assert hosted.call("POST", "/api/v1/login", body, token=None)[0] == 400


def test_shared_token_does_not_exist_here(hosted):
    from conftest import KEYS
    for token in (None, KEYS["user_token"], hosted.board_key, hosted.camera_key):
        assert hosted.call("GET", "/api/v1/latest", token=token)[0] == 401


def test_camera_key_may_only_post_mold_results(hosted):
    result = {"verdict": "NORMAL", "detector": "demo"}
    assert hosted.call("POST", "/api/v1/mold", result, token=hosted.camera_key)[0] == 201
    assert hosted.call("GET", "/api/v1/mold", token=hosted.camera_key)[0] == 401
    assert hosted.call("PUT", "/api/v1/mode", {"mode": "AUTO"}, token=hosted.camera_key)[0] == 401
    hosted.accounts.revoke_device("camera1")
    assert hosted.call("POST", "/api/v1/mold", result, token=hosted.camera_key)[0] == 401


def test_each_board_has_its_own_revocable_key(hosted):
    assert hosted.board.sync()
    with pytest.raises(ValueError):
        hosted.accounts.add_device("board2", "board")
    hosted.board.device = "board9"
    assert not hosted.board.sync()
    hosted.board.device = "board1"
    assert hosted.accounts.revoke_device("board1") and not hosted.board.sync()
    with pytest.raises(ValueError):
        hosted.accounts.add_device("board1", "board")
    hosted.board.key, hosted.board.device = hosted.accounts.add_device("board2", "board"), "board2"
    assert hosted.board.sync()


def test_bad_device_messages_are_limited(hosted):
    hosted.board.key = "0" * 64
    for _ in range(20):
        assert not hosted.board.sync()
    assert hosted.call("POST", "/api/v1/device/sync", {}, token=None)[0] == 429


def test_login_page_only_when_hosted(hosted, rig):
    assert b"login.js" in hosted.call("GET", "/login", token=None)[1]
    assert b"fyp-token" in hosted.call("GET", "/login/login.js", token=None)[1]
    assert hosted.call("GET", "/login/../accounts.py", token=None)[0] == 404
    assert rig.call("GET", "/login", token=None)[0] == 404
    assert rig.call("POST", "/api/v1/login", {"user": "a", "password": "b"})[0] == 404


def test_admin_commands(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(admin.getpass, "getpass", lambda prompt: PASSWORD)
    run = lambda *args: admin.main(["--data", str(tmp_path), *args])
    assert run("add-user", "amal") == 0
    assert run("add-device", "cam", "camera") == 0
    assert run("add-device", "cam", "camera") == 1
    assert run("revoke-device", "cam") == 0 and run("revoke-device", "cam") == 1
    assert run("list") == 0 and "REVOKED" in capsys.readouterr().out
    assert run("delete-user", "amal") == 0 and run("delete-user", "amal") == 1
    answers = iter(["one long password", "a different one"])
    monkeypatch.setattr(admin.getpass, "getpass", lambda prompt: next(answers))
    assert run("add-user", "amal") == 1
    monkeypatch.setattr(admin.getpass, "getpass", lambda prompt: "short")
    assert run("add-user", "amal") == 1 and run("add-user", "bad name") == 1


# ---- review fixes ----
def test_stop_commands_are_never_refused_for_being_busy(rig):
    rig.manual(900)
    for _ in range(8):
        rig.api("POST", "commands", {"actuator": "fan", "action": "on"}, expect=202)
    rig.api("POST", "commands", {"actuator": "fan", "action": "on"}, expect=429)
    rig.api("POST", "commands", {"actuator": "pump", "action": "off"}, expect=202)
    rig.api("PUT", "mode", {"mode": "AUTO"}, expect=202)
    for _ in range(61):
        rig.call("PUT", "/api/v1/setpoints", {"t_cool_on": 24})
    assert rig.call("PUT", "/api/v1/setpoints", {"t_cool_on": 24})[0] == 429
    rig.api("PUT", "mode", {"mode": "AUTO"}, expect=202)


def test_changing_set_points_does_not_unblock_the_pump(lib):
    from test_board_core import Core
    core = Core(lib)
    for _ in range(4):
        core.tick(601, soil=40)
        core.tick(5, soil=40)
    assert core.tick(1, soil=40)["blocked"]
    core.lib.fyp_set_setpoints(core.p, b"soil_pump_on:30")
    assert core.tick(1, soil=40)["blocked"]
    core.lib.fyp_set_setpoints(core.p, b"soil_pump_on:80")
    assert not core.tick(700, soil=40)["pump"]
    assert not core.tick(1, soil=44)["blocked"], "a measured rise clears it"


def test_connected_board_with_old_readings_raises_stale(rig):
    import json
    message = json.loads(rig.board.request_body())
    message["status"]["sample"].update(age_s=60, stale=True)
    rig.board.request_body = lambda: json.dumps(message).encode()
    assert rig.board.sync()
    assert "STALE" in [a["code"] for a in rig.api("GET", "alarms")["alarms"]]


# ---- published as a folder of a shared site ----
def test_everything_works_under_a_prefix_and_nothing_outside_it(hosted):
    hosted.app.prefix = "/finalyearproj"
    base, hosted.url = hosted.url, hosted.url + "/finalyearproj"
    hosted.board.url = hosted.url
    assert hosted.board.sync()
    status, body, headers = hosted.login()
    assert status == 200 and headers["Strict-Transport-Security"] is None
    assert hosted.call("GET", "/api/v1/latest", token=body["token"])[0] == 200
    assert b"login.js" in hosted.call("GET", "/login", token=None)[1]  # follows the redirect
    assert b"../api/v1/login" in hosted.call("GET", "/login/login.js", token=None)[1]
    hosted.url = base
    for path in ("/", "/api/v1/health", "/login/", "/finalyearprojx/api/v1/health"):
        assert hosted.call("GET", path, token=None)[0] == 404, path


def test_bad_prefix_is_refused(hosted):
    with pytest.raises(ValueError):
        server_module.App(hosted.store, {}, server_module.LOOPBACK, prefix="/a b")
