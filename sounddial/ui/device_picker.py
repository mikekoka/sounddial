"""Device selection dropdowns."""

import tkinter as tk
from . import theme as T


class DevicePicker:
    """Compact input/output device selector."""

    def __init__(self, parent, input_devices, output_devices,
                 current_input=None, current_output=None, on_change=None):
        self.on_change = on_change
        self._ready = False  # Suppress callbacks during init
        self.frame = tk.Frame(parent, bg=T.BG)

        # Input device
        tk.Label(
            self.frame, text="INPUT", font=(T.FONT, 8), fg=T.TEXT_MUTED, bg=T.BG
        ).pack(anchor="w")

        self._input_var = tk.StringVar(value=current_input or "")
        input_names = [d["name"] for d in input_devices]
        self._input_menu = tk.OptionMenu(
            self.frame, self._input_var, *input_names,
            command=lambda _: self._on_select()
        )
        self._style_menu(self._input_menu)
        self._input_menu.pack(fill="x", pady=(2, 8))

        # Output device
        tk.Label(
            self.frame, text="OUTPUT", font=(T.FONT, 8), fg=T.TEXT_MUTED, bg=T.BG
        ).pack(anchor="w")

        self._output_var = tk.StringVar(value=current_output or "")
        output_names = [d["name"] for d in output_devices]
        self._output_menu = tk.OptionMenu(
            self.frame, self._output_var, *output_names,
            command=lambda _: self._on_select()
        )
        self._style_menu(self._output_menu)
        self._output_menu.pack(fill="x", pady=(2, 0))

        self._ready = True

    def pack(self, **kw):
        self.frame.pack(**kw)

    @property
    def input_device(self):
        return self._input_var.get()

    @property
    def output_device(self):
        return self._output_var.get()

    def _style_menu(self, menu):
        menu.config(
            bg=T.BG_CARD, fg=T.TEXT_DIM, activebackground=T.BORDER,
            activeforeground=T.TEXT_PRIMARY, highlightthickness=0,
            relief="flat", font=(T.FONT, 10), bd=0
        )
        menu["menu"].config(
            bg=T.BG_CARD, fg=T.TEXT_DIM, activebackground=T.ACCENT,
            activeforeground="#ffffff", font=(T.FONT, 10), bd=0
        )

    def _on_select(self):
        if self._ready and self.on_change:
            self.on_change(self._input_var.get(), self._output_var.get())

    def refresh(self, input_devices, output_devices):
        """Refresh device lists (e.g., after hot-plug)."""
        current_in = self._input_var.get()
        current_out = self._output_var.get()

        # Rebuild input menu
        menu = self._input_menu["menu"]
        menu.delete(0, "end")
        for d in input_devices:
            menu.add_command(label=d["name"],
                             command=lambda v=d["name"]: (self._input_var.set(v), self._on_select()))
        if current_in not in [d["name"] for d in input_devices]:
            self._input_var.set(input_devices[0]["name"] if input_devices else "")

        # Rebuild output menu
        menu = self._output_menu["menu"]
        menu.delete(0, "end")
        for d in output_devices:
            menu.add_command(label=d["name"],
                             command=lambda v=d["name"]: (self._output_var.set(v), self._on_select()))
        if current_out not in [d["name"] for d in output_devices]:
            self._output_var.set(output_devices[0]["name"] if output_devices else "")
