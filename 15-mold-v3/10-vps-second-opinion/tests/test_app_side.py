import io
import json
import pathlib
import sys
import types

from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import app_side as A  # noqa: E402


def photo():
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), "gray").save(buf, "JPEG")
    return buf.getvalue()


def client(calls):
    def create(**kw):
        calls.append(kw)
        return types.SimpleNamespace(
            stop_reason="end_turn", model=A.O.MODEL,
            content=[types.SimpleNamespace(type="text", text=json.dumps(dict(verdict="unsure", reason="blur")))],
            usage=types.SimpleNamespace(input_tokens=1, output_tokens=1))
    return lambda key: types.SimpleNamespace(beta=types.SimpleNamespace(messages=types.SimpleNamespace(create=create)))


def test_off_without_a_key_and_torch_is_not_needed():
    opinion = A.AppSecondOpinion(env={}, client_factory=lambda k: 1 / 0)
    assert opinion.status() == "off" and opinion.check(photo()) == {"status": "off"}
    assert "torch" not in sys.modules


def test_verdict_with_all_references_then_daily_cap():
    calls, now = [], [0]
    opinion = A.AppSecondOpinion(env={A.O.KEY_ENV: "fake"}, client_factory=client(calls), daily_cap=1,
                                 clock=lambda: now[0])
    assert opinion.check(photo())["verdict"] == "unsure"
    assert sum(b["type"] == "image" for b in calls[0]["messages"][0]["content"]) == len(A.O.REFERENCES) + 1
    assert "limit" in opinion.check(photo())["message"] and len(calls) == 1
    now[0] = 86400
    assert opinion.check(photo())["status"] == "done"


def test_bad_photos_are_not_sent_or_counted():
    calls = []
    opinion = A.AppSecondOpinion(env={A.O.KEY_ENV: "fake"}, client_factory=client(calls))
    assert opinion.check(b"not a photo")["status"] == "error"
    assert opinion.check(b"x" * (A.MAX_BYTES + 1))["status"] == "error"
    assert not calls and opinion.used == 0
