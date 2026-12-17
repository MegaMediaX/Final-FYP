"""JSON status -> ALL/CTRL lines, and back through the 10-data-logging parser (lossless)."""
import pytest

from conftest import ALL_OK, CTRL_OK, make_row
from wifimock.feeds import load_fyplog
from wifimock.serialmap import to_serial_lines
from wifimock.status import build_status, empty_status


def test_known_row_gives_the_firmware_lines():
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=5)
    assert to_serial_lines(st) == [ALL_OK, CTRL_OK]


def test_err_prints_as_ERR():
    st = build_status(make_row(airT=None, rh=None, co2=None), seq=1, age_s=0.0, uptime_s=5)
    all_line = to_serial_lines(st)[0]
    assert "airT=ERR,rh=ERR" in all_line
    assert "co2=ERR" in all_line


def test_no_snapshot_gives_no_lines():
    assert to_serial_lines(empty_status(uptime_s=1)) == []


@pytest.mark.parametrize("kw", [
    {},
    {"airT": None, "rh": None, "temp_ctrl": 19.81},
    {"t1": None, "tavg": 18.25, "mode": "MANUAL", "cool": 1, "fanWhy": "-"},
    {"co2": None, "co2warm": 1, "fanWhy": "RH", "hum": 1, "pump": 1},
    {"soil1": None, "soil2": None, "soil": None, "fanWhy": "CO2+RH"},
])
def test_round_trip_through_fyplog_parser(kw):
    fyplog = load_fyplog()
    row = make_row(**kw)
    st = build_status(row, seq=1, age_s=0.0, uptime_s=5)
    events = list(fyplog.parse.parse_lines(to_serial_lines(st)))
    table = fyplog.table.build_table(events)
    assert table.dropped == 0 and len(table.rows) == 1
    back = table.rows[0]
    for key in ["t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil", "co2", "co2warm",
                "mode", "fan", "hum", "cool", "pump", "fanWhy"]:
        assert back[key] == row[key], key
