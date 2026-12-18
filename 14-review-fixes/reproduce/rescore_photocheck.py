#!/usr/bin/env python3
"""Re-score the frozen photo check into a scratch folder and compare with the committed CSVs.

Read-only on the repository: writes only to OUTDIR. Does what `photocheck_eval.py score` does
(same functions, same frozen config) but without the 'refuse second run' file check, and without
touching 04-tests-and-results/. Exit 0 only if both per-photo CSVs are byte-identical to the
expected sha256 recorded below (taken 2026-12-18 from the files the held-out scoring wrote).
Usage: 07-mold-detection/03-code/.venv/bin/python rescore_photocheck.py OUTDIR
"""
import hashlib, json, os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CODE = ROOT / "07-mold-detection" / "03-code"
EXPECTED = {
    "per-photo-held.csv": "84501415f0f08e293367873bda2030ef8a4761289dbbd079cedb03b6e73f31e0",
    "per-photo-dev.csv": "64f8447ad7e7da89dc1ffc1cbd0e78238887317e64ecbb6412cfcceca8aefc45",
}
FROZEN_SHA = "584ccbf76931177933a25e7285cc3e383cf5c36b1e611dfd618d0b6fe0367393"


def main(out):
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(CODE))
    import photocheck_eval as ev
    from molddet2 import photocheck as pc
    from molddet2.config import load_config
    from molddet2.geometry import build_geometry
    if ev.sha256_file(ev.FROZEN) != FROZEN_SHA:
        sys.exit("frozen config hash differs: abort")
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    cfg = pc.load_photo_config(ev.FROZEN)
    base = load_config(); area = build_geometry(base).area
    runner = ev.Runner(ev.build_items())
    report = {"frozen_sha256": FROZEN_SHA, "files": {}}
    ok = True
    for split in ("held", "dev"):
        rows = runner.run(cfg, split)
        for r in rows:
            src = next(i["path"] for i in runner.items if i["path"].name == r["file"] and i["set"] == r["set"])
            r["old_green_rule"] = ev.old_rule(src, base, area)
        name = f"per-photo-{split}.csv"
        ev.write_csv(out / name, rows)
        got = hashlib.sha256((out / name).read_bytes()).hexdigest()
        report["files"][name] = {"sha256": got, "expected": EXPECTED[name], "match": got == EXPECTED[name], "rows": len(rows)}
        ok &= got == EXPECTED[name]
    report["all_match"] = ok
    (out / "rescore-report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
