"""Application entry point."""

import tkinter as tk
from tkinter import messagebox

import pygame

from .audio import AudioEngine
from .ui import MPlayer


def main():
    root = tk.Tk()
    root.withdraw()

    try:
        engine = AudioEngine()
    except pygame.error as exc:
        messagebox.showerror("Audio initialization error", str(exc))
        root.destroy()
        return

    MPlayer(root, engine)
    root.deiconify()
    root.mainloop()
