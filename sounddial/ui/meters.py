"""Optimized stereo level meters with pre-created segments."""

import tkinter as tk
from . import theme as T

NUM_SEGMENTS = 40


class MeterWidget:
    """Stereo level meter. Pre-creates all segments; updates via itemconfig only."""

    def __init__(self, parent, width=232, height=20):
        self.width = width
        self._seg_ids = [[], []]  # L, R
        self._prev_counts = [0, 0]

        frame = tk.Frame(parent, bg=T.BG)
        self.frame = frame

        header = tk.Frame(frame, bg=T.BG)
        header.pack(fill="x")
        tk.Label(header, text="L", font=(T.FONT, 8), fg=T.TEXT_MUTED, bg=T.BG).pack(side="left")
        tk.Label(header, text="R", font=(T.FONT, 8), fg=T.TEXT_MUTED, bg=T.BG).pack(side="right")

        self.canvas = tk.Canvas(frame, width=width, height=height, bg=T.BG, highlightthickness=0)
        self.canvas.pack(pady=(2, 0))

        self._create_segments(width)

    def pack(self, **kw):
        self.frame.pack(**kw)

    def _seg_color(self, i):
        frac = i / NUM_SEGMENTS
        if frac < 0.6:
            return T.GREEN
        elif frac < 0.8:
            return T.ORANGE
        return T.RED

    def _create_segments(self, width):
        """Pre-create all segment rectangles."""
        seg_w = (width - 4) / NUM_SEGMENTS
        for ch, y_off in enumerate([0, 11]):
            for i in range(NUM_SEGMENTS):
                x = 2 + i * seg_w
                sid = self.canvas.create_rectangle(
                    x, y_off + 1, x + seg_w - 1, y_off + 7,
                    fill=T.BG_LIGHT, outline=""
                )
                self._seg_ids[ch].append(sid)

    def update(self, levels, volume, active):
        """Update meters. Only reconfig segments that changed state."""
        for ch in range(2):
            level = min(levels[ch] * volume if active else 0, 1.0)
            count = int(level * NUM_SEGMENTS)

            if count == self._prev_counts[ch]:
                continue

            prev = self._prev_counts[ch]
            if count > prev:
                # Light up new segments
                for i in range(prev, count):
                    self.canvas.itemconfigure(self._seg_ids[ch][i], fill=self._seg_color(i))
            else:
                # Dim turned-off segments
                for i in range(count, prev):
                    self.canvas.itemconfigure(self._seg_ids[ch][i], fill=T.BG_LIGHT)

            self._prev_counts[ch] = count
