"""Open mode (no sign-in), the camera schedule, the camera agent and demo mode."""
import json
import sys
import threading

import pytest

import board as board_module
import camera_agent
import server as server_module
import validate
from accounts import Accounts
from demo import reading
from store import Store

SCHEDULE = {"enabled": True, "interval_hours": 6, "selected_bays": [1, 2]}


class Site:
    def __init__(self, tmp_path, lib, clock_type, rig_type, demo=False, open_mode=True):
        self.clock = clock_type()
        self.store = Store(str(tmp_path / "s.sqlite3"), clock=self.clock)
        self.accounts = Accounts(str(tmp_path / "a.sqlite3"), clock=self.clock)
        self.board_key = self.accounts.add_device("board1", "board")
        self.camera_key = self.accounts.add_device("camera1", "camera")
        self.app = server_module.App(self.store, {}, server_module.LOOPBACK, clock=self.clock,
                                     accounts=self.accounts, open_mode=open_mode, demo=demo)
        self.server = server_module.make_server(self.app, "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()
        self.board = board_module.Board(lib, self.url, self.board_key, clock=self.clock, remote=True,
                                        chamber=board_module.Chamber(noise=False))
        self.call = rig_type.call.__get__(self)

    def get(self, route):
        status, body, _ = self.call("GET", "/api/v1/" + route, token=None)
        assert status == 200, body
        return body

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.store.close()
        self.accounts.close()


@pytest.fixture
def make_site(tmp_path, lib):
    from conftest import Clock, Rig
    made = []

    def make(**kwargs):
        made.append(Site(tmp_path, lib, Clock, Rig, **kwargs))
        return made[-1]
    yield make
    for site in made:
        site.close()


def test_anyone_can_look_but_nothing_reaches_the_equipment(make_site):
    site = make_site()
    site.board.step()
    assert site.board.sync()
    latest = site.get("latest")
    assert latest["read_only"] and not latest["demo"] and latest["mode"]["remote_commands_enabled"] is False
    for route in ("history", "setpoints", "alarms", "mold", "mold/history", "actuators", "commands"):
        site.get(route)
    assert site.get("health")["auth"] == "open"
    for token in (None, site.camera_key, site.board_key):
        for method, route, body in (("PUT", "mode", {"mode": "MANUAL"}), ("PUT", "setpoints", {"t_cool_on": 22}),
                                    ("POST", "commands", {"actuator": "pump", "action": "pulse", "seconds": 5})):
            status, payload, _ = site.call(method, "/api/v1/" + route, body, token=token)
            assert status == 403 and payload["error"]["code"] == "read_only"
    assert site.call("POST", "/api/v1/login", {"user": "a", "password": "b"}, token=None)[0] == 404
    assert site.call("GET", "/login", token=None)[0] == 404


def test_commands_and_targets_left_from_before_are_never_sent(make_site):
    site = make_site()
    assert site.board.sync()
    site.store.add_command("mode", "manual", 300)
    site.store.set_desired(lambda current: validate.setpoints({"t_cool_on": 25}, current))
    message = json.loads(site.board.request_body())
    assert site.store.sync("aaaaaaaa", message, deliver=False) == "v=1\n"
    assert site.board.sync()
    assert site.store.commands()[0]["state"] == "queued"
    view = site.get("setpoints")
    assert view["desired"] == view["reported"] and view["in_sync"]


def test_schedule_can_be_read_and_set_without_sign_in(make_site):
    site = make_site()
    first = site.get("mold-schedule")
    assert first["enabled"] is False and first["bay_count"] == 2 and first["bays"][0]["next_check"] is None
    status, body, _ = site.call("PUT", "/api/v1/mold-schedule", SCHEDULE, token=None)
    assert status == 200 and body["bays"][1]["next_check"] == body["server_time"]
    assert site.get("mold-schedule")["interval_hours"] == 6


@pytest.mark.parametrize("change", [{"interval_hours": 0}, {"interval_hours": 169}, {"interval_hours": 2.5},
                                    {"enabled": "yes"}, {"selected_bays": [3]}, {"selected_bays": [1, 1]},
                                    {"selected_bays": [True]}, {"selected_bays": []}, {"extra": 1}])
def test_bad_schedules_are_refused(make_site, change):
    site = make_site()
    assert site.call("PUT", "/api/v1/mold-schedule", {**SCHEDULE, **change}, token=None)[0] == 400
    assert site.get("mold-schedule")["enabled"] is False


def test_schedule_writes_are_limited(make_site):
    site = make_site()
    for _ in range(10):
        assert site.call("PUT", "/api/v1/mold-schedule", SCHEDULE, token=None)[0] == 200
    assert site.call("PUT", "/api/v1/mold-schedule", SCHEDULE, token=None)[0] == 429
    site.clock.now += 61
    assert site.call("PUT", "/api/v1/mold-schedule", SCHEDULE, token=None)[0] == 200


def test_camera_results_need_a_key_and_are_kept_per_bay(make_site):
    site = make_site()
    result = {"verdict": "SUSPECT", "detector": "d", "bay": 1}
    for token in (None, "wrong-token-000000000000", site.board_key):
        assert site.call("POST", "/api/v1/mold", result, token=token)[0] == 401
    assert site.call("POST", "/api/v1/mold", {**result, "bay": 3}, token=site.camera_key)[0] == 400
    assert site.call("POST", "/api/v1/mold", result, token=site.camera_key)[0] == 201
    clean = {"verdict": "NORMAL", "detector": "d", "bay": 2}
    assert site.call("POST", "/api/v1/mold", clean, token=site.camera_key)[0] == 201
    bays = site.get("mold-schedule")["bays"]
    assert [b["last_result"]["verdict"] for b in bays] == ["SUSPECT", "NORMAL"]
    assert "MOLD_SUSPECT" in [a["code"] for a in site.get("alarms")["alarms"]], "bay 2 must not hide bay 1"


@pytest.mark.parametrize("open_mode", [True, False])
def test_camera_agent_follows_the_schedule(make_site, open_mode):
    site = make_site(open_mode=open_mode)
    py = sys.executable
    checks = {1: f"""{py} -c 'print("SUSPECT")'""", 2: f"{py} -c 'raise SystemExit(3)'"}

    def run():
        return camera_agent.run_due(site.url, site.camera_key, checks, "test", True)
    assert run() == [], "nothing is due while the timer is off"
    site.store.set_schedule(SCHEDULE)
    assert run() == [1, 2]
    bays = site.app.schedule_view()["bays"]
    assert [b["last_result"]["verdict"] for b in bays] == ["SUSPECT", "CANNOT_JUDGE"]
    assert run() == []
    site.clock.now += 6 * 3600 + 1
    assert run() == [1, 2]


def test_a_check_is_normal_only_when_it_says_so(tmp_path):
    def check(code):
        script = tmp_path / "check.py"
        script.write_text(code)
        return camera_agent.judge(f"{sys.executable} {script}")
    assert check("print('warming up')\nprint('NORMAL')") == {"verdict": "NORMAL"}
    assert check("""print('{"verdict": "SUSPECT", "score": 0.7, "x": 1}')""") == {"verdict": "SUSPECT", "score": 0.7}
    for code in ("print(123)", "pass", "print('normal')", "print('NORMAL')\nraise SystemExit(1)",
                 """print('{"verdict": "FINE"}')"""):
        assert check(code)["verdict"] == "CANNOT_JUDGE", code
    assert camera_agent.judge("no-such-program-here")["verdict"] == "CANNOT_JUDGE"


def test_demo_shows_flagged_data_until_a_real_board_reports(make_site):
    validate.status(reading(1_800_000_000.0))
    site = make_site(demo=True)
    site.app.demo.tick()
    latest = site.get("latest")
    assert latest["demo"] and latest["board"]["simulated"] and latest["board"]["online"]
    assert latest["mold"]["simulated"] and latest["mold"]["detector"] == "demo"
    assert len(site.get("history?step=1800")["points"]) > 40
    bays = site.get("mold-schedule")["bays"]
    assert all(b["last_result"]["simulated"] for b in bays)
    assert site.store.mold_results() == [] and site.store.history(0, 2e10, 0, 10)[0] == []
    assert site.board.sync()
    latest = site.get("latest")
    assert not latest["demo"] and latest["mold"] is None
    assert site.get("mold-schedule")["bays"][0]["last_result"] is None
    site.clock.now += 3600
    assert not site.get("latest")["demo"], "an offline real board is shown as offline, never replaced by demo"


def test_demo_results_do_not_delay_a_real_camera(make_site):
    site = make_site(demo=True)
    site.app.demo.tick()
    site.store.set_schedule(SCHEDULE)
    assert camera_agent.run_due(site.url, site.camera_key, {1: "echo NORMAL"}, "test", True) == [1]
    bays = site.get("mold-schedule")["bays"]
    assert [b["last_result"]["detector"] for b in bays] == ["test", "demo"]
    assert camera_agent.run_due(site.url, site.camera_key, {1: "echo NORMAL"}, "test", True) == []


def test_open_mode_and_bay_count_are_checked(tmp_path):
    store = Store(str(tmp_path / "x.sqlite3"))
    with pytest.raises(ValueError):
        server_module.App(store, {}, server_module.LOOPBACK, open_mode=True)
    with pytest.raises(ValueError):
        server_module.App(store, {}, server_module.LOOPBACK, bays=0)
    store.close()
