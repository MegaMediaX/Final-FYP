import sys
import types

import pytest
from fyplog import plot
from fyplog.parse import parse_lines
from fyplog.table import build_table
import synth


class FakeAx:
    def __init__(self, log):
        self.log = log

    def __getattr__(self, name):
        def call(*a, **k):
            self.log.append(name)
            return None
        return call


class FakeFig:
    def __init__(self, log):
        self.log = log
        self.saved = None

    def savefig(self, path, **k):
        self.saved = path
        self.log.append("savefig")
        open(path, "wb").write(b"\x89PNG fake")

    def __getattr__(self, name):
        return lambda *a, **k: None


class FakePlt:
    def __init__(self):
        self.log = []
        self.closed = []

    def subplots(self, n, *a, **k):
        fig = FakeFig(self.log)
        self.fig = fig
        return fig, [FakeAx(self.log) for _ in range(n)]

    def close(self, fig):
        self.closed.append(fig)


def table(n=30, **kw):
    lines = []
    for i in range(n):
        lines += synth.pair(fan=i % 2, hum=1, cool=1 if i > 10 else 0, pump=1 if i == 3 else 0, **kw)
    lines.insert(8, "MODE,MANUAL,cmd=F1")
    return build_table(parse_lines(lines))


def test_overview_and_relays_are_written_with_fake_pyplot(tmp_path):
    plt = FakePlt()
    paths = plot.make_plots(table(), tmp_path, plt=plt)
    assert [p.name for p in paths] == ["overview.png", "relays.png"]
    assert all(p.exists() for p in paths)
    assert "fill_between" in plt.log or "axhspan" in plt.log
    assert len(plt.closed) == 2


def test_plots_handle_err_values_and_empty_table(tmp_path):
    plt = FakePlt()
    t = build_table(parse_lines(synth.pair(airT=None, rh=None, co2=None, t1=None, t2=None)))
    assert len(plot.make_plots(t, tmp_path, plt=plt)) == 2
    assert plot.make_plots(build_table([]), tmp_path, plt=FakePlt()) == []


def test_runs_helper_groups_consecutive_on_samples():
    xs = [0, 5, 10, 15, 20]
    assert plot._runs(xs, [0, 1, 1, 0, 1]) == [(5, 10), (20, 5)]
    assert plot._runs(xs, [None, None, 1, 1, 1]) == [(10, 15)]
    assert plot._runs([], []) == []


def test_load_pyplot_reports_missing_matplotlib(monkeypatch):
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)
    with pytest.raises(RuntimeError, match="matplotlib"):
        plot._load_pyplot()


def test_real_matplotlib_renders_png(tmp_path):
    pytest.importorskip("matplotlib")
    paths = plot.make_plots(table(), tmp_path)
    for p in paths:
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and p.stat().st_size > 5000
