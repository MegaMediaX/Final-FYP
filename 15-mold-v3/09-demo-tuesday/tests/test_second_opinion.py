"""Second opinion: no real API call is ever made here (fake client)."""
import json
import pathlib
import sys
import threading
import types
import urllib.request

import pytest
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import demo_lib as D  # noqa: E402
import live_demo as L  # noqa: E402
import second_opinion as O  # noqa: E402

FAKE_KEY = "sk-ant-test-not-a-real-key"


class FakeClient:
    def __init__(self, verdict="mold", stop="end_turn", model=O.MODEL, error=None):
        self.calls, self.error = [], error
        self.answer = types.SimpleNamespace(
            stop_reason=stop, model=model,
            content=[types.SimpleNamespace(type="text", text=json.dumps({"verdict": verdict, "reason": "a patch"}))],
            usage=types.SimpleNamespace(input_tokens=1000, cache_creation_input_tokens=0,
                                        cache_read_input_tokens=0, output_tokens=100))
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls.append(kw)
        if self.error:
            raise self.error
        return self.answer


@pytest.fixture
def photo(tmp_path):
    p = tmp_path / "p.jpg"
    exif = Image.Exif()
    exif[0x010F] = "CameraMaker"
    Image.new("RGB", (3000, 2000), "gray").save(p, exif=exif)
    return p


def make(client, **kw):
    return O.SecondOpinion(FAKE_KEY, client_factory=lambda key: client, **kw)


def done(op):
    op.thread.join(10)
    return op.snapshot()


def test_key_comes_from_env_then_file_else_none(tmp_path):
    f = tmp_path / "key"
    assert O.load_key(env={}, path=f) == (None, "")
    f.write_text("from-file\n")
    assert O.load_key(env={}, path=f)[0] == "from-file"
    assert O.load_key(env={O.KEY_ENV: "from-env"}, path=f)[0] == "from-env"


def test_without_a_key_it_is_off_and_builds_nothing(photo):
    op = O.SecondOpinion(None, client_factory=lambda k: pytest.fail("client built without a key"))
    assert op.snapshot()["status"] == "off"
    assert op.request(photo) is False


def test_references_are_train_photos_with_healthy_and_mold():
    picked = O.reference_rows()
    assert len(picked) == len(O.REFERENCES)
    assert all(row["split"] == "TRAIN" and row["dataset"] in ("D-ZEN", "D-MEND") for row, _ in picked)
    assert {label.split(".")[0] for _, label in picked} == {"MOLD", "NOT MOLD"}


def test_photo_is_downscaled_and_loses_its_exif(photo):
    import base64
    import io
    img = Image.open(io.BytesIO(base64.b64decode(O.jpeg_b64(photo, O.PHOTO_SIDE))))
    assert max(img.size) == O.PHOTO_SIDE and not img.getexif()


def test_one_request_returns_the_verdict_and_cost(photo, capsys):
    client = FakeClient("unsure")
    op = make(client)
    assert op.request(photo, "note") is True
    state = done(op)
    assert (state["status"], state["verdict"], state["note"]) == ("done", "unsure", "note")
    assert state["cost"] == pytest.approx((1000 * 4 + 100 * 20) / 1e6)
    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["fallbacks"] == "default"
    content = call["messages"][0]["content"]
    assert sum(b["type"] == "image" for b in content) == len(O.REFERENCES) + 1
    assert FAKE_KEY not in json.dumps(state) + capsys.readouterr().out + json.dumps(call)


def test_same_photo_is_not_paid_twice_and_the_cap_holds(photo, tmp_path):
    client = FakeClient()
    op = make(client, max_checks=1)
    op.request(photo)
    done(op)
    assert op.request(photo) and op.snapshot()["cost"] == 0.0
    other = tmp_path / "other.jpg"
    Image.new("RGB", (64, 64)).save(other)
    assert op.request(other) is False
    assert "limit" in op.snapshot()["message"] and len(client.calls) == 1


@pytest.mark.parametrize("client", [FakeClient(stop="refusal"), FakeClient(stop="max_tokens"),
                                    FakeClient(error=ValueError("boom " + FAKE_KEY))])
def test_failures_show_a_plain_message_without_the_exception_text(photo, client, capsys):
    op = make(client)
    op.request(photo)
    state = done(op)
    assert state["status"] == "error" and state["message"]
    assert FAKE_KEY not in state["message"] + capsys.readouterr().out


def test_asked_once_per_alarm_not_once_per_photo(photo):
    asked = []
    opinion = types.SimpleNamespace(request=lambda path, note: asked.append(note))
    scores = iter([2, 2, 2, 2, 2, 0, 0, 0, 2, 2, 2])
    det = types.SimpleNamespace(threshold=1.0, score=lambda p: dict(
        score=next(scores), dist=__import__("numpy").zeros((D.GRID, D.GRID), "float32"),
        threshold=1.0, light_warning=None))
    persist, state = D.Persistence(3), L.State(60)
    for i in range(11):
        L.process(det, persist, photo, state, str(i), opinion)
    assert asked == ["2", "10"]


def test_page_serves_the_verdict_and_the_flagged_photo_locally(photo):
    op = make(FakeClient("not_mold"))
    op.request(photo)
    done(op)
    server = L.make_server(L.State(60), 0, op)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}"
        body = urllib.request.urlopen(url + "/state.json").read().decode()
        assert json.loads(body)["second"]["verdict"] == "not_mold" and FAKE_KEY not in body
        assert urllib.request.urlopen(url + "/flagged.jpg").read() == op.jpeg and op.jpeg.startswith(b"\xff\xd8")
        assert b"Second opinion" in urllib.request.urlopen(url + "/").read()
    finally:
        server.shutdown()
        server.server_close()


def test_the_real_sdk_builds_the_request_and_reads_the_reply_offline(photo):
    """The library's own serialiser and parser, with the network replaced by a function in this test."""
    anthropic, httpx = pytest.importorskip("anthropic"), pytest.importorskip("httpx2")
    seen = []

    def answer(request):
        seen.append(request)
        return httpx.Response(200, json=dict(
            id="msg_test", type="message", role="assistant", model=O.MODEL, stop_reason="end_turn",
            content=[dict(type="text", text=json.dumps(dict(verdict="not_mold", reason="a sticker")))],
            usage=dict(input_tokens=10, output_tokens=5)))

    client = anthropic.Anthropic(api_key=FAKE_KEY, base_url=O.API_URL,
                                 http_client=httpx.Client(transport=httpx.MockTransport(answer)))
    out = O.ask(client, [], O.jpeg_b64(photo, 256))
    body = json.loads(seen[0].content)
    assert out["verdict"] == "not_mold" and seen[0].url.host == "api.anthropic.com"
    assert body["fallbacks"] == "default" and body["output_config"]["format"]["type"] == "json_schema"
    assert "server-side-fallback-2026-07-01" in seen[0].headers["anthropic-beta"]
