"""Styled button widgets."""

import tkinter as tk
from . import theme as T


class StyledButton:
    def __init__(self, parent, text, width=110, height=38, command=None):
        self.text = text
        self.width = width
        self.height = height
        self._active = False
        self._color = None

        self.canvas = tk.Canvas(
            parent, width=width, height=height,
            bg=T.BG, highlightthickness=0, cursor="hand2"
        )
        self._draw()
        if command:
            self.canvas.bind("<Button-1>", lambda e: command())

    def pack(self, **kw):
        self.canvas.pack(**kw)

    def set_active(self, active, color=None):
        self._active = active
        self._color = color
        self._draw()

    def _draw(self):
        c = self.canvas
        c.delete("all")
        w, h = self.width, self.height

        if self._active:
            fill = self._color or T.ACCENT
            text_color = "#ffffff"
            outline = self._color or T.ACCENT
        else:
            fill = T.BG_CARD
            text_color = T.TEXT_DIM
            outline = T.BORDER

        c.create_rectangle(1, 1, w - 1, h - 1, fill=fill, outline=outline, width=1)
        c.create_text(w // 2, h // 2, text=self.text,
                      font=(T.FONT, 9, "bold"), fill=text_color)
