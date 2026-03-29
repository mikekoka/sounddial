"""Audio engine -- manages the BlackHole-to-output passthrough stream."""

import subprocess
import sys
import numpy as np
import sounddevice as sd

from .devices import find_device


class AudioEngine:
    def __init__(self, input_device_name, output_device_name, samplerate=48000, blocksize=256, channels=2):
        self._input_name = input_device_name
        self._output_name = output_device_name
        self._samplerate = samplerate
        self._blocksize = blocksize
        self._channels = channels
        self._stream = None

        self.volume = 0.75
        self.muted = False
        self.bypassed = False
        self.peak_levels = [0.0, 0.0]

    def start(self):
        in_idx = find_device(self._input_name)
        out_idx = find_device(self._output_name)

        if in_idx is None:
            raise RuntimeError(f"Input device not found: {self._input_name}")
        if out_idx is None:
            raise RuntimeError(f"Output device not found: {self._output_name}")

        # Determine channel count from devices
        devices = sd.query_devices()
        in_channels = devices[in_idx]["max_input_channels"]
        out_channels = devices[out_idx]["max_output_channels"]
        channels = min(in_channels, out_channels, self._channels)
        if channels < 1:
            raise RuntimeError(f"No usable channels between {self._input_name} and {self._output_name}")

        # Local refs for callback hot path (avoid attribute lookup)
        engine = self

        def callback(indata, outdata, frames, time_info, status):
            if engine.muted or engine.bypassed:
                outdata[:] = 0
            else:
                outdata[:] = indata * engine.volume
            # Peak meters with decay
            if indata.shape[1] >= 2:
                engine.peak_levels[0] = max(
                    engine.peak_levels[0] * 0.85, float(np.max(np.abs(indata[:, 0])))
                )
                engine.peak_levels[1] = max(
                    engine.peak_levels[1] * 0.85, float(np.max(np.abs(indata[:, 1])))
                )
            elif indata.shape[1] == 1:
                level = max(engine.peak_levels[0] * 0.85, float(np.max(np.abs(indata[:, 0]))))
                engine.peak_levels[0] = level
                engine.peak_levels[1] = level

        self._stream = sd.Stream(
            device=(in_idx, out_idx),
            samplerate=self._samplerate,
            blocksize=self._blocksize,
            channels=channels,
            dtype="float32",
            callback=callback,
        )
        self._stream.start()

    def stop(self):
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    @property
    def is_running(self):
        return self._stream is not None

    def update_devices(self, input_name, output_name):
        """Switch to different devices (restarts stream)."""
        was_running = self.is_running
        self.stop()
        self._input_name = input_name
        self._output_name = output_name
        if was_running:
            self.start()


def switch_audio_output(device_name):
    """Switch macOS system audio output. Returns True on success."""
    try:
        result = subprocess.run(
            ["SwitchAudioSource", "-s", device_name, "-t", "output"],
            capture_output=True, timeout=5
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False
    except Exception:
        return False


def get_current_output():
    """Get current macOS audio output device name."""
    try:
        result = subprocess.run(
            ["SwitchAudioSource", "-c", "-t", "output"],
            capture_output=True, text=True, timeout=5
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except Exception:
        return None


def has_switch_audio_source():
    """Check if SwitchAudioSource is installed."""
    try:
        result = subprocess.run(["which", "SwitchAudioSource"], capture_output=True)
        return result.returncode == 0
    except Exception:
        return False
