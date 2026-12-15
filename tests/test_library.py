from mplayer.library import natural_key, scan_folder


def test_natural_sort_orders_numbers_numerically():
    names = ["track 10.mp3", "track 2.mp3", "track 1.mp3"]
    assert sorted(names, key=natural_key) == ["track 1.mp3", "track 2.mp3", "track 10.mp3"]


def test_natural_sort_is_case_insensitive():
    names = ["b.mp3", "A.mp3", "c.mp3"]
    assert sorted(names, key=natural_key) == ["A.mp3", "b.mp3", "c.mp3"]


def test_scan_folder_filters_and_sorts(tmp_path):
    for name in ("10 song.mp3", "2 song.WAV", "notes.txt", "cover.jpg", "1 song.flac"):
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "sub.mp3").mkdir()          # a directory named like a track

    found = [p.name for p in scan_folder(tmp_path)]
    assert found == ["1 song.flac", "2 song.WAV", "10 song.mp3"]


def test_scan_folder_missing_raises_oserror(tmp_path):
    import pytest

    with pytest.raises(OSError):
        scan_folder(tmp_path / "does-not-exist")
