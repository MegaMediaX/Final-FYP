"""Proposals 05 (noise left in buffer), 06 (NUL / non-ASCII byte), 07 (8+ character line)."""
import pytest

from helpers import feed

PUMP = 23


def raw(b, data: bytes):
    b.fw.serial_write(data)


# ---- 05 noise in the buffer
def test_noise_then_a_a_second_later(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)()
    feed(b, "M\nF1\n" if mode == "on" else "F1\n")
    b.run(500)
    assert b.fw.manual_mode
    raw(b, b"\x01\x02")  # noise, no line end
    b.run(2000)
    feed(b, "A\n")
    b.run(200)
    assert b.fw.manual_mode is (mode == "off")  # off: A is glued to the noise and rejected


def test_noise_and_a_in_same_second_is_rejected_not_misread(mk_on):
    """Documented limit: within 1 s the noise is still in front of A. The line is rejected, nothing breaks."""
    b = mk_on()
    feed(b, "M\n")
    b.run(300)
    raw(b, b"\x01\x02")
    feed(b, "A\n")
    b.run(200)
    assert b.fw.manual_mode is True
    assert "CMD,rejected" in b.lines()
    feed(b, "A\n")  # a clean A afterwards works
    b.run(200)
    assert b.fw.manual_mode is False


def test_slow_typing_within_the_timeout_is_not_dropped(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    feed(b, "M\n")
    b.run(300)
    feed(b, "F")
    b.run(800)  # under 1 s between characters
    feed(b, "1\n")
    b.run(200)
    assert b.pin(19) == 1


# ---- 06 NUL and other bad bytes
def test_a_followed_by_nul_junk(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)()
    feed(b, "M\nF1\n" if mode == "on" else "F1\n")
    b.run(300)
    raw(b, b"A\x00junk\n")
    b.run(200)
    assert b.fw.manual_mode is (mode == "on")  # off: treated as A (mode flips to AUTO)
    if mode == "on":
        assert "CMD,rejected" in b.lines()


@pytest.mark.parametrize("data", [b"F\x001\n", b"\x07\xfe\xff\x80\n", b"A\xff\n", b"P\x0b5\n"])
def test_bad_bytes_never_execute_a_command(data, mk_on):
    b = mk_on()
    feed(b, "M\n")
    b.run(300)
    raw(b, data)
    b.run(300)
    assert "CMD,rejected" in b.lines()
    assert b.pin(19) == 0 and b.pin(PUMP) == 0 and b.fw.manual_mode is True


def test_lowercase_and_crlf_still_accepted(mk_on):
    b = mk_on()
    feed(b, "m\r\nf1\r\n")
    b.run(300)
    assert b.fw.manual_mode and b.pin(19) == 1
    feed(b, "a\r\n")
    b.run(300)
    assert b.fw.manual_mode is False


# ---- 07 over-long lines
def test_eight_char_p_command(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)(dht=(88.0, 22.0))
    b.run(500)
    feed(b, "M\nP0000100\n" if mode == "on" else "P0000100\n")
    b.run(300)
    assert b.pin(PUMP) == (1 if mode == "off" else 0)
    if mode == "on":
        assert "CMD,rejected" in b.lines()


def test_seven_char_line_is_still_accepted(mk_on):
    b = mk_on()
    b.run(500)
    feed(b, "M\nP000010\n")  # exactly 7 chars: valid 10 s pulse (unchanged behaviour)
    b.run(300)
    assert b.pin(PUMP) == 1


def test_long_noise_line_is_rejected_and_next_line_is_clean(mk_on):
    b = mk_on()
    feed(b, "M\nabcdefghijkl\n")
    b.run(300)
    assert "CMD,rejected" in b.lines()
    feed(b, "F1\n")
    b.run(300)
    assert b.pin(19) == 1


def test_p_range_still_one_to_thirty(mk_on):
    b = mk_on()
    feed(b, "M\nP31\n")
    b.run(200)
    assert "CMD,unknown=P31" in b.lines()
    feed(b, "P30\n")
    b.run(200)
    assert b.pin(PUMP) == 1
