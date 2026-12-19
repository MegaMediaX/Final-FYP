"""Live scoring page on http://127.0.0.1:8765 (localhost only).
  python -I -B live_demo.py --webcam 0                 (needs data/bank.pt)
  python -I -B live_demo.py --replay                   (public VAL photos, no camera, never TEST)
  python -I -B live_demo.py --replay --once            (no page: run the playlist and write a report)
With an API key (see second_opinion.py) each new alarm also gets an Opus second opinion on the page."""
import argparse
import http.server
import io
import json
import pathlib
import sys
import threading
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import demo_lib as D  # noqa: E402
import sources as S  # noqa: E402
import build_bank  # noqa: E402
import flow as F  # noqa: E402
import second_opinion as O  # noqa: E402

HOST = "127.0.0.1"
REPLAY_BANK_N = 50

PAGE = (pathlib.Path(__file__).resolve().parent / "page.html").read_bytes()


FLOW_PAGE = (pathlib.Path(__file__).resolve().parent / "flow.html").read_bytes()


class State:
    def __init__(self, stale_after):
        self.lock = threading.Lock()
        self.jpeg = b""
        self.updated = time.time()
        self.data = dict(seq=0, alarm=False, above=False, score=0.0, threshold=0.0, streak=0, note="",
                         light_warning=None, error=None, stale_after=stale_after)

    def frame(self, jpeg, **fields):
        with self.lock:
            self.jpeg, self.updated = jpeg, time.time()
            self.data = {**self.data, **fields, "seq": self.data["seq"] + 1, "error": None}

    def fail(self, message):
        with self.lock:
            self.data = {**self.data, "error": message}

    def snapshot(self):
        with self.lock:
            return {**self.data, "age": time.time() - self.updated}


def make_server(state, port, opinion=None, flow=None):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            # Host check: another web page cannot reach this through a DNS name pointing at 127.0.0.1.
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            if host not in ("127.0.0.1", "localhost"):
                return self.send_error(403)
            path = self.path.split("?")[0]
            if path == "/":
                body, kind = PAGE, "text/html; charset=utf-8"
            elif path == "/state.json":
                second = opinion.snapshot() if opinion else dict(status="off", id=0)
                body, kind = json.dumps({**state.snapshot(), "second": second}).encode(), "application/json"
            elif path == "/frame.jpg" and state.jpeg:
                body, kind = state.jpeg, "image/jpeg"
            elif path == "/flagged.jpg" and opinion and opinion.jpeg:
                body, kind = opinion.jpeg, "image/jpeg"
            elif path == "/flow" and flow:
                body, kind = FLOW_PAGE, "text/html; charset=utf-8"
            elif path == "/flow.json" and flow:
                body, kind = json.dumps(flow.snapshot()).encode(), "application/json"
            elif path == "/checked.jpg" and flow and flow.jpeg:
                body, kind = flow.jpeg, "image/jpeg"
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            # The custom header forces a browser preflight, which is never answered: another web page cannot
            # press the button (and spend money) for you.
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            if host not in ("127.0.0.1", "localhost") or self.headers.get("X-Check") != "1":
                return self.send_error(403)
            if self.path != "/check" or not flow:
                return self.send_error(404)
            self.send_response(202 if flow.start() else 409)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    return http.server.ThreadingHTTPServer((HOST, port), Handler)


def process(det, persist, path, state, note="", opinion=None):
    r = det.score(path)
    above = r["score"] > det.threshold
    was_alarm = persist.alarm
    alarm = persist.update(above)
    img = D.overlay(path, r["dist"], det.threshold)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    state.frame(buf.getvalue(), alarm=alarm, above=above, score=r["score"], threshold=det.threshold,
                streak=persist.above, note=note, light_warning=r["light_warning"])
    if opinion and alarm and not was_alarm:  # once per alarm, on the photo that raised it
        opinion.request(path, note)
    return r, alarm, img


class Locked:
    """The live loop and "Check now" share one model: one photo at a time."""

    def __init__(self, det):
        self.det, self.lock = det, threading.Lock()
        self.threshold = det.threshold

    def score(self, path):
        with self.lock:
            return self.det.score(path)


def scorer(det):
    def score(path):
        r = det.score(path)
        buf = io.BytesIO()
        D.overlay(path, r["dist"], det.threshold).save(buf, "JPEG", quality=88)
        return r, buf.getvalue()
    return score


# ------------------------------------------------------------ replay (public VAL only)
def replay_plan(domain, rows=None, per_block=8, seed=0):
    """Bank photos = healthy TRAIN. Healthy VAL clusters are split in two halves: one sets the threshold,
    the other is replayed, then diseased VAL photos. poc_lib.load_rows('dry') drops TEST rows at read time."""
    rows = P_rows() if rows is None else rows
    train = D.P.select(rows, domain, "TRAIN", True)
    val_h = D.P.select(rows, domain, "VAL", True)
    val_d = D.P.select(rows, domain, "VAL", False)
    keys = sorted({r["cluster_key"] for r in val_h})
    thr_keys = set(keys[::2])
    thr = [r for r in val_h if r["cluster_key"] in thr_keys]
    show_h = [r for r in val_h if r["cluster_key"] not in thr_keys]
    fit = D.P.sample_subset(train, min(REPLAY_BANK_N, len(train)), seed)
    spread = lambda rs, n: rs[::max(1, len(rs) // n)][:n]
    playlist = spread(show_h, per_block)
    classes = sorted({r["cls"] for r in val_d})
    for c in classes:
        playlist += spread([r for r in val_d if r["cls"] == c], max(3, per_block // max(1, len(classes))))
    playlist += spread(show_h[1:], 4)
    used = fit + thr + playlist
    if any(r["split"] not in ("TRAIN", "VAL") for r in used):
        raise AssertionError("replay may only use TRAIN and VAL rows")
    return fit, thr, playlist


def P_rows():
    return D.P.load_rows("dry")


def replay_detector(domain, ex, dev):
    fit, thr, playlist = replay_plan(domain)
    print(f"replay {domain}: bank {len(fit)} healthy TRAIN, threshold {len(thr)} healthy VAL, {len(playlist)} VAL frames")
    bank, t, _ = D.fit_detector([D.RAW / r["path"] for r in fit], [D.RAW / r["path"] for r in thr], ex, dev)
    return D.Detector(bank, t, None, ex, dev), playlist


def run_once(det, playlist, persist, out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    state, frames = State(60), []
    for i, row in enumerate(playlist):
        r, alarm, img = process(det, persist, D.RAW / row["path"], state)
        img.save(out / f"{i:03d}_{row['cls']}.jpg", quality=88)
        frames.append(dict(i=i, truth=row["cls"], path=row["path"], split=row["split"], score=r["score"],
                           above=r["score"] > det.threshold, alarm=alarm))
    counts = {}
    for f in frames:
        c = counts.setdefault(f["truth"], dict(frames=0, above=0))
        c["frames"] += 1
        c["above"] += f["above"]
    report = dict(note="Replay of public VAL photos; a playlist, not a time series. Not an accuracy result.",
                  threshold=det.threshold, above_threshold_by_class=counts, frames=frames)
    (out / "report.json").write_text(json.dumps(report, indent=1))
    print(f"threshold {det.threshold:.3f}")
    for f in frames:
        print(f"  {f['i']:3d} {f['truth']:8s} score {f['score']:.3f} {'ABOVE' if f['above'] else 'ok':5s} {'ALARM' if f['alarm'] else ''}")
    for k, v in counts.items():
        print(f"  {k}: {v['above']}/{v['frames']} above threshold")
    print(f"report and overlays in {out}")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    S.add_source_args(ap)
    ap.add_argument("--replay", action="store_true")
    ap.add_argument("--once", action="store_true", help="with --replay: no page, write a report and exit")
    ap.add_argument("--domain", default="D-ZEN", choices=["D-ZEN", "D-MEND"])
    ap.add_argument("--bank", default=str(D.DATA / "bank.pt"))
    ap.add_argument("--persist", type=int, default=3, help="consecutive frames to raise / clear the alarm")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--report-dir")
    ap.add_argument("--no-second-opinion", action="store_true", help="never send a photo anywhere")
    ap.add_argument("--max-checks", type=int, default=O.MAX_CHECKS, help="paid second-opinion calls per run")
    a = ap.parse_args(argv)
    if a.once and not a.replay:
        ap.error("--once needs --replay")
    if not a.replay and not pathlib.Path(a.bank).exists():
        raise SystemExit(f"{a.bank} not found: run build_bank.py first, or use --replay")
    source = None if a.replay else S.make_source(a, D.DATA / "live")
    persist = D.Persistence(a.persist, a.persist)
    dev = D.device()
    ex = D.B.Extractor(dev)
    if a.replay:
        det, playlist = replay_detector(a.domain, ex, dev)
        if a.once:
            run_once(det, playlist, persist, a.report_dir or D.DATA / "replay" / a.domain)
            return
    else:
        det = build_bank.load(a.bank, ex, dev)
    # A watched folder only produces photos when someone takes one, so allow longer gaps there.
    state = State(600 if a.folder else max(20, 5 * a.interval))
    opinion = O.from_environment(a.no_second_opinion, a.max_checks)
    det, newest = Locked(det), {}
    flow = F.Flow(lambda: newest.get("photo"), scorer(det), opinion, D.DATA / "outbox")
    server = make_server(state, a.port, opinion, flow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"open http://{HOST}:{server.server_address[1]}  (Ctrl-C to stop)")
    i = 0
    try:
        while True:
            try:
                if a.replay:
                    row = playlist[i % len(playlist)]
                    if i and i % len(playlist) == 0:
                        persist = D.Persistence(a.persist, a.persist)
                    process(det, persist, D.RAW / row["path"], state,
                            f"REPLAY public VAL photo, true label: {row['cls']}", opinion)
                    newest["photo"] = (D.RAW / row["path"],
                                       f"the replay (a stored public photo, not a camera; true label: {row['cls']})",
                                       time.time())
                    i += 1
                else:
                    path = source.grab()
                    if path:
                        process(det, persist, path, state, path.name, opinion)
                        newest["photo"] = (path, "the laptop's camera source", time.time())
            except Exception as e:  # shown on the page; a dead camera must not look like "healthy"
                print("error:", e)
                state.fail(str(e)[:200])
            time.sleep(a.interval)
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
