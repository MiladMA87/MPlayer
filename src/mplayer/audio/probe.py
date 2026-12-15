"""Track-length detection."""

import wave
from pathlib import Path

import pygame

from ..config import DECODE_FALLBACK_MAX_BYTES, NO_SEEK


def probe_duration(path):
    """Track length in seconds, or 0.0 when it cannot be determined."""
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix in NO_SEEK:
        return 0.0

    try:
        import mutagen
        audio = mutagen.File(str(path))
        length = float(getattr(getattr(audio, "info", None), "length", 0) or 0)
        if length > 0:
            return length
    except Exception:
        pass

    if suffix == ".wav":
        try:
            with wave.open(str(path), "rb") as wav:
                rate = wav.getframerate()
                if rate > 0:
                    return wav.getnframes() / float(rate)
        except (wave.Error, EOFError, OSError):
            pass

    try:
        if path.stat().st_size <= DECODE_FALLBACK_MAX_BYTES:
            return float(pygame.mixer.Sound(str(path)).get_length())
    except (pygame.error, OSError, MemoryError):
        pass

    return 0.0
