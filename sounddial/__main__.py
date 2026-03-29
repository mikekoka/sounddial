"""SoundDial entry point -- python -m sounddial"""

import argparse
import sys

from .config import Config


def main():
    parser = argparse.ArgumentParser(description="SoundDial -- Virtual volume knob for USB audio interfaces")
    parser.add_argument("--input", help="Input device name (e.g., 'BlackHole 2ch')")
    parser.add_argument("--output", help="Output device name (e.g., 'Scarlett 2i2 USB')")
    parser.add_argument("--volume", type=float, help="Initial volume (0.0 - 1.0)")
    parser.add_argument("--reset-config", action="store_true", help="Reset to default settings")
    parser.add_argument("--list-devices", action="store_true", help="List available audio devices and exit")
    args = parser.parse_args()

    if args.list_devices:
        import sounddevice as sd
        print("Audio Devices:")
        for i, d in enumerate(sd.query_devices()):
            direction = []
            if d["max_input_channels"] > 0:
                direction.append(f"in:{d['max_input_channels']}")
            if d["max_output_channels"] > 0:
                direction.append(f"out:{d['max_output_channels']}")
            print(f"  {i}: {d['name']} ({', '.join(direction)})")
        sys.exit(0)

    config = Config()

    if args.reset_config:
        config.reset()
        print("Config reset to defaults.")
        sys.exit(0)

    if args.input:
        config.input_device = args.input
    if args.output:
        config.output_device = args.output
    if args.volume is not None:
        config.volume = max(0.0, min(1.0, args.volume))

    from .app import SoundDialApp
    app = SoundDialApp(config)
    app.mainloop()


if __name__ == "__main__":
    main()
