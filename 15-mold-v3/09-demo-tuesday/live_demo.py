"""Live scoring page on http://127.0.0.1:8765 (localhost only).
  python -I -B live_demo.py --webcam 0                 (needs data/bank.pt)
  python -I -B live_demo.py --replay                   (public VAL photos, no camera, never TEST)
  python -I -B live_demo.py --replay --once            (no page: run the playlist and write a report)"""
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

HOST = "127.0.0.1"
REPLAY_BANK_N = 50

PAGE = b"""<!doctype html><meta charset=utf-8><title>Healthy-only change detector</title>
<style>body{font:16px sans-serif;margin:16px;max-width:980px}img{max-width:100%}
#b{padding:12px;font-size:24px;color:#fff;background:#666}small{color:#555}</style>
<div id=b>starting</div><p id=s></p><p id=w style="color:#a60"></p><img id=f>
<p><small>Proof of concept, not validated. An alarm means "looks unlike the healthy photos", not "mold".
Light changes or movement can also raise it.</small></p>
<script>
let seq=-1;
async function tick(){try{const r=await(await fetch('/state.json',{cache:'no-store'})).json();
const b=document.getElementById('b');
let t=r.alarm?'ALARM: persistent change':(r.above?'above threshold, waiting for persistence':'looks like the healthy photos');
let c=r.alarm?'#b00':(r.above?'#c70':'#270');
if(r.seq<1){t='waiting for the first photo';c='#666'}
if(r.error||r.age>r.stale_after){t='NO NEW PHOTO ('+Math.round(r.age)+' s) '+(r.error||'');c='#666'}
b.textContent=t;b.style.background=c;
document.getElementById('s').textContent=r.seq<1?'':'score '+r.score.toFixed(3)+' / threshold '+r.threshold.toFixed(3)+'   streak '+r.streak+'   '+r.note;
document.getElementById('w').textContent=r.light_warning||'';
if(r.seq!==seq&&r.seq>0){seq=r.seq;document.getElementById('f').src='/frame.jpg?'+seq}
}catch(e){const b=document.getElementById('b');b.textContent='demo program stopped';b.style.background='#666'}
setTimeout(tick,500)}tick();
</script>"""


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


def make_server(state, port):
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
                body, kind = json.dumps(state.snapshot()).encode(), "application/json"
            elif path == "/frame.jpg" and state.jpeg:
                body, kind = state.jpeg, "image/jpeg"
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return http.server.ThreadingHTTPServer((HOST, port), Handler)


def process(det, persist, path, state, note=""):
    r = det.score(path)
    above = r["score"] > det.threshold
    alarm = persist.update(above)
    img = D.overlay(path, r["dist"], det.threshold)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    state.frame(buf.getvalue(), alarm=alarm, above=above, score=r["score"], threshold=det.threshold,
                streak=persist.above, note=note, light_warning=r["light_warning"])
    return r, alarm, img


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
    server = make_server(state, a.port)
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
                            f"REPLAY public VAL photo, true label: {row['cls']}")
                    i += 1
                else:
                    path = source.grab()
                    if path:
                        process(det, persist, path, state, path.name)
            except Exception as e:  # shown on the page; a dead camera must not look like "healthy"
                print("error:", e)
                state.fail(str(e)[:200])
            time.sleep(a.interval)
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
