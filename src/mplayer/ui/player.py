"""Main player window: wires the audio engine to the widgets."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from ..audio import State, TrackError
from ..config import MODE_NEXT, MODES
from ..library import scan_folder
from ..playback import next_after_end
from ..utils import ellipsize, format_time, shorten_left
from .theme import (
    ACCENT,
    ACCENT_HOVER,
    BG,
    GREEN,
    MUTED,
    SURFACE,
    SURFACE_2,
    SURFACE_3,
    TEXT,
    WARN,
)
from .widgets import RoundButton, SeekBar


class MPlayer:

    def __init__(self, root, engine):
        self.root = root
        self.engine = engine

        self.root.title("MPLAYER")
        self.root.geometry("440x380")
        self.root.minsize(440, 380)
        self.root.configure(bg=BG)

        self.folder = None
        self.tracks = []
        self.index = -1
        self.failed = set()
        self.expanded = False

        self.track_rows = []
        self.playback_mode = tk.StringVar(value=MODE_NEXT)

        self._idle_title = "Nothing playing"
        self._idle_status = ("READY", GREEN)
        self._finished = False
        self._flash_id = None
        self._tick_id = None
        self._highlight_key = None

        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.sync_ui()
        self._tick()

    # ===================== UI =====================

    def build_ui(self):

        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(fill="both", expand=True, padx=16, pady=13)

        # HEADER

        header = tk.Frame(self.main, bg=BG)
        header.pack(fill="x", pady=(0, 11))

        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")

        tk.Label(
            brand, text="MPLAYER", bg=BG, fg=TEXT,
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")

        tk.Label(
            brand, text="MUSIC PLAYER", bg=BG, fg=ACCENT,
            font=("Segoe UI", 7, "bold"),
        ).pack(anchor="w")

        self.expand_btn = RoundButton(
            header, "☷ Library", self.toggle_library, width=100, height=34
        )
        self.expand_btn.pack(side="right", padx=(7, 0))

        self.folder_btn = RoundButton(
            header, "＋ Folder", self.choose_folder, width=91, height=34
        )
        self.folder_btn.pack(side="right")

        self.refresh_btn = RoundButton(
            header, "⟳", self.refresh_folder, width=38, height=34,
            font=("Segoe UI", 13, "bold"),
        )
        self.refresh_btn.pack(side="right", padx=(0, 7))

        # PLAYER CARD

        self.card = tk.Frame(
            self.main, bg=SURFACE,
            highlightthickness=1, highlightbackground="#26334c",
        )
        self.card.pack(fill="x")

        self.track_name = tk.Label(
            self.card, text="Nothing playing", bg=SURFACE, fg=TEXT,
            font=("Segoe UI", 12, "bold"),
        )
        self.track_name.pack(fill="x", padx=18, pady=(16, 2))

        self.folder_name = tk.Label(
            self.card, text="Choose a folder to load your music",
            bg=SURFACE, fg=MUTED, font=("Segoe UI", 8),
        )
        self.folder_name.pack(fill="x", padx=18, pady=(0, 13))

        # TIMELINE

        time_row = tk.Frame(self.card, bg=SURFACE)
        time_row.pack(fill="x", padx=18)

        self.current_label = tk.Label(time_row, text="0:00", bg=SURFACE, fg=MUTED)
        self.current_label.pack(side="left")

        self.total_label = tk.Label(time_row, text="0:00", bg=SURFACE, fg=MUTED)
        self.total_label.pack(side="right")

        self.seekbar = SeekBar(
            self.card,
            on_drag=self._seek_dragging,
            on_commit=self._seek_commit,
        )
        self.seekbar.pack(fill="x", padx=12, pady=(0, 8))

        # CONTROLS

        controls = tk.Frame(self.card, bg=SURFACE)
        controls.pack(pady=(2, 9))

        RoundButton(
            controls, "⏮", self.previous, width=39, height=37
        ).pack(side="left", padx=3)

        RoundButton(
            controls, "-15", lambda: self.skip(-15), width=43, height=37
        ).pack(side="left", padx=3)

        self.play_btn = RoundButton(
            controls, "▶", self.toggle_play,
            width=53, height=43,
            bg=ACCENT, hover=ACCENT_HOVER, fg="#101326",
            font=("Segoe UI", 13, "bold"), radius=18,
        )
        self.play_btn.pack(side="left", padx=5)

        RoundButton(
            controls, "■", self.stop, width=39, height=37,
            bg="#3b2b48", hover="#563954",
        ).pack(side="left", padx=3)

        RoundButton(
            controls, "+15", lambda: self.skip(15), width=43, height=37
        ).pack(side="left", padx=3)

        RoundButton(
            controls, "⏭", self.next, width=39, height=37
        ).pack(side="left", padx=3)

        # VOLUME

        vol_row = tk.Frame(self.card, bg=SURFACE)
        vol_row.pack(fill="x", padx=18, pady=(0, 6))

        tk.Label(
            vol_row, text="VOLUME", bg=SURFACE, fg=MUTED,
            font=("Segoe UI", 7, "bold"),
        ).pack(side="left")

        self.volume_label = tk.Label(
            vol_row, text="100%", width=5, anchor="e",
            bg=SURFACE, fg=MUTED, font=("Segoe UI", 8),
        )
        self.volume_label.pack(side="right")

        self.volume_bar = SeekBar(
            vol_row,
            on_drag=self._set_volume,
            on_commit=self._set_volume,
        )
        self.volume_bar.pack(side="right", fill="x", expand=True, padx=(10, 4))
        self.volume_bar.configure_range(1.0, True)
        self.volume_bar.set_value(self.engine.volume)
        self._show_volume()

        self.status = tk.Label(
            self.card, text="READY", bg=SURFACE, fg=GREEN,
            font=("Segoe UI", 7, "bold"),
        )
        self.status.pack(pady=(0, 5))

        mode_row = tk.Frame(self.card, bg=SURFACE)
        mode_row.pack(fill="x", padx=18, pady=(0, 11))

        tk.Label(
            mode_row, text="AFTER THIS TRACK", bg=SURFACE, fg=MUTED,
            font=("Segoe UI", 7, "bold"),
        ).pack(side="left")

        self.mode_menu = tk.OptionMenu(mode_row, self.playback_mode, *MODES)
        self.mode_menu.config(
            bg=SURFACE_2, fg=TEXT,
            activebackground=SURFACE_3, activeforeground=TEXT,
            highlightthickness=0, bd=0, relief="flat",
            font=("Segoe UI", 8), padx=7, pady=2,
        )
        self.mode_menu["menu"].config(
            bg=SURFACE_2, fg=TEXT,
            activebackground=ACCENT, activeforeground="#101326",
            bd=0, font=("Segoe UI", 8),
        )
        self.mode_menu.pack(side="right")

        # LIBRARY PANEL

        self.library_panel = tk.Frame(
            self.main, bg=SURFACE,
            highlightthickness=1, highlightbackground="#26334c",
        )

        lib_header = tk.Frame(self.library_panel, bg=SURFACE)
        lib_header.pack(fill="x", padx=13, pady=(10, 6))

        tk.Label(
            lib_header, text="YOUR LIBRARY", bg=SURFACE, fg=TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        self.count_label = tk.Label(
            lib_header, text="0 TRACKS", bg=SURFACE, fg=MUTED
        )
        self.count_label.pack(side="right")

        self.list_canvas = tk.Canvas(
            self.library_panel, bg=SURFACE, highlightthickness=0, height=190
        )

        scrollbar = tk.Scrollbar(
            self.library_panel, orient="vertical",
            command=self.list_canvas.yview,
        )

        self.list_inner = tk.Frame(self.list_canvas, bg=SURFACE)

        self.list_inner.bind(
            "<Configure>",
            lambda _e: self.list_canvas.configure(
                scrollregion=self.list_canvas.bbox("all")
            ),
        )

        self._list_window = self.list_canvas.create_window(
            (0, 0), window=self.list_inner, anchor="nw"
        )

        # Keep the inner frame as wide as the canvas so rows fill the panel.
        self.list_canvas.bind(
            "<Configure>",
            lambda e: self.list_canvas.itemconfigure(
                self._list_window, width=e.width
            ),
        )

        self.list_canvas.configure(yscrollcommand=scrollbar.set)

        self.list_canvas.pack(
            side="left", fill="both", expand=True, padx=(10, 0), pady=(0, 10)
        )
        scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=(0, 10))

        # Wheel events work while the pointer is anywhere inside the library.
        self._scroll_tag = "MPlayerLibraryScroll"
        self.root.bind_class(self._scroll_tag, "<MouseWheel>", self._on_mousewheel)
        self.root.bind_class(self._scroll_tag, "<Button-4>", self._on_mousewheel)
        self.root.bind_class(self._scroll_tag, "<Button-5>", self._on_mousewheel)

        for widget in (
            self.library_panel, lib_header, self.list_canvas,
            self.list_inner, scrollbar,
        ):
            self._add_scroll_tag(widget)

    def _add_scroll_tag(self, widget):
        tags = list(widget.bindtags())
        if self._scroll_tag not in tags:
            tags.insert(0, self._scroll_tag)
            widget.bindtags(tuple(tags))

    def _on_mousewheel(self, event):
        if getattr(event, "num", None) == 4:
            direction = -1
        elif getattr(event, "num", None) == 5:
            direction = 1
        else:
            delta = getattr(event, "delta", 0)
            if not delta:
                return "break"
            direction = -1 if delta > 0 else 1

        self.list_canvas.yview_scroll(direction * 3, "units")
        return "break"

    # ===================== UI SYNC =====================

    def sync_ui(self):
        """Redraw everything that depends on engine state. Safe to call anytime."""
        e = self.engine

        # title
        if e.path is not None:
            self.track_name.config(text=ellipsize(e.path.stem, 44))
        else:
            self.track_name.config(text=ellipsize(self._idle_title, 44))

        # play button
        self.play_btn.set_text("Ⅱ" if e.state is State.PLAYING else "▶")

        # status
        total = len(self.tracks)
        where = f"  •  {self.index + 1} / {total}" if 0 <= self.index < total else ""
        if e.state is State.PLAYING:
            self.status.config(text="PLAYING" + where, fg=GREEN)
        elif e.state is State.PAUSED:
            self.status.config(text="PAUSED" + where, fg=WARN)
        elif e.state is State.STOPPED:
            if self._finished:
                self.status.config(text="PLAYBACK FINISHED", fg=MUTED)
            else:
                self.status.config(text="STOPPED" + where, fg=MUTED)
        else:
            text, color = self._idle_status
            self.status.config(text=text, fg=color)

        # timeline
        known = e.duration > 0
        self.total_label.config(
            text=format_time(e.duration) if known
            else ("--:--" if e.state is not State.IDLE else "0:00")
        )
        self.seekbar.configure_range(e.duration, e.seekable)
        self._update_timeline()

        self.highlight_current()

    def _update_timeline(self):
        pos = self.engine.position
        if not self.seekbar.dragging:
            self.seekbar.set_value(pos)
            self.current_label.config(text=format_time(pos))

    def flash(self, text, color=WARN, ms=2500):
        """Show a temporary status message, then restore the normal one."""
        self.status.config(text=text, fg=color)
        if self._flash_id is not None:
            self.root.after_cancel(self._flash_id)
        self._flash_id = self.root.after(ms, self._end_flash)

    def _end_flash(self):
        self._flash_id = None
        self.sync_ui()

    # ===================== LIBRARY =====================

    def toggle_library(self):
        self.expanded = not self.expanded

        if self.expanded:
            self.library_panel.pack(fill="both", expand=True, pady=(10, 0))
            self.expand_btn.set_text("⌃ Hide")
            self.root.geometry("440x625")
            self.root.minsize(440, 485)
        else:
            self.library_panel.pack_forget()
            self.expand_btn.set_text("☷ Library")
            self.root.geometry("440x380")
            self.root.minsize(440, 380)

    def choose_folder(self):
        selected = filedialog.askdirectory(title="Choose your music folder")
        if not selected:
            return

        folder = Path(selected)
        try:
            files = scan_folder(folder)
        except OSError as exc:
            messagebox.showerror(
                "Cannot open folder", f"Could not read this folder:\n{exc}"
            )
            return

        self.engine.unload()
        self.folder = folder
        self.tracks = files
        self.failed.clear()
        self.index = -1
        self._finished = False

        self.folder_name.config(text=shorten_left(str(folder), 54))
        self.refresh_library()

        if not self.tracks:
            self._idle_title = "No supported audio files found"
            self._idle_status = ("EMPTY FOLDER", WARN)
            self.sync_ui()
            return

        self._idle_title = "Nothing playing"
        self._idle_status = ("READY", GREEN)
        self.play_with_skip(0)

    def refresh_folder(self):
        """Re-scan the current folder. Whatever is playing keeps playing."""
        if self.folder is None:
            self.flash("CHOOSE A FOLDER FIRST")
            return

        try:
            files = scan_folder(self.folder)
        except OSError as exc:
            messagebox.showerror(
                "Cannot refresh folder", f"Could not read this folder:\n{exc}"
            )
            return

        current = self.tracks[self.index] if 0 <= self.index < len(self.tracks) else None
        old = set(self.tracks)
        new = set(files)
        added, removed = len(new - old), len(old - new)

        self.tracks = files
        self.index = files.index(current) if current in new else -1
        self.failed.clear()          # give previously unreadable files another chance

        scroll = self.list_canvas.yview()[0]
        self.refresh_library()
        self.root.update_idletasks()
        self.list_canvas.yview_moveto(scroll)

        if self.engine.state is State.IDLE:
            if files:
                self._idle_title = "Nothing playing"
                self._idle_status = ("READY", GREEN)
            else:
                self._idle_title = "No supported audio files found"
                self._idle_status = ("EMPTY FOLDER", WARN)
        self.sync_ui()

        if added or removed:
            self.flash(f"LIBRARY UPDATED  •  +{added} / -{removed}", GREEN)
        else:
            self.flash("NO CHANGES", MUTED)

    def refresh_library(self):
        for child in self.list_inner.winfo_children():
            child.destroy()

        self.track_rows.clear()
        self._highlight_key = None
        self.count_label.config(text=f"{len(self.tracks)} TRACKS")

        if not self.tracks:
            tk.Label(
                self.list_inner, text="Your music will appear here",
                bg=SURFACE, fg=MUTED,
            ).pack(pady=20)
            return

        for i, path in enumerate(self.tracks):
            row = tk.Frame(self.list_inner, bg=SURFACE_2)
            row.pack(fill="x", padx=2, pady=3)

            number = tk.Label(
                row, text=f"{i + 1:02d}", width=4, bg=SURFACE_2, fg=ACCENT
            )
            number.pack(side="left", padx=(7, 0), pady=8)

            name = tk.Label(
                row, text=path.stem, bg=SURFACE_2, fg=TEXT,
                anchor="w", font=("Segoe UI", 8),
            )
            name.pack(side="left", fill="x", expand=True, pady=8)

            marker = tk.Label(row, text="▶", bg=SURFACE_2, fg=GREEN)
            marker.pack(side="right", padx=10)

            self.track_rows.append((row, number, name, marker))

            for widget in (row, number, name, marker):
                self._add_scroll_tag(widget)
                widget.bind("<Button-1>", lambda _e, idx=i: self.play_index(idx))

        self.highlight_current()

    def highlight_current(self):
        key = (self.index, frozenset(self.failed), len(self.track_rows))
        if key == self._highlight_key:
            return
        self._highlight_key = key

        for i, (row, number, name, marker) in enumerate(self.track_rows):
            is_current = i == self.index
            is_failed = i in self.failed
            color = "#342f5a" if is_current else SURFACE_2

            row.configure(bg=color)
            for widget in (number, name, marker):
                widget.configure(bg=color)

            name.configure(fg=MUTED if is_failed else TEXT)
            if is_failed:
                marker.configure(fg=WARN, text="✕")
            elif is_current:
                marker.configure(fg=GREEN, text="♫")
            else:
                marker.configure(fg=MUTED, text="▶")

    def play_index(self, index):
        self.open_track(index)

    # ===================== TRACK OPENING =====================

    def open_track(self, index, quiet=False):
        """Load + start tracks[index]. Returns True on success.

        On failure the engine is IDLE, the track is marked unplayable, and (unless
        quiet) the user is told once."""
        if not 0 <= index < len(self.tracks):
            return False

        self.index = index
        path = self.tracks[index]
        self._finished = False

        try:
            self.engine.load(path)
            self.engine.play()
        except TrackError as exc:
            self.failed.add(index)
            self._idle_title = path.stem
            self._idle_status = ("CAN'T PLAY THIS FILE", WARN)
            self.sync_ui()
            if not quiet:
                messagebox.showerror(
                    "Playback error", f"Could not play this track:\n{exc}"
                )
            return False

        self.failed.discard(index)
        self._idle_status = ("READY", GREEN)
        self.sync_ui()
        return True

    def play_with_skip(self, start, step=1):
        """Play tracks[start]; if it is unplayable, move on in `step` direction.
        Gives up (without looping forever) after trying every track once."""
        count = len(self.tracks)
        index = start % count if count else 0

        for _ in range(count):
            if self.open_track(index, quiet=True):
                return True
            index = (index + step) % count

        if count:
            self._idle_title = "No playable tracks"
            self._idle_status = ("NO PLAYABLE TRACKS", WARN)
            self.sync_ui()
        return False

    # ===================== TRANSPORT (UI side) =====================

    def toggle_play(self):
        if self.engine.state is State.IDLE:
            if self.tracks:
                self.play_with_skip(max(self.index, 0))
            return

        self._finished = False
        try:
            self.engine.toggle()
        except TrackError as exc:
            self._report_track_error(exc)
            return
        self.sync_ui()

    def stop(self):
        self._finished = False
        self.engine.stop()
        self.sync_ui()

    def next(self):
        if self.tracks:
            self.play_with_skip((self.index + 1) % len(self.tracks), step=1)

    def previous(self):
        if not self.tracks:
            return
        e = self.engine
        if e.state in (State.PLAYING, State.PAUSED) and e.position > 3:
            self.open_track(self.index, quiet=True)      # restart this track
        else:
            self.play_with_skip((self.index - 1) % len(self.tracks), step=-1)

    def skip(self, seconds):
        e = self.engine
        if e.state is State.IDLE:
            return
        if not e.seekable:
            self.flash("SEEK NOT AVAILABLE FOR THIS TRACK")
            return

        target = e.position + seconds
        if seconds > 0 and target >= e.duration - e.END_MARGIN:
            # Skipping past the end is the same as the track ending.
            e.stop()
            self._handle_track_end()
            return
        self._seek(max(0.0, target))

    def _seek(self, seconds):
        try:
            applied = self.engine.seek(seconds)
        except TrackError as exc:
            self._report_track_error(exc)
            return
        self._finished = False
        self.sync_ui()
        if not applied:
            self.flash("SEEK NOT SUPPORTED FOR THIS FORMAT")

    def _set_volume(self, value):
        self.engine.set_volume(value)
        self._show_volume()

    def _show_volume(self):
        self.volume_label.config(text=f"{round(self.engine.volume * 100)}%")

    def _seek_dragging(self, value):
        self.current_label.config(text=format_time(value))

    def _seek_commit(self, value):
        self._seek(value)

    def _report_track_error(self, exc):
        if 0 <= self.index < len(self.tracks):
            self.failed.add(self.index)
        self._idle_status = ("CAN'T PLAY THIS FILE", WARN)
        self.sync_ui()
        messagebox.showerror("Playback error", str(exc))

    # ===================== TICK / TRACK END =====================

    def _handle_track_end(self):
        nxt = next_after_end(self.index, len(self.tracks), self.playback_mode.get())
        if nxt is None:
            self._finished = True
            self.sync_ui()
            return
        self.play_with_skip(nxt)

    def _tick(self):
        try:
            ended = self.engine.poll()
            self._update_timeline()
            if ended:
                self._handle_track_end()
        except Exception:                      # never let the loop die
            import traceback
            traceback.print_exc()
        finally:
            self._tick_id = self.root.after(100, self._tick)

    # ===================== CLOSE =====================

    def close(self):
        if self._tick_id is not None:
            self.root.after_cancel(self._tick_id)
            self._tick_id = None
        if self._flash_id is not None:
            self.root.after_cancel(self._flash_id)
            self._flash_id = None
        self.engine.shutdown()
        self.root.destroy()
