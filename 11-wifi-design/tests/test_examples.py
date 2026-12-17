"""Example payloads (examples/*.json) and schema negative cases."""
import copy
import json

import pytest

from conftest import EXAMPLES

FILES = sorted(EXAMPLES.glob("*.json"))
BOARD_BUFFER_BYTES = 1024  # spec.md section 5: static JSON buffer on the board


def load(path):
    return json.loads(path.read_text())


def test_examples_exist():
    names = {p.stem for p in FILES}
    assert {"01-normal-auto", "02-manual-after-h0-dht-and-ds-err", "03-co2-err-fans-on-rh",
            "04-boot-co2-warmup", "05-stale", "06-no-snapshot-yet",
            "07-pump-blocked-after-panic"} <= names


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_example_is_valid(path, validator):
    validator.validate(load(path))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_example_fits_board_buffer(path):
    compact = json.dumps(load(path), separators=(",", ":"))
    assert len(compact.encode()) < BOARD_BUFFER_BYTES


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_examples_match_generator(path):
    from wifimock.examples import build_examples
    assert build_examples()[path.stem] == load(path)


def mutate(doc, dotted, value):
    out = copy.deepcopy(doc)
    *parents, last = dotted.split(".")
    node = out
    for p in parents:
        node = node[p]
    if value is KeyError:
        del node[last]
    else:
        node[last] = value
    return out


@pytest.mark.parametrize("dotted,value", [
    ("schema", "fyp-sensor-status/2"),
    ("control.mode", "OFF"),
    ("control.fan", 1),
    ("sensors.rh", 101),
    ("sensors.co2", "ERR"),
    ("sample.stale", KeyError),
    ("sensors.extra", 1),
    ("net.mode", "ETH"),
    ("alerts", [{"code": "PUMP_NOW", "level": "warn"}]),
    ("sensor_err", ["fan"]),
    ("control.pump_blocked", "yes"),
    ("control.pump_blocked", KeyError),
])
def test_schema_rejects_bad_payloads(dotted, value, validator):
    good = load(EXAMPLES / "01-normal-auto.json")
    with pytest.raises(Exception):
        validator.validate(mutate(good, dotted, value))


def test_nan_literal_is_not_valid_in_examples():
    for path in FILES:
        json.loads(path.read_text(), parse_constant=lambda c: pytest.fail(f"{c} in {path}"))
