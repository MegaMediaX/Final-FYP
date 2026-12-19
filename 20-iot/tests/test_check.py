import base64

import pytest

import check as check_module
from conftest import KEYS

PHOTO = base64.b64encode(b"not-a-real-photo").decode()


class Opinion:
    enabled = True

    def __init__(self, verdict):
        self.verdict, self.calls = verdict, 0

    def check(self, photo):
        self.calls += 1
        return {"status": "done", "verdict": self.verdict, "reason": "test", "model": "fake", "cost": 0}


class Mail:
    enabled = True

    def __init__(self):
        self.sent = []

    def send(self, subject, text):
        self.sent.append(subject)


def flow(rig, verdict="mold", mail=None):
    rig.app.checks = check_module.CheckFlow(rig.clock, Opinion(verdict), mail, background=False)
    return rig.app.checks


def camera(rig, method, route, body=None, token=KEYS["device_key"]):
    status, payload, _ = rig.call(method, "/api/v1/" + route, body, token=token)
    return status, payload


def run(rig, verdict, source="webcam", photo=PHOTO):
    rig.api("POST", "check", {}, expect=202)
    job = camera(rig, "GET", "check/next")[1]["id"]
    assert camera(rig, "POST", "check/step", {"id": job, "step": "scoring", "source": source})[0] == 200
    body = {"id": job, "verdict": verdict, **({"photo": photo} if photo else {})}
    assert camera(rig, "POST", "check/result", body)[0] == 200
    return rig.api("GET", "check")["job"]


def test_healthy_photo_never_reaches_opus(rig):
    checks = flow(rig)
    job = run(rig, "NORMAL")
    assert job["outcome"] == "healthy" and checks.opinion.calls == 0


@pytest.mark.parametrize("says,outcome,mails", [("mold", "mold", 1), ("not_mold", "check", 0), ("unsure", "check", 0)])
def test_flagged_photo_is_judged(rig, says, outcome, mails):
    mail = Mail()
    flow(rig, says, mail)
    job = run(rig, "SUSPECT")
    assert job["outcome"] == outcome and len(mail.sent) == mails
    assert PHOTO not in str(job)


def test_simulated_check_costs_nothing_and_mails_nobody(rig):
    mail = Mail()
    checks = flow(rig, "mold", mail)
    job = run(rig, "SUSPECT", source="simulated")
    assert job["outcome"] == "check" and checks.opinion.calls == 0 and not mail.sent


@pytest.mark.parametrize("token", [None, KEYS["user_token"], "wrong-key-000000000000"])
def test_only_the_camera_key_may_answer(rig, token):
    flow(rig)
    rig.api("POST", "check", {}, expect=202)
    for method, route, body in (("GET", "check/next", None), ("POST", "check/result", {"id": 1, "verdict": "NORMAL"})):
        assert camera(rig, method, route, body, token=token)[0] == 401


def test_no_camera_is_said_plainly(rig):
    flow(rig)
    rig.api("POST", "check", {}, expect=202)
    rig.clock.now += 31
    view = rig.api("GET", "check")
    assert view["job"]["outcome"] == "no_camera" and view["camera_online"] is False


def test_pressing_often_is_limited_and_reuses_the_running_check(rig):
    flow(rig)
    ids = [rig.api("POST", "check", {}, expect=202)["job"]["id"] for _ in range(4)]
    assert ids == [1, 1, 1, 1]
    rig.api("POST", "check", {}, expect=429)


def test_late_answer_is_refused(rig):
    flow(rig)
    rig.api("POST", "check", {}, expect=202)
    rig.clock.now += 31
    assert camera(rig, "POST", "check/result", {"id": 1, "verdict": "NORMAL"})[0] == 400


def test_mail_is_off_without_settings():
    assert check_module.Mailer({}).enabled is False
