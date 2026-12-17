import pytest
from fyplog.parse import ParseStats, parse_line, parse_lines
import synth


def test_all_line_full_values():
    ev = parse_line(synth.all_line(t1=21.38, t2=18.25, tavg=19.81, airT=20.3, rh=58.1,
                                   soil1=0, soil2=0, soil=0, co2=970, co2warm=0))
    assert ev.kind == "ALL" and ev.complete and not ev.legacy
    assert ev.data == {"t1": 21.38, "t2": 18.25, "tavg": 19.81, "airT": 20.3, "rh": 58.1,
                       "soil1": 0, "soil2": 0, "soil": 0, "co2": 970, "co2warm": 0}


def test_all_line_err_values_become_none():
    ev = parse_line(synth.all_line(t1=None, t2=None, airT=None, rh=None, soil1=None,
                                   soil2=None, co2=None))
    assert ev.complete
    for k in ("t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil", "co2"):
        assert ev.data[k] is None
    assert ev.data["co2warm"] == 0


def test_legacy_air_alias_and_missing_tavg_flagged():
    ev = parse_line("ALL,t1=14.0,t2=13.8,air=14.9,rh=66,soil1=11,soil2=0,co2=660")
    assert ev.complete and ev.legacy
    assert ev.data["airT"] == 14.9 and ev.data["co2"] == 660
    assert "air" not in ev.data and "tavg" not in ev.data


def test_ctrl_line():
    ev = parse_line(synth.ctrl_line(mode="MANUAL", fan=1, hum=0, cool=1, pump=0, fanWhy="CO2+RH"))
    assert ev.kind == "CTRL" and ev.complete
    assert ev.data == {"mode": "MANUAL", "fan": 1, "hum": 0, "cool": 1, "pump": 0,
                       "fanWhy": "CO2+RH"}


def test_ctrl_line_without_fanwhy_is_legacy_but_complete():
    ev = parse_line("CTRL,mode=AUTO,fan=0,hum=1,cool=0,pump=0")
    assert ev.complete and ev.legacy and ev.data["fanWhy"] is None


@pytest.mark.parametrize("line", [
    "ALL,t1=20.00,t2=20.20,tavg=20.10,airT=20.1,rh=8",   # cut in a number, no co2
    "ALL,t1=20.00,t2=20.20,tavg=20.10,airT=20.1,rh=87.0,soil1=70,soil2=72,soil=71,co2=70",
    "ALL,t1=20.00,t2=20.20,tavg=20.10,airT=20.1,rh=87.0,soil1=70,soil2=72,soil=71,co2=700,co2warm=",
    "ALL,",
])
def test_truncated_all_is_incomplete(line):
    ev = parse_line(line)
    assert ev is not None and ev.kind == "ALL" and not ev.complete


@pytest.mark.parametrize("line", [
    "CTRL,mode=AUTO,fan=1,hu",
    "CTRL,mode=AUTO,fan=1,hum=0,cool=0,pump=0,fanWhy=CO",
    "CTRL,mode=AUTO,fan=1,hum=0,cool=0,pump=",
])
def test_truncated_ctrl_is_incomplete(line):
    ev = parse_line(line)
    assert ev.kind == "CTRL" and not ev.complete


def test_bad_numeric_field_marks_incomplete_and_is_counted():
    stats = ParseStats()
    ev = parse_line("ALL,t1=2x.0,t2=20.20,tavg=20.1,airT=20.1,rh=87.0,soil1=70,soil2=72,"
                    "soil=71,co2=700,co2warm=0", stats=stats)
    assert not ev.complete and "t1" not in ev.data
    assert stats.bad_fields == 1


def test_mode_events():
    assert parse_line("MODE,AUTO").data == {"mode": "AUTO", "cmd": None}
    ev = parse_line("MODE,MANUAL,cmd=P10")
    assert ev.kind == "MODE" and ev.data == {"mode": "MANUAL", "cmd": "P10"}


def test_cmd_unknown_keeps_text_with_commas_and_equals():
    ev = parse_line("CMD,unknown=H0X")
    assert ev.kind == "CMD_UNKNOWN" and ev.data == {"cmd": "H0X"}
    assert parse_line("CMD,unknown=A,B=").data == {"cmd": "A,B="}


def test_boot_banner_and_other_boot_noise():
    stats = ParseStats()
    assert parse_line("=== FYP sensor board: automatic control ===", stats=stats).kind == "BOOT"
    assert parse_line("DS18B20 probes found: 2 (expected 2)", stats=stats) is None
    assert parse_line("CO2 warming up for 3 min: fans ignore CO2 until then", stats=stats) is None
    assert parse_line("", stats=stats) is None
    assert stats.boot == 1 and stats.noise == 3 and stats.lines == 4


def test_garbage_prefix_before_marker_is_tolerated():
    ev = parse_line("\x00\xff\x1bALL," + synth.all_line()[4:])
    assert ev.kind == "ALL" and ev.complete


def test_garbage_only_line_is_noise():
    assert parse_line("rst:0x1 (POWERON_RESET),boot:0x13") is None
    assert parse_line("ets Jun  8 2016 00:22:57") is None


def test_marker_inside_word_is_not_a_line():
    assert parse_line("INSTALL,x=1") is None
    assert parse_line("MYCTRL,mode=AUTO") is None


@pytest.mark.parametrize("prefix,expected", [
    ("12:34:56.500 -> ", 12 * 3600 + 34 * 60 + 56.5),
    ("[00:00:10] ", 10.0),
    ("2026-12-17T10:00:00 ", 1797501600.0),
    ("2026-12-17 10:00:00.250 | ", 1797501600.25),
    ("", None),
])
def test_timestamp_prefixes(prefix, expected):
    ev = parse_line(prefix + synth.ctrl_line())
    assert ev.kind == "CTRL" and ev.ts == expected


def test_parse_lines_streams_and_counts():
    lines = synth.boot() + synth.pair() + ["MODE,MANUAL,cmd=F1", "CMD,unknown=X"]
    stats = ParseStats()
    kinds = [e.kind for e in parse_lines(lines, stats=stats)]
    assert kinds == ["BOOT", "ALL", "CTRL", "MODE", "CMD_UNKNOWN"]
    assert (stats.all, stats.ctrl, stats.mode, stats.cmd_unknown) == (1, 1, 1, 1)
    assert stats.lines == len(lines)


def test_parse_lines_handles_crlf_and_bytes_free_text():
    kinds = [e.kind for e in parse_lines([synth.all_line() + "\r\n", synth.ctrl_line() + "\r\n"])]
    assert kinds == ["ALL", "CTRL"]


def test_stats_truncated_and_legacy_counters():
    stats = ParseStats()
    list(parse_lines(["ALL,t1=1", "ALL,t1=14.0,t2=13.8,air=14.9,rh=66,soil1=11,soil2=0,co2=660"],
                     stats=stats))
    assert stats.truncated == 1 and stats.legacy == 1
