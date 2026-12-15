"""Music-folder scanning and natural sorting."""

import re

from .config import SUPPORTED

_DIGITS = re.compile(r"(\d+)")


def natural_key(name):
    """Sort key so that 'track 2' comes before 'track 10'."""
    parts = _DIGITS.split(name.lower())
    # re.split with one capture group alternates: text, digits, text, digits, ...
    return [int(p) if i % 2 else p for i, p in enumerate(parts)]


def scan_folder(folder):
    """Supported audio files in `folder`, naturally sorted. Raises OSError."""
    files = [
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED
    ]
    return sorted(files, key=lambda p: natural_key(p.name))
