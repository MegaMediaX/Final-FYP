"""Data feeds for the mock: replay of a saved serial log, and synthetic data."""
import pytest

from conftest import ALL_OK, BANNER, CTRL_OK
from wifimock import feeds
from wifimock.feeds import ReplayFeed, SyntheticFeed, load_fyplog
from wifimock.status import STALE_AFTER_S

LEGACY_ALL = "ALL,t1=14.00,t2=14.10,air=14.9,rh=60.0,soil1=11,soil2=0,co2=500"
LEGACY_CTRL = "CTRL,mode=AUTO,fan=0,hum=1,cool=0,pump=0"


def log_lines():
    return ["boot noise", BANNER, ALL_OK, CTRL_OK,
            ALL_OK.replace("co2=970", "co2=980"), CTRL_OK,
            BANNER, ALL_OK.replace("airT=20.3,rh=58.1", "airT=ERR,rh=ERR"),
            CTRL_OK.replace("AUTO", "MANUAL")]


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


def test_load_fyplog_imports_parser():
    fyplog = load_fyplog()
    assert hasattr(fyplog.parse, "parse_lines")


def test_load_fyplog_missing_path_raises(tmp_path):
    with pytest.raises(ImportError):
        load_fyplog(tmp_path / "nope")


def test_replay_needs_rows():
    with pytest.raises(ValueError):
        ReplayFeed.from_lines(["noise only", LEGACY_ALL, LEGACY_CTRL])


def test_replay_skips_legacy_rows_and_counts_them():
    feed = ReplayFeed.from_lines([LEGACY_ALL, LEGACY_CTRL, ALL_OK, CTRL_OK])
    assert len(feed.rows) == 1
    assert feed.skipped == 1


def test_replay_steps_through_rows_by_time(validator):
    clock = Clock()
    feed = ReplayFeed.from_lines(log_lines(), speed=1.0, clock=clock)
    first = feed.status()
    validator.validate(first)
    assert first["source"] == "mock-replay"
    assert first["sample"]["seq"] == 1
    assert first["sensors"]["co2"] == 970
    assert first["device"]["boot_count"] == 1
    clock.t += 5.0
    second = feed.status()
    assert second["sample"]["seq"] == 2 and second["sensors"]["co2"] == 980
    assert second["device"]["uptime_s"] == 10


def test_replay_new_boot_resets_seq_and_uptime(validator):
    clock = Clock()
    feed = ReplayFeed.from_lines(log_lines(), speed=1.0, clock=clock)
    clock.t += 10.0
    st = feed.status()
    validator.validate(st)
    assert st["device"]["boot_count"] == 2
    assert st["sample"]["seq"] == 1
    assert st["device"]["uptime_s"] == 5
    assert st["control"]["mode"] == "MANUAL"
    assert st["sensor_err"] == ["airT", "rh"]


def test_replay_speed_factor():
    clock = Clock()
    feed = ReplayFeed.from_lines(log_lines(), speed=5.0, clock=clock)
    clock.t += 1.0
    assert feed.status()["sensors"]["co2"] == 980


def test_replay_end_of_log_goes_stale():
    clock = Clock()
    feed = ReplayFeed.from_lines(log_lines(), speed=1.0, clock=clock)
    clock.t += 10.0
    assert feed.status()["sample"]["stale"] is False
    clock.t += STALE_AFTER_S + 1.0
    st = feed.status()
    assert st["sample"]["stale"] is True
    assert st["sample"]["age_s"] == pytest.approx(STALE_AFTER_S + 1.0)
    assert st["alerts"][0]["code"] == "STALE"


def test_replay_loop_option_wraps_around():
    clock = Clock()
    feed = ReplayFeed.from_lines(log_lines(), speed=1.0, clock=clock, loop=True)
    clock.t += 15.0
    st = feed.status()
    assert st["sample"]["stale"] is False
    assert st["sensors"]["co2"] == 970


def test_replay_rejects_bad_speed():
    with pytest.raises(ValueError):
        ReplayFeed.from_lines(log_lines(), speed=0)


def test_replay_from_file(tmp_path):
    path = tmp_path / "cap.log"
    path.write_text("\n".join(log_lines()) + "\n")
    feed = ReplayFeed.from_file(path, clock=Clock())
    assert len(feed.rows) == 3


def test_replay_of_10_data_logging_sample_is_schema_valid(validator):
    sample = feeds.FYPLOG_SRC.parent / "sample" / "session_demo.log"
    if not sample.exists():
        pytest.skip("10-data-logging sample not present")
    clock = Clock()
    feed = ReplayFeed.from_file(sample, speed=50.0, clock=clock)
    for _ in range(40):
        validator.validate(feed.status())
        clock.t += 3.0


def test_synthetic_is_deterministic_and_valid(validator):
    a = SyntheticFeed(seed=3, clock=Clock())
    b = SyntheticFeed(seed=3, clock=Clock())
    assert a.status() == b.status()
    clock = Clock()
    feed = SyntheticFeed(seed=1, clock=clock)
    seen_modes, seen_err, seen_fan = set(), False, False
    for _ in range(200):
        st = feed.status()
        validator.validate(st)
        assert st["source"] == "mock-synthetic"
        seen_modes.add(st["control"]["mode"])
        seen_err = seen_err or bool(st["sensor_err"])
        seen_fan = seen_fan or st["control"]["fan"]
        clock.t += 5.0
    assert seen_modes == {"AUTO", "MANUAL"}
    assert seen_err and seen_fan


def test_synthetic_age_within_cycle():
    clock = Clock()
    feed = SyntheticFeed(clock=clock)
    clock.t += 7.0
    st = feed.status()
    assert st["sample"]["seq"] == 2
    assert st["sample"]["age_s"] == pytest.approx(2.0)
