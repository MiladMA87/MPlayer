import os

# Run pygame without a sound card or a display.
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import struct
import wave

import pytest


@pytest.fixture
def make_wav(tmp_path):
    """Factory: write a silent mono 16-bit WAV of the given length."""

    def _make(name="tone.wav", seconds=2.0, rate=22050):
        path = tmp_path / name
        frames = int(seconds * rate)
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(struct.pack("<h", 0) * frames)
        return path

    return _make
