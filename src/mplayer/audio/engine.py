"""The playback engine: one state machine on top of pygame.mixer.music."""

import enum
import time
from pathlib import Path

import pygame

from ..config import NO_SEEK
from .probe import probe_duration


class TrackError(Exception):
    """A track could not be loaded or started."""


class State(enum.Enum):
    IDLE = "idle"          # nothing loaded
    STOPPED = "stopped"    # loaded, sitting at 0:00
    PLAYING = "playing"
    PAUSED = "paused"      # also: "positioned by a seek, will start on play()"


class AudioEngine:
    """Playback core.

    The engine owns ONE state machine (`state`) and is the only place that talks
    to pygame.mixer.music. Rules that keep it bug-free:

      * Every transition sets all related fields together (no scattered flags).
      * The track end is an *edge*: poll() flips PLAYING -> STOPPED and returns
        True exactly once, so no 'already handled' flag exists that could go stale.
      * Position = offset + mixer.get_pos(), re-anchored on every start/resume, so
        it follows the real audio clock instead of a wall clock or pygame ticks.
      * Seeking while paused/stopped only records the target; the stream is
        started at that point on play(), so there is no audible blip.
    """

    START_GRACE = 0.35   # ignore get_busy() right after a start/resume command
    END_MARGIN = 0.5     # never seek closer than this to the end

    def __init__(self):
        if not pygame.mixer.get_init():
            pygame.mixer.init()          # may raise pygame.error - caller handles it

        self.state = State.IDLE
        self.path = None
        self.duration = 0.0              # 0.0 means "unknown"
        self.seek_supported = False
        self.volume = 1.0                # slider level 0.0 .. 1.0 (survives track changes)

        self._offset = 0.0               # track position that get_pos()==0 corresponds to
        self._frozen = 0.0               # position while PAUSED / STOPPED
        self._last = 0.0                 # last good position while PLAYING
        self._dirty = False              # PAUSED but stream not yet positioned
        self._pg_paused = False          # we called music.pause() and have not undone it
        self._started = 0.0              # monotonic time of last start/resume
        self._durations = {}
        self._apply_volume()

    # ---------- info ----------

    @property
    def seekable(self):
        return (
            self.state is not State.IDLE
            and self.seek_supported
            and self.duration > 0
        )

    @property
    def position(self):
        if self.state is State.PLAYING:
            ms = pygame.mixer.music.get_pos()
            if ms >= 0:
                self._last = self._offset + ms / 1000.0
            pos = self._last
        elif self.state is State.PAUSED:
            pos = self._frozen
        else:
            pos = 0.0
        if self.duration > 0:
            pos = min(pos, self.duration)
        return max(0.0, pos)

    # ---------- volume ----------

    def set_volume(self, level):
        """level: 0.0 (silent) .. 1.0 (full). Applies to the current and all later tracks."""
        self.volume = min(1.0, max(0.0, float(level)))
        self._apply_volume()

    def _apply_volume(self):
        # Squared so the slider feels even: loudness is perceived roughly
        # logarithmically, a linear gain would make everything past 30% sound alike.
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(self.volume ** 2)

    # ---------- loading ----------

    def load(self, path):
        """Load a track (stopped, at 0:00). On failure the engine is left IDLE."""
        path = Path(path)
        self.unload()
        try:
            pygame.mixer.music.load(str(path))
        except (pygame.error, OSError) as exc:
            raise TrackError(f"{path.name}: {exc}") from exc

        try:
            info = path.stat()
            key = (str(path), info.st_mtime_ns, info.st_size)
        except OSError:
            key = (str(path), 0, 0)
        if key not in self._durations:
            self._durations[key] = probe_duration(path)

        self.path = path
        self.duration = self._durations[key]
        self.seek_supported = path.suffix.lower() not in NO_SEEK
        self.state = State.STOPPED
        self._apply_volume()

    def unload(self):
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            if hasattr(pygame.mixer.music, "unload"):   # releases the file handle
                pygame.mixer.music.unload()
        self.state = State.IDLE
        self.path = None
        self.duration = 0.0
        self.seek_supported = False
        self._reset_position()

    def _reset_position(self):
        self._offset = self._frozen = self._last = 0.0
        self._dirty = False

    # ---------- transport ----------

    def play(self):
        if self.state in (State.IDLE, State.PLAYING):
            return
        if self.state is State.STOPPED:
            self._start_at(0.0)
        elif self._dirty:
            self._start_at(self._frozen)
        else:
            self._resume()

    def pause(self):
        if self.state is not State.PLAYING:
            return
        self._frozen = self.position
        pygame.mixer.music.pause()
        self._pg_paused = True
        self.state = State.PAUSED

    def toggle(self):
        if self.state is State.PLAYING:
            self.pause()
        else:
            self.play()

    def stop(self):
        if self.state is State.IDLE:
            return
        pygame.mixer.music.stop()
        self.state = State.STOPPED
        self._reset_position()

    def seek(self, seconds):
        """Move to `seconds`. Returns True if the position was applied exactly."""
        if not self.seekable:
            return False
        limit = max(0.0, self.duration - self.END_MARGIN)
        target = min(max(0.0, float(seconds)), limit)

        if self.state is State.PLAYING:
            return self._start_at(target)

        # PAUSED or STOPPED: remember the target, start there on play().
        self._frozen = target
        self._dirty = True
        self.state = State.PAUSED
        return True

    def poll(self):
        """Call regularly. Returns True ONCE when the current track has finished."""
        if self.state is not State.PLAYING or not pygame.mixer.get_init():
            return False
        if time.monotonic() - self._started < self.START_GRACE:
            return False
        if pygame.mixer.music.get_busy():
            return False
        self.state = State.STOPPED
        self._reset_position()
        return True

    def shutdown(self):
        try:
            self.unload()
            pygame.mixer.quit()
        except pygame.error:
            pass

    # ---------- internals ----------

    def _start_at(self, pos):
        exact = True
        try:
            if pos > 0:
                pygame.mixer.music.play(start=pos)
            else:
                pygame.mixer.music.play()
        except (pygame.error, TypeError):
            # This format/backend cannot start mid-stream: restart from 0:00 and
            # remember that seeking does not work for this track.
            exact = False
            self.seek_supported = False
            pos = 0.0
            try:
                pygame.mixer.music.play()
            except pygame.error as exc:
                name = self.path.name if self.path else "track"
                self.unload()
                raise TrackError(f"{name}: {exc}") from exc

        if self._pg_paused:              # make sure a stale pause flag cannot mute us
            pygame.mixer.music.unpause()
            self._pg_paused = False

        self._apply_volume()
        self._offset = self._last = self._frozen = pos
        self._dirty = False
        self.state = State.PLAYING
        self._started = time.monotonic()
        return exact

    def _resume(self):
        pygame.mixer.music.unpause()
        self._pg_paused = False
        ms = pygame.mixer.music.get_pos()
        # Re-anchor so the position continues from where we paused, whether or not
        # this pygame build counted the paused time in get_pos().
        self._offset = self._frozen - (ms / 1000.0 if ms >= 0 else 0.0)
        self._last = self._frozen
        self._apply_volume()
        self.state = State.PLAYING
        self._started = time.monotonic()
