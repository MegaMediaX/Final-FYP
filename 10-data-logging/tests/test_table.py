import io
from fyplog.parse import parse_lines
from fyplog.table import ROW_COLUMNS, build_table, write_csv, write_events_csv
import synth


def table(lines):
    return build_table(parse_lines(lines))


def test_pairs_become_rows_with_synthetic_5s_clock():
    t = table(synth.pair(airT=20.0) + synth.pair(airT=21.0, fan=1, fanWhy="RH"))
    assert [r["t_s"] for r in t.rows] == [0.0, 5.0]
    assert t.rows[1]["airT"] == 21.0 and t.rows[1]["fan"] == 1 and t.rows[1]["fanWhy"] == "RH"
    assert t.rows[0]["mode"] == "AUTO" and t.rows[0]["temp_ctrl"] == 20.0


def test_control_temp_falls_back_to_tavg_when_dht_err():
    t = table(synth.pair(airT=None, rh=None, t1=22.0, t2=23.0))
    assert t.rows[0]["temp_ctrl"] == 22.5
    t = table(synth.pair(airT=None, rh=None, t1=None, t2=None))
    assert t.rows[0]["temp_ctrl"] is None


def test_timestamps_override_synthetic_clock_and_roll_over_midnight():
    lines = [f"23:59:55.0 -> {synth.all_line()}", f"23:59:55.1 -> {synth.ctrl_line()}",
             f"00:00:00.0 -> {synth.all_line()}", f"00:00:00.1 -> {synth.ctrl_line()}"]
    t = table(lines)
    assert [r["t_s"] for r in t.rows] == [86395.0, 86400.0]


def test_incomplete_all_dropped_and_following_ctrl_not_misattached():
    lines = synth.pair() + ["ALL,t1=20.0,t2=2", synth.ctrl_line(fan=1)] + synth.pair()
    t = table(lines)
    assert len(t.rows) == 3
    assert t.dropped == 1
    assert t.rows[1]["airT"] is None and t.rows[1]["fan"] == 1
    assert t.rows[0]["fan"] == 0


def test_lost_ctrl_line_does_not_shift_state():
    t = table([synth.all_line()] + synth.pair(fan=1))
    assert t.rows[0]["fan"] is None and t.rows[1]["fan"] == 1


def test_boot_counter_and_events():
    t = table(synth.pair() + synth.boot() + synth.pair())
    assert [r["boot"] for r in t.rows] == [0, 1]
    boots = [e for e in t.events if e["kind"] == "BOOT"]
    assert len(boots) == 1 and boots[0]["after_row"] == 1


def test_mode_and_unknown_events_reference_next_row():
    t = table(synth.pair() + ["MODE,MANUAL,cmd=H0", "CMD,unknown=X", "MODE,AUTO"] + synth.pair())
    kinds = [(e["kind"], e["cmd"], e["after_row"]) for e in t.events]
    assert kinds == [("MODE", "H0", 1), ("CMD_UNKNOWN", "X", 1), ("MODE", None, 1)]
    assert t.events[0]["mode"] == "MANUAL" and t.events[2]["mode"] == "AUTO"
    assert t.events[0]["t_s"] == 0.0  # time of the last row before the event


def test_csv_round_trip_and_golden_header():
    t = table(synth.pair(airT=None, rh=None) + synth.pair(co2=950, fan=1, fanWhy="CO2"))
    buf = io.StringIO()
    write_csv(t.rows, buf)
    lines = buf.getvalue().strip().splitlines()
    assert lines[0] == ("row,boot,t_s,t1,t2,tavg,airT,rh,soil1,soil2,soil,co2,co2warm,"
                        "mode,fan,hum,cool,pump,fanWhy,temp_ctrl")
    assert lines[0].split(",") == ROW_COLUMNS
    assert lines[1] == "0,0,0.0,20.0,20.2,20.1,,,70,72,71,700,0,AUTO,0,0,0,0,-,20.1"
    assert lines[2] == "1,0,5.0,20.0,20.2,20.1,20.1,87.0,70,72,71,950,0,AUTO,1,0,0,0,CO2,20.1"


def test_events_csv():
    t = table(synth.pair() + ["MODE,MANUAL,cmd=F1"] + synth.boot() + synth.pair())
    buf = io.StringIO()
    write_events_csv(t.events, buf)
    lines = buf.getvalue().strip().splitlines()
    assert lines[0] == "kind,t_s,after_row,mode,cmd"
    assert lines[1] == "MODE,0.0,1,MANUAL,F1"
    assert lines[2] == "BOOT,0.0,1,,"
