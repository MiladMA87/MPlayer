"""Small pure helpers for formatting time and text."""

def format_time(seconds):
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def shorten_left(text, limit):
    """Keep the END of a long path: '…/Music/Rock'."""
    return text if len(text) <= limit else "…" + text[-(limit - 1):]


def ellipsize(text, limit):
    """Keep the START of a long title: 'Some very long tit…'."""
    return text if len(text) <= limit else text[:limit - 1] + "…"
