from mplayer.audio.probe import probe_duration


def test_wav_duration(make_wav):
    path = make_wav(seconds=2.0)
    assert abs(probe_duration(path) - 2.0) < 0.05


def test_midi_is_unmeasurable(tmp_path):
    path = tmp_path / "song.mid"
    path.write_bytes(b"MThd")
    assert probe_duration(path) == 0.0


def test_garbage_file_returns_zero(tmp_path):
    path = tmp_path / "broken.mp3"
    path.write_bytes(b"not audio at all")
    assert probe_duration(path) == 0.0
