"""Custom canvas-based widgets: rounded buttons and the seek/volume slider."""

import tkinter as tk

from .theme import ACCENT, ACCENT_HOVER, SURFACE_2, SURFACE_3, TEXT


def rounded_rect(canvas, x1, y1, x2, y2, radius=18, **kwargs):
    radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)


class RoundButton(tk.Canvas):

    def __init__(
        self, parent, text, command,
        width=48, height=38,
        bg=SURFACE_2, hover=SURFACE_3, fg=TEXT,
        font=("Segoe UI", 10, "bold"),
        radius=14,
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent.cget("bg"),
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.command = command
        self.text = text
        self.base = bg
        self.hover = hover
        self.fg = fg
        self.font = font
        self.radius = radius
        self.btn_w = width
        self.btn_h = height
        self._hovering = False

        self.draw()

        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<ButtonRelease-1>", self._release)

    def draw(self):
        self.delete("all")
        rounded_rect(
            self, 1, 1, self.btn_w - 1, self.btn_h - 1, self.radius,
            fill=self.hover if self._hovering else self.base,
            outline="",
        )
        self.create_text(
            self.btn_w / 2, self.btn_h / 2,
            text=self.text, fill=self.fg, font=self.font,
        )

    def set_text(self, text):
        if text != self.text:
            self.text = text
            self.draw()

    def _enter(self, _event):
        self._hovering = True
        self.draw()

    def _leave(self, _event):
        self._hovering = False
        self.draw()

    def _release(self, event):
        inside = 0 <= event.x < self.btn_w and 0 <= event.y < self.btn_h
        if inside and self.command:
            self.command()


class SeekBar(tk.Canvas):
    """Click-to-jump, drag-to-scrub slider. It only reports; it never seeks itself.

    on_drag(value)   - while the pointer moves
    on_commit(value) - once, when the button is released
    """

    PAD = 9

    def __init__(self, parent, on_drag=None, on_commit=None):
        super().__init__(
            parent,
            height=24,
            bg=parent.cget("bg"),
            highlightthickness=0,
            bd=0,
        )
        self.on_drag = on_drag
        self.on_commit = on_commit
        self.maximum = 0.0
        self.value = 0.0
        self.enabled = False
        self.dragging = False

        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)

    def configure_range(self, maximum, enabled):
        self.maximum = max(0.0, float(maximum))
        self.enabled = bool(enabled) and self.maximum > 0
        if not self.enabled:
            self.dragging = False
        super().configure(cursor="hand2" if self.enabled else "arrow")
        self._redraw()

    def set_value(self, value):
        if self.dragging:
            return
        self.value = max(0.0, float(value))
        self._redraw()

    def _value_at(self, x):
        span = max(1, self.winfo_width() - 2 * self.PAD)
        fraction = min(1.0, max(0.0, (x - self.PAD) / span))
        return fraction * self.maximum

    def _press(self, event):
        if not self.enabled:
            return
        self.dragging = True
        self._move(event)

    def _motion(self, event):
        if self.dragging:
            self._move(event)

    def _move(self, event):
        self.value = self._value_at(event.x)
        self._redraw()
        if self.on_drag:
            self.on_drag(self.value)

    def _release(self, event):
        if not self.dragging:
            return
        self.dragging = False
        self.value = self._value_at(event.x)
        self._redraw()
        if self.on_commit:
            self.on_commit(self.value)

    def _redraw(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if width <= 1:
            return
        y = height / 2
        x0, x1 = self.PAD, width - self.PAD

        self.create_line(x0, y, x1, y, width=4, capstyle="round", fill=SURFACE_3)
        if not self.enabled:
            return

        fraction = min(1.0, self.value / self.maximum) if self.maximum else 0.0
        x = x0 + (x1 - x0) * fraction
        if x > x0:
            self.create_line(x0, y, x, y, width=4, capstyle="round", fill=ACCENT)
        r = 7 if self.dragging else 6
        self.create_oval(
            x - r, y - r, x + r, y + r,
            fill=ACCENT_HOVER if self.dragging else TEXT,
            outline="",
        )
