"""Write examples/*.json from wifimock.examples (deterministic). Run from 11-wifi-design:
    PYTHONPATH=mock .venv/bin/python tools/gen_examples.py
"""
import json
from pathlib import Path

from wifimock.examples import build_examples

OUT = Path(__file__).resolve().parents[1] / "examples"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, doc in build_examples().items():
        (OUT / f"{name}.json").write_text(json.dumps(doc, indent=2) + "\n")
        print(f"wrote examples/{name}.json")


if __name__ == "__main__":
    main()
