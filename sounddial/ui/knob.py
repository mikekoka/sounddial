"""Optimized rotary knob widget with partial redraws."""

import math
import tkinter as tk
from . import theme as T


class KnobWidget:
    """A rotary knob drawn on a tk.Canvas. Only redraws dynamic elements on change."""

    def __init__(self, parent, size=220, on_change=None):
        self.size = size
        self.cx = size // 2
        self.cy = size // 2
        self.on_change = on_change
        self._value = 0.75
        self._active = True  # False when muted/bypassed

        self.canvas = tk.Canvas(parent, width=size, height=size, bg=T.BG, highlightthickness=0)

        # Item ID storage for partial redraws
        self._tick_ids = []
        self._arc_active_id = None
        self._arc_bg_id = None
        self._pointer_id = None
        self._dragging = False

        self._draw_static()
        self._draw_dynamic()

        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<MouseWheel>", self._on_scroll)

    def pack(self, **kw):
        self.canvas.pack(**kw)

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, v):
        v = max(0.0, min(1.0, v))
        if abs(v - self._value) < 0.001:
            return
        self._value = v
        self._update_dynamic()
        if self.on_change:
            self.on_change(v)

    @property
    def active(self):
        return self._active

    @active.setter
    def active(self, val):
        if val != self._active:
            self._active = val
            self._update_dynamic()

    def _vol_color(self, v):
        if v < 0.5:
            return T.GREEN
        elif v < 0.75:
            return T.ORANGE
        return T.RED

    def _draw_static(self):
        """Draw elements that never change."""
        cx, cy = self.cx, self.cy
        outer_r = self.size // 2 - 15

        # Outer ring
        self.canvas.create_oval(
            cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r,
            fill=T.KNOB_BG, outline=T.KNOB_RING, width=2
        )

        # Tick marks (store IDs for color updates)
        self._tick_ids = []
        for i in range(28):
            angle_deg = 225 - i * (270 / 27)
            angle_rad = math.radians(angle_deg)

            if i % 9 == 0:
                inner = outer_r - 2
                outer = outer_r + 6
                width = 2
            elif i % 3 == 0:
                inner = outer_r
                outer = outer_r + 4
                width = 1
            else:
                inner = outer_r + 1
                outer = outer_r + 3
                width = 1

            x1 = cx + inner * math.cos(angle_rad)
            y1 = cy - inner * math.sin(angle_rad)
            x2 = cx + outer * math.cos(angle_rad)
            y2 = cy - outer * math.sin(angle_rad)

            tid = self.canvas.create_line(x1, y1, x2, y2, fill="#2a2a32", width=width)
            self._tick_ids.append((tid, i))

        # Inner knob body (concentric circles)
        for r, color in [(62, "#262630"), (58, "#2a2a36"), (54, T.KNOB_INNER)]:
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline="")

        self.canvas.create_oval(cx - 50, cy - 50, cx + 50, cy + 50,
                                fill="", outline="#333340", width=1)

        # Center dot
        self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#3a3a44", outline="")

    def _draw_dynamic(self):
        """Initial draw of dynamic elements (arcs, pointer)."""
        cx, cy = self.cx, self.cy
        arc_r = self.size // 2 - 23
        bbox = (cx - arc_r, cy - arc_r, cx + arc_r, cy + arc_r)

        # Background arc (full range, drawn first/behind)
        self._arc_bg_id = self.canvas.create_arc(
            *bbox, start=225, extent=-270, style="arc",
            outline="#222228", width=4
        )

        # Active volume arc (on top)
        self._arc_active_id = self.canvas.create_arc(
            *bbox, start=225, extent=-self._value * 270, style="arc",
            outline=self._vol_color(self._value), width=4
        )

        # Pointer line
        angle_rad = math.radians(225 - self._value * 270)
        p_inner, p_outer = 12, 48
        px1 = cx + p_inner * math.cos(angle_rad)
        py1 = cy - p_inner * math.sin(angle_rad)
        px2 = cx + p_outer * math.cos(angle_rad)
        py2 = cy - p_outer * math.sin(angle_rad)
        self._pointer_id = self.canvas.create_line(
            px1, py1, px2, py2, fill=self._vol_color(self._value),
            width=3, capstyle="round"
        )

    def _update_dynamic(self):
        """Partial redraw -- only update changed items."""
        v = self._value
        color = self._vol_color(v) if self._active else "#444450"
        inactive_color = "#333340" if not self._active else None

        # Update arc
        self.canvas.itemconfigure(self._arc_active_id, extent=-v * 270,
                                  outline=color if self._active else "#333340")

        # Update pointer
        cx, cy = self.cx, self.cy
        angle_rad = math.radians(225 - v * 270)
        p_inner, p_outer = 12, 48
        px1 = cx + p_inner * math.cos(angle_rad)
        py1 = cy - p_inner * math.sin(angle_rad)
        px2 = cx + p_outer * math.cos(angle_rad)
        py2 = cy - p_outer * math.sin(angle_rad)
        self.canvas.coords(self._pointer_id, px1, py1, px2, py2)
        self.canvas.itemconfigure(self._pointer_id, fill=color)

        # Update tick colors
        for tid, i in self._tick_ids:
            frac = i / 27
            if self._active and frac <= v:
                self.canvas.itemconfigure(tid, fill=self._vol_color(frac))
            else:
                self.canvas.itemconfigure(tid, fill="#2a2a32")

    def _angle_from_event(self, event):
        dx = event.x - self.cx
        dy = self.cy - event.y
        angle = math.degrees(math.atan2(dy, dx))

        if angle < 0:
            angle += 360

        # Dead zone at bottom
        if 225 < angle < 315:
            return 0.0 if angle < 270 else 1.0

        if angle <= 225:
            position = 225 - angle
        else:
            position = 225 + (360 - angle)

        return max(0.0, min(1.0, position / 270))

    def _on_click(self, event):
        self._dragging = True
        self.value = self._angle_from_event(event)

    def _on_drag(self, event):
        if self._dragging:
            self.value = self._angle_from_event(event)

    def _on_release(self, event):
        self._dragging = False

    def _on_scroll(self, event):
        delta = event.delta / 120 * 0.02
        self.value = self._value + delta
