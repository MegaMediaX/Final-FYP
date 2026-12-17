import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "status.schema.json"
EXAMPLES = ROOT / "examples"

ALL_OK = ("ALL,t1=21.38,t2=18.25,tavg=19.81,airT=20.3,rh=58.1,soil1=0,soil2=0,soil=0,"
          "co2=970,co2warm=0")
CTRL_OK = "CTRL,mode=AUTO,fan=1,hum=0,cool=0,pump=0,fanWhy=CO2"
BANNER = "=== FYP sensor board: automatic control ==="


@pytest.fixture(scope="session")
def schema():
    return json.loads(SCHEMA_PATH.read_text())


@pytest.fixture(scope="session")
def validator(schema):
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def make_row(**kw):
    """A row dict in the 10-data-logging table format."""
    row = {"row": 0, "boot": 1, "t_s": 0.0, "t1": 21.38, "t2": 18.25, "tavg": 19.81,
           "airT": 20.3, "rh": 58.1, "soil1": 0, "soil2": 0, "soil": 0, "co2": 970,
           "co2warm": 0, "mode": "AUTO", "fan": 1, "hum": 0, "cool": 0, "pump": 0,
           "fanWhy": "CO2", "temp_ctrl": 20.3}
    row.update(kw)
    return row
