"""The green/red camera cards: keyed writes, verdict and time only, and the laptop sender."""
import json

import send_mold
from accounts import Accounts

from test_open import make_site  # noqa: F401


def _camera_key(site):
    return site.camera_key


def _post(site, token, verdict, camera):
    return site.call("POST", "/api/v1/mold", {"verdict": verdict, "detector": "d", "camera": camera,
                                                   "score": 1.5, "note": "secret.jpg"}, token=token)


def test_cards_need_a_key_and_show_only_verdict_and_time(make_site):
    site = make_site(demo=True)
    body = site.get("mold/cameras")
    assert [c["verdict"] for c in body["cameras"]] == [None, None]
    assert _post(site, None, "NORMAL", "CAM1")[0] == 401
    key = _camera_key(site)
    assert _post(site, key, "SUSPECT", "CAM1")[0] == 201
    site.clock.now += 30
    body = site.get("mold/cameras")
    assert body["cameras"][0] == {"camera": "CAM1", "verdict": "SUSPECT", "age_s": 30.0,
                                  "checked_at": body["cameras"][0]["checked_at"]}
    assert body["cameras"][1]["verdict"] is None and body["fresh_s"] == 200


def test_one_camera_cannot_clear_the_others_alarm(make_site):
    site = make_site()
    key = _camera_key(site)
    _post(site, key, "SUSPECT", "CAM1")
    _post(site, key, "NORMAL", "CAM2")
    assert "MOLD_SUSPECT" in [a["code"] for a in site.store.alarms()]
    _post(site, key, "NORMAL", "CAM1")
    assert "MOLD_SUSPECT" not in [a["code"] for a in site.store.alarms()]


def test_sender_skips_replay_stale_and_repeated_results(monkeypatch):
    fresh = {"seq": 3, "note": "20261222-100000-000001_folder.jpg", "age": 2.0, "alarm": False, "error": None}
    assert send_mold.verdict(fresh) == "NORMAL"
    assert send_mold.verdict({**fresh, "alarm": True}) == "SUSPECT"
    for bad in ({"note": "REPLAY public VAL photo"}, {"note": "20261222-100000-000001_webcam.jpg"}, {"age": 500}, {"seq": 0}, {"error": "camera dead"}):
        assert send_mold.verdict({**fresh, **bad}) is None
    calls, sent = [], {}
    monkeypatch.setattr(send_mold, "send", lambda url, key, camera, result: calls.append((camera, result)))
    for _ in range(2):
        send_mold.step("u", "k", sent, reader=lambda port: fresh if port == 8766 else None)
    assert calls == [("CAM1", "NORMAL")]
