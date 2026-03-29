"""Audio device enumeration and monitoring."""

import threading
import time
import sounddevice as sd


def list_input_devices():
    """Return devices with input channels."""
    result = []
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0:
            result.append({"index": i, "name": d["name"], "channels": d["max_input_channels"]})
    return result


def list_output_devices():
    """Return devices with output channels."""
    result = []
    for i, d in enumerate(sd.query_devices()):
        if d["max_output_channels"] > 0:
            result.append({"index": i, "name": d["name"], "channels": d["max_output_channels"]})
    return result


def find_device(name):
    """Find device index by name substring (case-insensitive)."""
    if name is None:
        return None
    for i, d in enumerate(sd.query_devices()):
        if name.lower() in d["name"].lower():
            return i
    return None


class DeviceMonitor:
    """Polls for device changes and fires callbacks."""

    def __init__(self, on_change=None, interval=2.0):
        self._on_change = on_change
        self._interval = interval
        self._running = False
        self._thread = None
        self._last_devices = None

    def start(self):
        self._running = True
        self._last_devices = self._snapshot()
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _snapshot(self):
        try:
            return {d["name"] for d in sd.query_devices()}
        except Exception:
            return set()

    def _poll(self):
        while self._running:
            time.sleep(self._interval)
            current = self._snapshot()
            if current != self._last_devices:
                added = current - self._last_devices
                removed = self._last_devices - current
                self._last_devices = current
                if self._on_change:
                    self._on_change(added, removed)
