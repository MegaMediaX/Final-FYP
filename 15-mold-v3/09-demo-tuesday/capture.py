"""Collect photos from the demo camera. Example:
  python -I -B capture.py --folder data/incoming --count 60
The script folder is added to sys.path explicitly because -I removes it."""
import argparse
import pathlib
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import demo_lib as D  # noqa: E402
import sources as S  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    S.add_source_args(ap)
    ap.add_argument("--out", default=str(D.DATA / "healthy"))
    ap.add_argument("--count", type=int, default=60)
    a = ap.parse_args(argv)
    src = S.make_source(a, a.out)
    n, failures = 0, 0
    print(f"saving {a.count} photos to {a.out} (Ctrl-C to stop)")
    while n < a.count:
        try:
            path = src.grab()
            failures = 0
        except Exception as e:  # a camera hiccup must be visible but not end the session
            failures += 1
            print(f"  capture error ({failures}/5): {e}")
            if failures >= 5:
                raise SystemExit("5 failures in a row; check the camera")
            path = None
        if path:
            n += 1
            print(f"  {n}/{a.count} {path.name}")
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
