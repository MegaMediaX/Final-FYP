"""wifimock command line (localhost only, stdlib only).

  python -m wifimock serve (--replay FILE [--speed N] [--loop] | --synthetic [--seed N]) [--port P]
  python -m wifimock dump  (--replay FILE | --synthetic)      one status JSON to stdout
  python -m wifimock poll  --url http://127.0.0.1:P/status [--count N] [--interval S]
        prints ALL/CTRL lines for each new snapshot, so the output can be piped into
        10-data-logging (python -m fyplog --out DIR) without changing that tool.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from typing import List, Optional
from urllib.parse import urlsplit

from .feeds import ReplayFeed, SyntheticFeed
from .serialmap import to_serial_lines
from .server import DEFAULT_PORT, LOOPBACK_HOST, make_server

HTTP_TIMEOUT_S = 5.0


def _add_source(p: argparse.ArgumentParser) -> None:
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--replay", metavar="FILE", help="saved serial capture (ALL/CTRL lines)")
    src.add_argument("--synthetic", action="store_true", help="made-up deterministic data")
    p.add_argument("--speed", type=float, default=1.0, help="replay speed factor (default 1)")
    p.add_argument("--loop", action="store_true", help="restart the replay at the end")
    p.add_argument("--seed", type=int, default=0, help="synthetic data seed")


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="wifimock", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve", help="run the read-only mock server on 127.0.0.1")
    _add_source(serve)
    serve.add_argument("--host", default=LOOPBACK_HOST, help="must be 127.0.0.1")
    serve.add_argument("--port", type=int, default=DEFAULT_PORT)
    dump = sub.add_parser("dump", help="print one status JSON")
    _add_source(dump)
    poll = sub.add_parser("poll", help="poll a loopback /status and print ALL/CTRL lines")
    poll.add_argument("--url", required=True)
    poll.add_argument("--count", type=int, default=0, help="polls, 0 = until Ctrl-C")
    poll.add_argument("--interval", type=float, default=5.0)
    return ap


def _feed(args):
    if args.synthetic:
        return SyntheticFeed(seed=args.seed)
    return ReplayFeed.from_file(args.replay, speed=args.speed, loop=args.loop)


def _check_loopback_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "http" or parts.hostname != LOOPBACK_HOST:
        raise ValueError(f"poll accepts http://{LOOPBACK_HOST}:PORT/... only (loopback)")


def _poll(args) -> int:
    _check_loopback_url(args.url)
    last, n = None, 0
    while args.count == 0 or n < args.count:
        with urllib.request.urlopen(args.url, timeout=HTTP_TIMEOUT_S) as resp:  # noqa: S310
            status = json.loads(resp.read())
        key = (status["device"]["boot_count"], status["sample"]["seq"])
        if key != last:
            for line in to_serial_lines(status):
                print(line, flush=True)
            last = key
        n += 1
        if args.count == 0 or n < args.count:
            time.sleep(args.interval)
    return 0


def _serve(args) -> int:
    srv = make_server(_feed(args), host=args.host, port=args.port)
    host, port = srv.server_address[:2]
    print(f"wifimock serving http://{host}:{port}/ and /status (Ctrl-C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.cmd == "serve":
            return _serve(args)
        if args.cmd == "dump":
            print(json.dumps(_feed(args).status(), indent=2, allow_nan=False))
            return 0
        return _poll(args)
    except (OSError, ValueError) as exc:
        if isinstance(exc, urllib.error.URLError) or (
                isinstance(exc, ConnectionError) and args.cmd == "poll"):
            print(f"error: cannot reach {args.url}: {exc}", file=sys.stderr)
            return 1
        print(f"error: {exc}", file=sys.stderr)
        return 2
