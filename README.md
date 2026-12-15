# MPLAYER

A small desktop music player built with **tkinter** and **pygame**.

- Plays `.mp3`, `.wav`, `.ogg`, `.flac`, `.mid`
- Pick a folder, browse it in a library panel, natural sorting (`track 2` before `track 10`)
- Seek bar, ±15 s skip, volume slider
- After-track modes: repeat, next, random, stop

## Requirements

- Python 3.9+
- tkinter (bundled with Python on Windows/macOS; on Debian/Ubuntu: `sudo apt install python3-tk`)

## Quick start

1. Install Python 3.9+ (on Windows tick **"Add Python to PATH"** in the installer).
2. Start the player:
   - **Windows:** double-click `run.bat` (installs the libraries on the first run).
   - **Any system:** `pip install -r requirements.txt`, then `python run.py`.

## Install as a package (optional)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -e .                 # or: pip install -r requirements.txt

mplayer                          # console script
# or
python -m mplayer
```

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

## Project layout

```
src/mplayer/
├── __init__.py        # package metadata, pygame env setup
├── __main__.py        # `python -m mplayer`
├── app.py             # main(): creates the window and the audio engine
├── config.py          # supported formats, playback modes, limits
├── utils.py           # format_time, ellipsize, shorten_left
├── library.py         # folder scanning + natural sort
├── playback.py        # next_after_end(): which track plays next
├── audio/
│   ├── engine.py      # AudioEngine state machine (pygame.mixer.music)
│   └── probe.py       # track duration detection
└── ui/
    ├── theme.py       # colour palette
    ├── widgets.py     # RoundButton, SeekBar
    └── player.py      # MPlayer main window
tests/                 # pytest suite (runs headless)
```

The `audio` package contains no GUI code; the `ui` package is the only place that imports tkinter.
