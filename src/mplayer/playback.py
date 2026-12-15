"""Playback-mode logic: which track comes next."""

import random

from .config import MODE_NEXT, MODE_RANDOM, MODE_REPEAT


def next_after_end(index, count, mode, rng=random):
    """Which track index should play after a track ends on its own?
    Returns None when playback should simply stop."""
    if count <= 0:
        return None
    if mode == MODE_REPEAT:
        return index if 0 <= index < count else 0
    if mode == MODE_NEXT:
        return (index + 1) % count
    if mode == MODE_RANDOM:
        if count == 1:
            return 0
        return rng.choice([i for i in range(count) if i != index])
    return None  # MODE_STOP
