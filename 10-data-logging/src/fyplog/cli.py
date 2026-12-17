"""Command line: replay a text capture (file or stdin) into CSV, checks and plots.

No serial port is ever opened. Capture the board's output with any terminal or the Arduino IDE
serial monitor, save it to a text file, then run:  python -m fyplog --replay capture.txt
"""
import argparse
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

from .checks import format_results, run_all, summarize
from .parse import ParseStats, parse_lines
from .table import build_table, write_csv, write_events_csv
from .targets import Targets


def _parser():
    p = argparse.ArgumentParser(prog="fyplog", description=__doc__.split("\n\n")[0])
    p.add_argument("--replay", metavar="FILE", help="text capture to read ('-' or omitted = stdin)")
    p.add_argument("--out", default="fyplog-out", help="output directory (default fyplog-out)")
    p.add_argument("--no-plots", action="store_true", help="skip PNG plots (CSV and checks only)")
    p.add_argument("--strict", action="store_true", help="exit 1 if any check FAILs")
    for f in ("t-min", "t-max", "rh-min", "rh-max", "co2-max", "min-fraction", "min-run-s"):
        p.add_argument(f"--{f}", type=float, help=f"override target {f.replace('-', '_')}")
    return p


def _targets(args):
    over = {f: getattr(args, f) for f in ("t_min", "t_max", "rh_min", "rh_max", "co2_max",
                                          "min_fraction", "min_run_s") if getattr(args, f) is not None}
    return replace(Targets(), **over)


def _read(args):
    if args.replay in (None, "-"):
        yield from sys.stdin
        return
    with open(args.replay, "r", encoding="utf-8", errors="replace") as fh:
        yield from fh


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    stats = ParseStats()
    try:
        table = build_table(parse_lines(_read(args), stats=stats))
    except OSError as exc:
        print(f"cannot read input: {exc}", file=sys.stderr)
        return 2
    if not table.rows:
        print("no ALL/CTRL lines found in the input", file=sys.stderr)
        return 3
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "log.csv", "w", encoding="utf-8", newline="") as fh:
        write_csv(table.rows, fh)
    with open(out / "events.csv", "w", encoding="utf-8", newline="") as fh:
        write_events_csv(table.events, fh)
    results = run_all(table, _targets(args))
    text = format_results(results)
    (out / "checks.txt").write_text(text + "\n", encoding="utf-8")
    (out / "checks.json").write_text(json.dumps({
        "summary": summarize(results), "parse": asdict(stats), "dropped": table.dropped,
        "results": [asdict(r) for r in results]}, indent=2), encoding="utf-8")
    print(f"parsed {len(table.rows)} rows ({stats.lines} lines, {table.dropped} incomplete dropped, "
          f"{stats.noise} noise) -> {out}")
    print(text)
    if not args.no_plots:
        from .plot import make_plots
        try:
            for path in make_plots(table, out, tg=_targets(args)):
                print(f"plot: {path}")
        except RuntimeError as exc:
            print(f"plots skipped: {exc}", file=sys.stderr)
    return 1 if args.strict and summarize(results)["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
