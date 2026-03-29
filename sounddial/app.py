"""SoundDial main application window."""

import sys
import tkinter as tk

from .audio import AudioEngine, switch_audio_output, get_current_output, has_switch_audio_source
from .config import Config
from .devices import list_input_devices, list_output_devices, DeviceMonitor
from .ui import theme as T
from .ui.knob import KnobWidget
from .ui.meters import MeterWidget
from .ui.buttons import StyledButton
from .ui.device_picker import DevicePicker


def log(msg):
    print(f"[SoundDial] {msg}", file=sys.stderr, flush=True)


class SoundDialApp(tk.Tk):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.engine = None
        self._muted = False
        self._bypassed = False
        self._pre_mute_vol = config.volume
        self._has_switcher = has_switch_audio_source()
        self._original_output = get_current_output()
        self._ui_ready = False

        log(f"SwitchAudioSource available: {self._has_switcher}")
        log(f"Original output: {self._original_output}")

        self.title("SoundDial")
        self.geometry("280x580")
        self.resizable(False, False)
        self.configure(bg=T.BG)
        self.attributes("-topmost", config.always_on_top)
        self.attributes("-alpha", 0.97)

        if config.window_x is not None and config.window_y is not None:
            self.geometry(f"+{config.window_x}+{config.window_y}")

        self._build_ui()
        self._ui_ready = True
        self._start_audio()
        self._start_device_monitor()

        self.bind("<m>", lambda e: self._toggle_mute())
        self.bind("<b>", lambda e: self._toggle_bypass())
        self.bind("<Up>", lambda e: self._adjust(0.02))
        self.bind("<Down>", lambda e: self._adjust(-0.02))
        self.bind("<MouseWheel>", lambda e: self._adjust(e.delta / 120 * 0.02))
        self.bind("<Configure>", self._on_configure)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── UI ──────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=T.BG, height=50)
        header.pack(fill="x", padx=16, pady=(14, 0))
        header.pack_propagate(False)

        tk.Label(
            header, text="SOUNDDIAL", font=(T.FONT, 11, "bold"),
            fg=T.ACCENT, bg=T.BG, anchor="w"
        ).pack(side="left")

        self._status_dot = tk.Canvas(header, width=10, height=10, bg=T.BG, highlightthickness=0)
        self._status_dot.pack(side="right", padx=(0, 2))
        self._status_dot.create_oval(2, 2, 9, 9, fill=T.GREEN, outline="")

        self._status_label = tk.Label(
            header, text="ACTIVE", font=(T.FONT, 8), fg=T.GREEN_DIM, bg=T.BG
        )
        self._status_label.pack(side="right", padx=(0, 4))

        tk.Frame(self, bg=T.BORDER, height=1).pack(fill="x", padx=16, pady=(6, 0))

        # Device picker
        inputs = list_input_devices()
        outputs = list_output_devices()
        current_in = self.config.input_device or self._guess_virtual_input(inputs)
        current_out = self.config.output_device or self._guess_hardware_output(outputs)
        log(f"Input: {current_in}, Output: {current_out}")

        self._picker = DevicePicker(
            self, inputs, outputs,
            current_input=current_in, current_output=current_out,
            on_change=self._on_device_change
        )
        self._picker.pack(fill="x", padx=16, pady=(10, 0))

        # Volume label + sublabel (created before knob because knob callback references them)
        self._vol_label = tk.Label(
            self, text=f"{int(self.config.volume * 100)}%",
            font=(T.FONT, 28, "bold"), fg=T.TEXT_PRIMARY, bg=T.BG
        )
        self._vol_sublabel = tk.Label(
            self, text="MAIN VOLUME", font=(T.FONT, 8), fg=T.TEXT_MUTED, bg=T.BG
        )

        # Knob (no callback during init -- we set value directly)
        self._knob = KnobWidget(self, size=220, on_change=None)
        self._knob._value = self.config.volume
        self._knob._update_dynamic()
        self._knob.on_change = self._on_knob_change  # Now safe to attach
        self._knob.pack(pady=(12, 0))

        self._vol_label.pack(pady=(2, 0))
        self._vol_sublabel.pack(pady=(0, 8))

        # Meters
        self._meters = MeterWidget(self, width=232, height=20)
        self._meters.pack(fill="x", padx=24, pady=(0, 10))

        # Buttons
        btn_frame = tk.Frame(self, bg=T.BG)
        btn_frame.pack(fill="x", padx=16, pady=(0, 6))

        self._mute_btn = StyledButton(btn_frame, "MUTE", command=self._toggle_mute)
        self._mute_btn.pack(side="left", padx=(0, 4))

        self._bypass_btn = StyledButton(btn_frame, "BYPASS", command=self._toggle_bypass)
        self._bypass_btn.pack(side="right", padx=(4, 0))

        if not self._has_switcher:
            self._bypass_btn.canvas.config(cursor="arrow")

        tk.Frame(self, bg=T.BORDER, height=1).pack(fill="x", padx=16, pady=(6, 0))

        tk.Label(
            self, text="Scroll or drag knob  |  M mute  |  B bypass",
            font=(T.FONT, 8), fg=T.TEXT_MUTED, bg=T.BG
        ).pack(pady=(8, 10))

        self._poll_meters()

    # ── Device guessing ─────────────────────────────────────

    def _guess_virtual_input(self, devices):
        for d in devices:
            name = d["name"].lower()
            if "blackhole" in name or "soundflower" in name or "loopback" in name:
                return d["name"]
        return devices[0]["name"] if devices else None

    def _guess_hardware_output(self, devices):
        for d in devices:
            name = d["name"].lower()
            if "usb" in name or "scarlett" in name or "focusrite" in name:
                return d["name"]
        for d in devices:
            name = d["name"].lower()
            if "blackhole" not in name and "soundflower" not in name:
                return d["name"]
        return devices[0]["name"] if devices else None

    # ── Audio ───────────────────────────────────────────────

    def _start_audio(self):
        input_name = self._picker.input_device
        output_name = self._picker.output_device

        # Route system audio to the virtual device
        if self._has_switcher:
            ok = switch_audio_output(input_name)
            log(f"Switch output to '{input_name}': {'ok' if ok else 'FAILED'}")

        try:
            self.engine = AudioEngine(
                input_name, output_name,
                samplerate=self.config.samplerate,
                blocksize=self.config.blocksize,
            )
            self.engine.volume = self.config.volume
            self.engine.start()
            log("Audio stream started")
        except Exception as e:
            log(f"Audio start error: {e}")
            self._update_status("ERROR", T.RED)

    def _stop_audio(self):
        if self.engine:
            self.engine.stop()
            self.engine = None
            log("Audio stream stopped")

    def _start_device_monitor(self):
        self._monitor = DeviceMonitor(on_change=self._on_devices_changed)
        self._monitor.start()

    def _on_devices_changed(self, added, removed):
        self.after(0, self._refresh_devices)

    def _refresh_devices(self):
        inputs = list_input_devices()
        outputs = list_output_devices()
        self._picker.refresh(inputs, outputs)

    def _on_device_change(self, input_name, output_name):
        if not self._ui_ready:
            return
        log(f"Device change: in='{input_name}' out='{output_name}'")
        self.config.input_device = input_name
        self.config.output_device = output_name

        self._stop_audio()

        if self._has_switcher and not self._bypassed:
            switch_audio_output(input_name)

        try:
            self.engine = AudioEngine(
                input_name, output_name,
                samplerate=self.config.samplerate,
                blocksize=self.config.blocksize,
            )
            self.engine.volume = self._knob.value
            self.engine.muted = self._muted
            self.engine.start()
            self._update_status("ACTIVE", T.GREEN)
        except Exception as e:
            log(f"Device change error: {e}")
            self._update_status("ERROR", T.RED)

    # ── Controls ────────────────────────────────────────────

    def _on_knob_change(self, value):
        self._muted = False
        if self.engine:
            self.engine.volume = value
            self.engine.muted = False
        self._vol_label.config(text=f"{int(value * 100)}%")
        if self._mute_btn:
            self._mute_btn.set_active(False)
        self.config.volume = value

    def _adjust(self, delta):
        self._knob.value = self._knob.value + delta

    def _toggle_mute(self):
        log(f"Toggle mute (currently muted={self._muted})")
        if self._muted:
            self._muted = False
            self._knob.active = True
            self._knob.value = self._pre_mute_vol  # This triggers _on_knob_change
            self._mute_btn.set_active(False)
            if self.engine:
                self.engine.muted = False
        else:
            self._pre_mute_vol = self._knob.value
            self._muted = True
            self._knob.active = False
            self._vol_label.config(text="MUTE")
            self._mute_btn.set_active(True, T.RED)
            if self.engine:
                self.engine.muted = True
        self._update_status_from_state()

    def _toggle_bypass(self):
        log(f"Toggle bypass (currently bypassed={self._bypassed}, has_switcher={self._has_switcher})")

        if not self._has_switcher:
            log("No SwitchAudioSource -- bypass unavailable")
            return

        output_name = self._picker.output_device
        input_name = self._picker.input_device

        if self._bypassed:
            # Un-bypass: re-route through virtual device and restart stream
            self._bypassed = False
            ok = switch_audio_output(input_name)
            log(f"Un-bypass: switch to '{input_name}': {'ok' if ok else 'FAILED'}")

            try:
                if not self.engine:
                    self.engine = AudioEngine(
                        input_name, output_name,
                        samplerate=self.config.samplerate,
                        blocksize=self.config.blocksize,
                    )
                    self.engine.volume = self._knob.value
                    self.engine.muted = self._muted
                self.engine.bypassed = False
                if not self.engine.is_running:
                    self.engine.start()
                log("Stream restarted after un-bypass")
            except Exception as e:
                log(f"Un-bypass error: {e}")

            self._bypass_btn.set_active(False)
            self._knob.active = not self._muted
            self._vol_label.config(text=f"{int(self._knob.value * 100)}%")
        else:
            # Bypass: stop stream, send audio directly to hardware
            self._bypassed = True
            self._stop_audio()
            ok = switch_audio_output(output_name)
            log(f"Bypass: switch to '{output_name}': {'ok' if ok else 'FAILED'}")

            self._bypass_btn.set_active(True, T.ORANGE)
            self._knob.active = False
            self._vol_label.config(text="BYPASS")

        self._update_status_from_state()

    # ── Status ──────────────────────────────────────────────

    def _update_status_from_state(self):
        if self._bypassed:
            self._update_status("BYPASS", T.ORANGE)
        elif self._muted:
            self._update_status("MUTED", T.RED)
        else:
            self._update_status("ACTIVE", T.GREEN)

    def _update_status(self, text, color):
        self._status_dot.delete("all")
        self._status_dot.create_oval(2, 2, 9, 9, fill=color, outline="")
        self._status_label.config(text=text, fg=color)
        if text == "BYPASS":
            self._vol_sublabel.config(text="DIRECT OUTPUT")
        elif text == "MUTED":
            self._vol_sublabel.config(text="MUTED")
        else:
            self._vol_sublabel.config(text="MAIN VOLUME")

    def _poll_meters(self):
        if self.engine and self.engine.is_running:
            active = not self._muted and not self._bypassed
            vol = self.engine.volume if active else 0
            self._meters.update(self.engine.peak_levels, vol, active)
        self.after(67, self._poll_meters)

    def _on_configure(self, event):
        if event.widget == self:
            self.config.window_x = self.winfo_x()
            self.config.window_y = self.winfo_y()

    def _on_close(self):
        log("Shutting down...")
        if hasattr(self, '_monitor'):
            self._monitor.stop()
        self.config.save()
        self._stop_audio()
        self.destroy()
