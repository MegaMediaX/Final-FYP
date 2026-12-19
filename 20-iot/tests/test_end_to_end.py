"""Simulated board <-> real HTTP server <-> API client, on 127.0.0.1."""
import json
from pathlib import Path

import jsonschema
import pytest

import board as board_module
import post_mold
from conftest import KEYS

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "11-wifi-design" / "status.schema.json").read_text())


def test_before_the_board_connects(make_rig):
    rig = make_rig()
    latest = rig.api("GET", "latest")
    assert latest["status"] is None and latest["actuators"] is None and latest["board"]["online"] is False
    assert rig.api("GET", "actuators")["mode"] is None
    assert rig.api("GET", "setpoints")["reported"] is None
    assert rig.api("GET", "mold") == {"result": None}
    assert rig.api("PUT", "mode", {"mode": "MANUAL"}, expect=409)["error"]["code"] == "board_offline"


def test_latest_matches_the_wifi_design_schema(rig):
    latest = rig.api("GET", "latest")
    jsonschema.validate(latest["status"], SCHEMA)
    assert latest["board"]["online"] is True and latest["board"]["simulated"] is True
    assert latest["mode"] == {"value": "AUTO", "manual_left_s": 0, "remote_commands_enabled": True}
    assert latest["setpoints_in_sync"] is True


def test_history_is_stored_filtered_and_downsampled(rig):
    rig.run(120)
    raw = rig.api("GET", "history")
    assert 20 <= len(raw["points"]) <= 30 and not raw["truncated"]
    assert raw["points"] == sorted(raw["points"], key=lambda p: p["t"])
    few = rig.api("GET", "history?limit=3")
    assert few["truncated"] and few["points"] == raw["points"][-3:]
    buckets = rig.api("GET", "history?step=60")["points"]
    assert 2 <= len(buckets) <= 4 and isinstance(buckets[0]["airT"], float)
    assert rig.api("GET", "history?from=2030-01-01T00:00:00Z&to=2030-01-02T00:00:00Z")["points"] == []


@pytest.mark.parametrize("query", ["limit=0", "limit=5001", "limit=a", "step=-1", "from=yesterday"])
def test_bad_history_queries(rig, query):
    assert rig.api("GET", "history?" + query, expect=400)["error"]["code"] == "validation"


def test_manual_command_round_trip_and_return_to_auto(rig):
    assert rig.api("POST", "commands", {"actuator": "fan", "action": "on"}, expect=409)["error"]["code"] == "not_manual"
    rig.manual(120)
    assert rig.command({"actuator": "fan", "action": "on"})["state"] == "applied"
    latest = rig.api("GET", "latest")
    assert latest["actuators"]["fan"] is True and latest["mode"]["value"] == "MANUAL"
    assert "MANUAL_MODE" in [a["code"] for a in latest["alarms"]]
    assert rig.command({"mode": "AUTO"}, "mode")["state"] == "applied"
    assert rig.api("GET", "latest")["mode"]["value"] == "AUTO"


def test_command_may_follow_a_mode_request_that_is_still_queued(rig):
    rig.api("PUT", "mode", {"mode": "MANUAL"}, expect=202)
    rig.api("POST", "commands", {"actuator": "pump", "action": "pulse", "seconds": 4}, expect=202)
    assert len(rig.api("GET", "actuators")["pending"]) == 2
    rig.board.sync()
    assert rig.board.flags()["pump"]
    rig.board.sync()
    assert [c["state"] for c in rig.api("GET", "commands")["commands"]] == ["applied", "applied"]


def test_refusal_reason_reaches_the_app(rig):
    rig.manual()
    refused = rig.command({"actuator": "cool", "action": "on"})
    assert (refused["state"], refused["result"]) == ("refused", "min_off_time")


@pytest.mark.parametrize("route,body", [
    ("commands", {"actuator": "pump", "action": "pulse", "seconds": 31}),
    ("commands", {"actuator": "pump", "action": "pulse", "seconds": 1.5}),
    ("commands", {"actuator": "pump", "action": "pulse", "seconds": True}),
    ("commands", {"actuator": "pump", "action": "pulse"}),
    ("commands", {"actuator": "pump", "action": "on"}),
    ("commands", {"actuator": "fan", "action": "on", "seconds": 5}),
    ("commands", {"actuator": "heater", "action": "on"}),
    ("commands", {"actuator": "fan", "action": "on", "force": True}),
    ("commands", []),
    ("mode", {"mode": "MANUAL", "duration_s": 901}),
    ("mode", {"mode": "AUTO", "duration_s": 60}),
    ("mode", {"mode": "OFF"}),
    ("setpoints", {}),
    ("setpoints", {"t_cool_on": 30}),
    ("setpoints", {"t_cool_on": "23"}),
    ("setpoints", {"t_cool_on": 22, "t_cool_off": 21}),
    ("setpoints", {"unknown": 1}),
    ("mold", {"verdict": "MOLDY", "detector": "x"}),
    ("mold", {"verdict": "NORMAL", "detector": "x\n"}),
    ("mold", {"verdict": "NORMAL", "detector": "x", "score": "high"}),
])
def test_invalid_input_is_rejected_and_nothing_happens(rig, route, body):
    method = "PUT" if route in ("mode", "setpoints") else "POST"
    assert rig.api(method, route, body, expect=400)["error"]["code"] == "validation"
    assert rig.api("GET", "commands")["commands"] == []
    assert rig.api("GET", "setpoints")["desired"]["t_cool_on"] == 24


def test_set_points_reach_the_board_and_survive_a_reboot(rig):
    out = rig.api("PUT", "setpoints", {"t_cool_on": 23, "t_cool_off": 20})
    assert out["in_sync"] is False
    rig.run(6)
    assert rig.api("GET", "setpoints")["in_sync"] is True
    rig.board.reboot()
    assert rig.board.setpoints()["t_cool_on"] == 23


def test_network_drop_board_keeps_controlling_and_leaves_manual(rig):
    rig.manual(900)
    rig.board.url = "http://127.0.0.1:9"  # nothing listens here
    rig.board.chamber.temp = 26.0
    rig.run(61)
    assert not rig.board.flags()["manual"], "60 s without the server ends MANUAL"
    rig.run(200)
    assert rig.board.flags()["cool"], "automatic cooling works with no network"
    latest = rig.api("GET", "latest")
    assert latest["board"]["online"] is False and latest["status"]["sample"]["stale"] is True
    assert "BOARD_OFFLINE" in [a["code"] for a in latest["alarms"]]
    assert rig.api("PUT", "mode", {"mode": "MANUAL"}, expect=409)["error"]["code"] == "board_offline"
    rig.board.url = rig.url
    rig.run(4)
    assert "BOARD_OFFLINE" not in [a["code"] for a in rig.api("GET", "alarms")["alarms"]]
    history = rig.api("GET", "alarms?active=0")["alarms"]
    assert any(a["code"] == "BOARD_OFFLINE" and a["cleared_at"] for a in history)


def test_undelivered_command_expires_and_is_never_run_late(rig):
    cid = rig.api("PUT", "mode", {"mode": "MANUAL"}, expect=202)["command"]["id"]
    rig.clock.now += 31
    rig.board.sync()
    assert rig.api("GET", f"commands/{cid}")["command"]["state"] == "expired"
    assert not rig.board.flags()["manual"]


def test_reboot_after_delivery_never_repeats_a_command(rig):
    rig.manual()
    cid = rig.api("POST", "commands", {"actuator": "pump", "action": "pulse", "seconds": 5},
                  expect=202)["command"]["id"]
    rig.board.sync()  # runs the pulse; the answer to the server is still to come
    rig.board.reboot()
    rig.run(4)
    assert rig.api("GET", f"commands/{cid}")["command"]["state"] == "unconfirmed"
    assert not rig.board.flags()["pump"]


def test_resent_command_runs_once_when_the_ack_is_lost(rig):
    rig.manual()
    rig.api("POST", "commands", {"actuator": "pump", "action": "pulse", "seconds": 5}, expect=202)
    rig.board.sync()
    first = list(rig.board.acks)
    rig.board.acks = []  # the acknowledgement never arrives, so the server sends it again
    rig.board.sync()
    assert rig.board.acks == [] and first[0]["result"] == "ok"


def test_board_with_remote_commands_off(make_rig):
    rig = make_rig(remote=False)
    rig.run(4)
    assert rig.api("PUT", "mode", {"mode": "MANUAL"}, expect=409)["error"]["code"] == "remote_disabled"
    rig.api("PUT", "setpoints", {"t_cool_on": 23, "t_cool_off": 20})
    rig.run(4)
    assert rig.board.setpoints()["t_cool_on"] == 24
    rig.board.handle_reply("v=1\nsp=t_cool_on:20,t_cool_off:18\ncmd=5,mode,manual,300\n")
    assert not rig.board.flags()["manual"] and rig.board.setpoints()["t_cool_on"] == 24
    assert rig.board.acks == [{"id": 5, "result": "disabled"}]


def test_sensor_fault_shows_as_null_and_alarm(rig):
    rig.board.chamber.faults = {"dht"}
    rig.run(4)
    latest = rig.api("GET", "latest")
    jsonschema.validate(latest["status"], SCHEMA)
    assert latest["status"]["sensors"]["airT"] is None
    assert "SENSOR_ERR" in [a["code"] for a in latest["alarms"]]
    assert rig.api("GET", "history")["points"]


def test_mold_results(rig, monkeypatch):
    monkeypatch.setenv("FYP_API_TOKEN", KEYS["user_token"])
    args = ["SUSPECT", "--detector", "demo", "--score", "0.7", "--simulated", "--url", rig.url]
    assert post_mold.main(args) == 0
    result = rig.api("GET", "mold")["result"]
    assert result["verdict"] == "SUSPECT" and result["validated"] is False and result["simulated"] is True
    assert "MOLD_SUSPECT" in [a["code"] for a in rig.api("GET", "latest")["alarms"]]
    rig.api("POST", "mold", {"verdict": "NORMAL", "detector": "demo"}, expect=201)
    assert [r["verdict"] for r in rig.api("GET", "mold/history")["results"]] == ["NORMAL", "SUSPECT"]
    assert "MOLD_SUSPECT" not in [a["code"] for a in rig.api("GET", "alarms")["alarms"]]
    assert post_mold.main(["NORMAL", "--detector", "", "--url", rig.url]) == 1
    assert post_mold.main(["NORMAL", "--detector", "d", "--url", "http://127.0.0.1:9"]) == 1


def test_board_simulator_cli_reports_a_missing_key(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("FYP_DEVICE_KEY", raising=False)
    assert board_module.main(["--secrets", str(tmp_path / "none.json")]) == 1
    assert "no device key" in capsys.readouterr().err
