"""Smoke test of the real window. Skipped when no display is available."""

import tkinter as tk

import pytest

from mplayer.audio import AudioEngine, State
from mplayer.ui import MPlayer


@pytest.fixture
def app(make_wav):
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display available (try: xvfb-run pytest)")
    engine = AudioEngine()
    player = MPlayer(root, engine)
    yield player
    player.close()


def test_window_builds_idle(app):
    assert app.engine.state is State.IDLE
    assert app.status.cget("text") == "READY"


def test_loading_a_folder_populates_library_and_plays(app, make_wav, tmp_path, monkeypatch):
    make_wav("b 10.wav", seconds=3)
    make_wav("a 2.wav", seconds=3)
    monkeypatch.setattr(
        "mplayer.ui.player.filedialog.askdirectory", lambda **_: str(tmp_path)
    )

    app.choose_folder()
    app.root.update()

    assert [p.name for p in app.tracks] == ["a 2.wav", "b 10.wav"]
    assert app.engine.state is State.PLAYING
    assert app.index == 0
    assert app.count_label.cget("text") == "2 TRACKS"


def test_next_previous_and_stop(app, make_wav, tmp_path, monkeypatch):
    make_wav("1.wav", seconds=3)
    make_wav("2.wav", seconds=3)
    monkeypatch.setattr(
        "mplayer.ui.player.filedialog.askdirectory", lambda **_: str(tmp_path)
    )
    app.choose_folder()

    app.next()
    assert app.index == 1
    app.next()                          # wraps around
    assert app.index == 0
    app.stop()
    assert app.engine.state is State.STOPPED


def test_toggle_library_resizes_window(app):
    app.toggle_library()
    assert app.expanded is True
    app.toggle_library()
    assert app.expanded is False
