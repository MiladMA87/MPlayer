import random

from mplayer.config import MODE_NEXT, MODE_RANDOM, MODE_REPEAT, MODE_STOP
from mplayer.playback import next_after_end


def test_empty_playlist_stops():
    for mode in (MODE_REPEAT, MODE_NEXT, MODE_RANDOM, MODE_STOP):
        assert next_after_end(0, 0, mode) is None


def test_repeat_keeps_index():
    assert next_after_end(2, 5, MODE_REPEAT) == 2


def test_repeat_with_invalid_index_starts_at_zero():
    assert next_after_end(-1, 5, MODE_REPEAT) == 0
    assert next_after_end(9, 5, MODE_REPEAT) == 0


def test_next_wraps_around():
    assert next_after_end(0, 3, MODE_NEXT) == 1
    assert next_after_end(2, 3, MODE_NEXT) == 0


def test_random_never_repeats_current_track():
    rng = random.Random(1234)
    for _ in range(200):
        assert next_after_end(1, 4, MODE_RANDOM, rng=rng) != 1


def test_random_single_track():
    assert next_after_end(0, 1, MODE_RANDOM) == 0


def test_stop_mode_returns_none():
    assert next_after_end(0, 3, MODE_STOP) is None
