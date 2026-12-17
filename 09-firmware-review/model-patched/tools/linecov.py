"""Stdlib-only line coverage (coverage.py / pytest-cov are not installed, no network).

Usage:  .venv/bin/python -I tools/linecov.py [pytest args]
Prints per-file line coverage of src/control_sim and exits non-zero below 80 %.
"""
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "control_sim")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
executed = {}


def tracer(frame, event, arg):
    fn = frame.f_code.co_filename
    if not fn.startswith(SRC):
        return None
    lines = executed.setdefault(fn, set())

    def local(frame, event, arg):
        if event == "line":
            lines.add(frame.f_lineno)
        return local

    lines.add(frame.f_lineno)
    return local


def code_lines(code, acc):
    for _, _, ln in code.co_lines():
        if ln:
            acc.add(ln)
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            code_lines(c, acc)
    return acc


def main():
    import pytest

    sys.settrace(tracer)
    rc = pytest.main(["-q", "-p", "no:cacheprovider"] + sys.argv[1:])
    sys.settrace(None)
    tot_n = tot_c = 0
    for name in sorted(os.listdir(SRC)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(SRC, name)
        with open(path) as f:
            code = compile(f.read(), path, "exec")
        want = code_lines(code, set())
        got = executed.get(path, set()) & want
        # module-level lines run at import time before tracing could start are counted via import below
        tot_n += len(want)
        tot_c += len(got)
        miss = sorted(want - got)
        print("%-14s %3d/%3d  %5.1f%%  missing: %s" % (name, len(got), len(want), 100.0 * len(got) / max(1, len(want)), miss))
    pct = 100.0 * tot_c / tot_n
    print("TOTAL line coverage: %d/%d = %.1f%%" % (tot_c, tot_n, pct))
    return rc or (0 if pct >= 80 else 1)


sys.exit(main())
