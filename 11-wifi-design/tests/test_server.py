"""HTTP mock: loopback only, GET-only, /status JSON and / HTML."""
import http.client
import json
import threading

import pytest

from conftest import make_row
from wifimock.server import make_server, render_page
from wifimock.status import build_status


class FixedFeed:
    def __init__(self, status):
        self._status = status

    def status(self):
        return self._status


@pytest.fixture
def served():
    st = build_status(make_row(mode="MANUAL", airT=None, rh=None, temp_ctrl=19.81),
                      seq=4, age_s=1.5, uptime_s=20)
    srv = make_server(FixedFeed(st), port=0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv
    srv.shutdown()
    srv.server_close()


def request(srv, method, path):
    host, port = srv.server_address[:2]
    conn = http.client.HTTPConnection(host, port, timeout=5)
    conn.request(method, path)
    resp = conn.getresponse()
    body = resp.read()
    conn.close()
    return resp, body


def test_binds_loopback_only(served):
    assert served.server_address[0] == "127.0.0.1"


@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.10", "", "::", "localhost.evil"])
def test_refuses_non_loopback_hosts(host):
    with pytest.raises(ValueError):
        make_server(FixedFeed({}), host=host, port=0)


def test_status_json(served, validator):
    resp, body = request(served, "GET", "/status")
    assert resp.status == 200
    assert resp.getheader("Content-Type").startswith("application/json")
    assert resp.getheader("Cache-Control") == "no-store"
    assert resp.getheader("Access-Control-Allow-Origin") is None
    data = json.loads(body)
    validator.validate(data)
    assert data["control"]["mode"] == "MANUAL"


def test_status_with_query_string(served):
    resp, _ = request(served, "GET", "/status?x=1")
    assert resp.status == 200


def test_html_page(served):
    resp, body = request(served, "GET", "/")
    text = body.decode()
    assert resp.status == 200
    assert resp.getheader("Content-Type").startswith("text/html")
    assert "default-src 'none'" in resp.getheader("Content-Security-Policy")
    assert '<meta http-equiv="refresh" content="5">' in text
    assert "MANUAL" in text and "ERR" in text
    assert "<form" not in text and "<script" not in text


def test_head_request(served):
    resp, body = request(served, "HEAD", "/status")
    assert resp.status == 200 and body == b""


def test_unknown_path_404(served):
    resp, _ = request(served, "GET", "/relay?fan=1")
    assert resp.status == 404


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH"])
def test_write_methods_refused(served, method):
    resp, _ = request(served, method, "/status")
    assert resp.status == 405
    assert resp.getheader("Allow") == "GET, HEAD"


def test_feed_error_gives_500_without_details():
    class Broken:
        def status(self):
            raise RuntimeError("secret internal detail")

    srv = make_server(Broken(), port=0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        resp, body = request(srv, "GET", "/status")
        assert resp.status == 500
        assert b"secret" not in body
    finally:
        srv.shutdown()
        srv.server_close()


def test_render_page_escapes_text():
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=5, fw="<b>x</b>")
    page = render_page(st)
    assert "<b>x</b>" not in page and "&lt;b&gt;" in page


def test_render_page_before_first_snapshot():
    from wifimock.status import empty_status
    page = render_page(empty_status(uptime_s=2))
    assert "No data yet" in page
    assert "STALE" in page


def test_nan_in_status_is_never_served_as_invalid_json():
    st = build_status(make_row(), seq=4, age_s=1.5, uptime_s=900)
    st["sensors"]["rh"] = float("nan")        # a feed bug must not emit "NaN"
    srv = make_server(FixedFeed(st), port=0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        resp, body = request(srv, "GET", "/status")
    finally:
        srv.shutdown()
        srv.server_close()
    assert resp.status == 500
    assert b"NaN" not in body
