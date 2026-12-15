"""Launcher: run this file directly to start MPLAYER.

    python run.py          (or just double-click it)

No installation of the package is needed, only the libraries from
requirements.txt (pygame, mutagen).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))


def _run():
    try:
        from mplayer.app import main
    except ModuleNotFoundError as exc:
        print(f"Missing library: {exc.name}")
        print("Install the requirements first:")
        print("    pip install -r requirements.txt")
        input("\nPress Enter to close...")
        sys.exit(1)
    main()


if __name__ == "__main__":
    _run()
