"""Read-only HTTP mock of the board's status server. Binds 127.0.0.1 only.

GET /        small HTML page, refreshes itself every 5 s, no script, no form
GET /status  JSON (status.schema.json)
Anything else: 404; any method other than GET/HEAD: 405. No path can change anything.
"""
import html
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional
from urllib.parse import urlsplit

LOOPBACK_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
log = logging.getLogger("wifimock")

_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
}


def _cell(value) -> str:
    if value is None:
        return "ERR"
    if isinstance(value, bool):
        return "ON" if value else "off"
    return html.escape(str(value))


def _plain(value) -> str:
    return "-" if value is None else html.escape(str(value))


def render_page(status: dict) -> str:
    """Server-side HTML, same as the board page in spec.md (meta refresh, no JS)."""
    s, c, d, smp = status["sensors"], status["control"], status["device"], status["sample"]
    alerts = " ".join(html.escape(a["code"]) for a in status["alerts"]) or "none"
    if smp["seq"] == 0:
        body = "<p>No data yet (first reading comes about 5 s after boot).</p>"
    else:
        rows = [("Mode", _cell(c["mode"])), ("Temp used by cooler (C)", _cell(c["temp_ctrl"])),
                ("Air T (C)", _cell(s["airT"])), ("RH (%)", _cell(s["rh"])),
                ("CO2 (ppm)", _cell(s["co2"])), ("Soil (%)", _cell(s["soil"])),
                ("DS18B20 1 / 2 (C)", f"{_cell(s['t1'])} / {_cell(s['t2'])}"),
                ("Fans", _cell(c["fan"])), ("Humidifier", _cell(c["hum"])),
                ("Cooler", _cell(c["cool"])), ("Pump", _cell(c["pump"]))]
        body = "<table>" + "".join(
            f"<tr><th>{html.escape(k)}</th><td>{v}</td></tr>" for k, v in rows) + "</table>"
    return (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        '<meta http-equiv="refresh" content="5">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Mushroom chamber</title>"
        "<style>body{font-family:sans-serif;margin:1em}th{text-align:left;padding-right:1em}"
        "</style></head><body><h1>Mushroom chamber</h1>"
        f"<p>Alerts: <b>{alerts}</b></p>{body}"
        f"<p>Data age {smp['age_s']} s, sample {smp['seq']}, up {d['uptime_s']} s, "
        f"boot {_plain(d['boot_count'])}, fw {_plain(d['fw'])}. Read-only page.</p>"
        "</body></html>")


class StatusHandler(BaseHTTPRequestHandler):
    server_version = "fyp-wifimock/1"
    sys_version = ""

    def _send(self, code: int, ctype: str, body: bytes, extra: Optional[dict] = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in {**_HEADERS, **(extra or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _route(self):
        path = urlsplit(self.path).path
        if path not in ("/", "/status"):
            self._send(404, "text/plain; charset=utf-8", b"not found\n")
            return
        try:
            status = self.server.feed.status()
            body = (json.dumps(status, separators=(",", ":"), allow_nan=False).encode()
                    if path == "/status" else None)
        except Exception:  # never leak internals to the client; log locally
            log.exception("feed failed")
            self._send(500, "text/plain; charset=utf-8", b"internal error\n")
            return
        if path == "/status":
            self._send(200, "application/json", body)
        else:
            self._send(200, "text/html; charset=utf-8", render_page(status).encode())

    def do_GET(self):  # noqa: N802 (stdlib naming)
        self._route()

    def do_HEAD(self):  # noqa: N802
        self._route()

    def _refuse(self):
        self._send(405, "text/plain; charset=utf-8", b"read-only\n", {"Allow": "GET, HEAD"})

    do_POST = do_PUT = do_DELETE = do_PATCH = _refuse

    def log_message(self, fmt, *args):
        log.debug("%s " + fmt, self.address_string(), *args)


def make_server(feed, host: str = LOOPBACK_HOST, port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    """Create (not start) the server. Only 127.0.0.1 is accepted as host."""
    if host != LOOPBACK_HOST:
        raise ValueError(f"mock binds loopback {LOOPBACK_HOST} only, not {host!r}")
    srv = ThreadingHTTPServer((host, port), StatusHandler)
    srv.daemon_threads = True
    srv.feed = feed
    return srv
