"""Copy molddet's status.json into a <script> file so the static viewer works from file:// (written next to status.json) (no server)."""
from __future__ import annotations

import json
import os
import pathlib


def export_status_js(status_json: str | os.PathLike, dest: str | os.PathLike) -> bool:
    """Write `window.MOLD_STATUS = {...};` atomically. False if status.json is missing or unreadable."""
    try:
        data = json.loads(pathlib.Path(status_json).read_text())
    except (OSError, ValueError):
        return False
    dest = pathlib.Path(dest)
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_text("window.MOLD_STATUS = " + json.dumps(data) + ";\n")
    os.replace(tmp, dest)
    return True


def main(argv: list[str] | None = None) -> int:
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--status", default="mold_out/status.json")
    p.add_argument("--dest", default="mold_out/status.js")
    a = p.parse_args(argv)
    ok = export_status_js(a.status, a.dest)
    print("exported" if ok else "status.json missing or unreadable")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
