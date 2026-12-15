from mplayer.utils import ellipsize, format_time, shorten_left


def test_format_time_minutes_and_seconds():
    assert format_time(0) == "0:00"
    assert format_time(5) == "0:05"
    assert format_time(65) == "1:05"
    assert format_time(599.9) == "9:59"


def test_format_time_hours():
    assert format_time(3600) == "1:00:00"
    assert format_time(3725) == "1:02:05"


def test_format_time_clamps_negative():
    assert format_time(-12) == "0:00"


def test_ellipsize_keeps_start():
    assert ellipsize("short", 10) == "short"
    assert ellipsize("a very long title", 8) == "a very …"
    assert len(ellipsize("a very long title", 8)) == 8


def test_shorten_left_keeps_end():
    assert shorten_left("/a/b", 10) == "/a/b"
    assert shorten_left("/home/user/Music/Rock", 10) == "…usic/Rock"
    assert len(shorten_left("/home/user/Music/Rock", 10)) == 10
