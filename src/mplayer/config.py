"""Behavioural constants (supported formats, playback modes, limits)."""

SUPPORTED = {".mp3", ".wav", ".ogg", ".flac", ".mid"}
NO_SEEK = {".mid", ".midi"}          # pygame cannot seek / measure these reliably

MODE_REPEAT = "Repeat current track"
MODE_NEXT = "Play next track"
MODE_RANDOM = "Play random track"
MODE_STOP = "Stop after this track"
MODES = (MODE_REPEAT, MODE_NEXT, MODE_RANDOM, MODE_STOP)

DECODE_FALLBACK_MAX_BYTES = 20 * 1024 * 1024   # only decode-to-measure small files
