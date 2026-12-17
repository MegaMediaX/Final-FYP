import pytest

from control_sim import Board, Environment


def feed(board, text: str) -> None:
    board.fw.serial_write(text.encode("latin-1"))


@pytest.fixture
def hot_env():
    """DHT22 and both DS18B20 read 26 C, RH comfortable, soil wet, CO2 low."""
    return Environment(dht=(88.0, 26.0), ds_temps=[26.0, 26.0], soil_raw=(2000, 2000), co2=600)


@pytest.fixture
def mild_env():
    return Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000), co2=600)


@pytest.fixture
def board(mild_env):
    return Board(mild_env)
