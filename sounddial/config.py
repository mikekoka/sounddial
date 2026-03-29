"""Persistent configuration stored in ~/Library/Application Support/SoundDial/."""

import json
import os

CONFIG_DIR = os.path.expanduser("~/Library/Application Support/SoundDial")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

DEFAULTS = {
    "input_device": None,
    "output_device": None,
    "volume": 0.75,
    "window_x": None,
    "window_y": None,
    "samplerate": 48000,
    "blocksize": 256,
    "always_on_top": True,
}


class Config:
    def __init__(self):
        self._data = dict(DEFAULTS)
        self.load()

    def __getattr__(self, key):
        if key.startswith("_"):
            return super().__getattribute__(key)
        if key in self._data:
            return self._data[key]
        raise AttributeError(key)

    def __setattr__(self, key, value):
        if key.startswith("_"):
            super().__setattr__(key, value)
        elif key in DEFAULTS:
            self._data[key] = value
        else:
            super().__setattr__(key, value)

    def load(self):
        try:
            with open(CONFIG_FILE, "r") as f:
                saved = json.load(f)
            for k, v in saved.items():
                if k in DEFAULTS:
                    self._data[k] = v
        except (FileNotFoundError, json.JSONDecodeError):
            pass

    def save(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w") as f:
            json.dump(self._data, f, indent=2)

    def reset(self):
        self._data = dict(DEFAULTS)
        self.save()
