"""Check now: no real API call, no mail."""
import json
import pathlib
import sys
import threading
import time
import types
import urllib.error
import urllib.request

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import flow as F  # noqa: E402
import live_demo as L  # noqa: E402
import second_opinion as O  # noqa: E402


class FakeOpinion:
    def __init__(self, verdict=None, error=None):
        self.enabled, self.thread, self.asked = True, None, 0
        self.result = (dict(status="error", message=error) if error
                       else dict(status="done", verdict=verdict, reason="a patch"))

    def request(self, path, note):
        self.asked += 1
        return True

    def snapshot(self):
        return self.result


def run(tmp_path, score, opinion, photo=True):
    newest = (tmp_path / "p.jpg", "the test", time.time()) if photo else None
    flow = F.Flow(lambda: newest, lambda p: (dict(score=score, threshold=1.0), b"jpg"), opinion, tmp_path / "out", pace=0)
    assert flow.start()
    flow.thread.join(5)
    state = flow.snapshot()
    return state, {s["key"]: s["status"] for s in state["steps"]}


def test_healthy_is_green_and_nothing_is_sent(tmp_path):
    opinion = FakeOpinion("mold")
    state, steps = run(tmp_path, 0.5, opinion)
    assert state["colour"] == "green" and opinion.asked == 0 and not state["running"]
    assert steps == dict(photo="done", model="done", vps="planned", opus="skipped", email="skipped")


def test_both_see_a_problem_is_red_and_the_mail_is_written_not_sent(tmp_path):
    state, steps = run(tmp_path, 2.0, FakeOpinion("mold"))
    assert state["colour"] == "red" and steps["email"] == "planned"
    assert "a patch" in state["email"] and (tmp_path / "out" / "farmer-email.eml").is_file()


@pytest.mark.parametrize("verdict", ["not_mold", "unsure"])
def test_disagreement_is_amber_human_check_without_mail(tmp_path, verdict):
    state, steps = run(tmp_path, 2.0, FakeOpinion(verdict))
    assert state["colour"] == "amber" and "human check" in state["headline"]
    assert steps["email"] == "skipped" and not (tmp_path / "out").exists()


@pytest.mark.parametrize("opinion", [None, FakeOpinion(error="no connection")])
def test_flagged_without_a_second_opinion_stays_red(tmp_path, opinion):
    state, _ = run(tmp_path, 2.0, opinion)
    assert state["colour"] == "red" and not state["email"]


def test_no_photo_yet_is_not_healthy(tmp_path):
    state, steps = run(tmp_path, 0.0, None, photo=False)
    assert state["colour"] == "grey" and steps["photo"] == "failed"


def test_button_needs_the_header(tmp_path):
    flow = F.Flow(lambda: None, None, None, tmp_path, pace=0)
    server = L.make_server(L.State(60), 0, None, flow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}"
        with pytest.raises(urllib.error.HTTPError, match="403"):
            urllib.request.urlopen(urllib.request.Request(url + "/check", method="POST"))
        req = urllib.request.Request(url + "/check", method="POST", headers={"X-Check": "1"})
        assert urllib.request.urlopen(req).status == 202
        flow.thread.join(5)
        assert json.loads(urllib.request.urlopen(url + "/flow.json").read())["run"] == 1
        assert b"Check now" in urllib.request.urlopen(url + "/flow").read()
    finally:
        server.shutdown()
        server.server_close()
