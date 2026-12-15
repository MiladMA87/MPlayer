import pytest

from mplayer.audio import AudioEngine, State, TrackError


@pytest.fixture
def engine():
    eng = AudioEngine()
    yield eng
    eng.shutdown()


def test_starts_idle(engine):
    assert engine.state is State.IDLE
    assert engine.path is None
    assert not engine.seekable
    assert engine.position == 0.0


def test_load_moves_to_stopped_with_duration(engine, make_wav):
    path = make_wav(seconds=3.0)
    engine.load(path)
    assert engine.state is State.STOPPED
    assert engine.path == path
    assert abs(engine.duration - 3.0) < 0.05
    assert engine.seekable


def test_load_bad_file_raises_and_stays_idle(engine, tmp_path):
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"definitely not a wav file")
    with pytest.raises(TrackError):
        engine.load(bad)
    assert engine.state is State.IDLE


def test_play_pause_toggle_stop(engine, make_wav):
    engine.load(make_wav(seconds=5.0))

    engine.play()
    assert engine.state is State.PLAYING

    engine.pause()
    assert engine.state is State.PAUSED

    engine.toggle()
    assert engine.state is State.PLAYING

    engine.stop()
    assert engine.state is State.STOPPED
    assert engine.position == 0.0


def test_seek_while_stopped_positions_without_playing(engine, make_wav):
    engine.load(make_wav(seconds=10.0))
    assert engine.seek(4.0) is True
    assert engine.state is State.PAUSED
    assert engine.position == pytest.approx(4.0)

    engine.play()
    assert engine.state is State.PLAYING
    assert engine.position >= 4.0


def test_seek_is_clamped_before_the_end(engine, make_wav):
    engine.load(make_wav(seconds=10.0))
    engine.seek(999)
    assert engine.position == pytest.approx(10.0 - engine.END_MARGIN)
    engine.seek(-5)
    assert engine.position == 0.0


def test_seek_ignored_when_idle(engine):
    assert engine.seek(3.0) is False


def test_volume_is_clamped_and_survives_track_changes(engine, make_wav):
    engine.set_volume(5)
    assert engine.volume == 1.0
    engine.set_volume(-1)
    assert engine.volume == 0.0

    engine.set_volume(0.4)
    engine.load(make_wav("a.wav"))
    engine.load(make_wav("b.wav"))
    assert engine.volume == 0.4


def test_track_end_is_reported_exactly_once(engine, make_wav):
    import time

    engine.load(make_wav(seconds=0.3))
    engine.play()

    deadline = time.monotonic() + 5
    ended = [engine.poll()]
    while not ended[-1] and time.monotonic() < deadline:
        time.sleep(0.05)
        ended.append(engine.poll())

    assert ended[-1] is True
    assert engine.state is State.STOPPED
    assert engine.poll() is False            # edge, not level
