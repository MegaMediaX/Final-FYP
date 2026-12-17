"""CLI: python -m molddet.run --config cfg --frames DIR --out DIR"""
from __future__ import annotations

import argparse
import pathlib
import sys

from .config import ConfigError, load_config
from .pipeline import run_pipeline


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="molddet.run", description="RGB grid-cell mold detector (replay a frame folder).")
    p.add_argument("--config", help="YAML or JSON config (omit for design defaults)")
    p.add_argument("--frames", required=True, help="folder of camera JPEGs (read only)")
    p.add_argument("--out", required=True, help="output folder (logs, annotated, status.json)")
    p.add_argument("--events", help="events.csv (default: <frames>/events.csv)")
    p.add_argument("--no-images", action="store_true", help="skip annotated JPEGs")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        cfg = load_config(args.config)
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    frames = pathlib.Path(args.frames)
    if not frames.is_dir():
        print(f"frames folder not found: {frames}", file=sys.stderr)
        return 2
    run = run_pipeline(cfg, frames, args.out, args.events, write_images=not args.no_images)
    for camera, results in run.results.items():
        print(f"{camera}: {len(results)} frames, final status {results[-1].system_status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
