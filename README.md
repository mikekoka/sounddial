# SoundDial

Virtual volume knob for USB audio interfaces on macOS.

Many USB audio interfaces (Scarlett Focusrite, PreSonus, Behringer, etc.) bypass macOS system volume -- your keyboard volume keys do nothing. SoundDial fixes this by routing audio through a virtual device and giving you a software volume control with a clean UI.

## How It Works

```
Your Apps  -->  BlackHole (virtual audio)  -->  SoundDial  -->  Your USB Interface
```

SoundDial sets your Mac's output to BlackHole, captures that audio, applies volume scaling, and sends it to your hardware interface. When you close SoundDial, your original output is restored.

## Prerequisites

- **macOS 12+**
- **Python 3.9+** (`brew install python`)
- **BlackHole** (free virtual audio driver): `brew install --cask blackhole-2ch`
- **SwitchAudioSource** (optional, for bypass mode): `brew install switchaudio-osx`

## Install

```bash
# Clone the repo
git clone https://github.com/michaelkoka/sounddial.git
cd sounddial

# Install dependencies
pip install -r requirements.txt

# Run
python -m sounddial
```

Or install as a package:

```bash
pip install .
sounddial
```

## Install as macOS App

```bash
./scripts/build-app.sh
```

This creates **SoundDial.app** in `/Applications`. Launch from Spotlight or Finder.

## Usage

### Controls

| Control | Action |
|---------|--------|
| Drag knob | Set volume |
| Scroll wheel | Fine adjust (+/- 2%) |
| Up/Down arrows | Keyboard volume |
| M | Toggle mute |
| B | Toggle bypass (direct to hardware) |

### Device Selection

SoundDial auto-detects your virtual input (BlackHole/Soundflower/Loopback) and hardware output (USB interfaces first). Use the dropdowns to change devices at any time.

### Bypass Mode

Hit **B** or the BYPASS button to route audio directly to your interface, skipping the volume control. Useful when you want full hardware passthrough.

### CLI Options

```bash
sounddial --list-devices          # Show available audio devices
sounddial --input "BlackHole 2ch" # Specify input device
sounddial --output "Scarlett 2i2" # Specify output device
sounddial --volume 0.5            # Start at 50%
sounddial --reset-config          # Reset saved settings
```

## Configuration

Settings auto-save to `~/Library/Application Support/SoundDial/config.json`:
- Selected input/output devices
- Volume level
- Window position

## Supported Interfaces

Works with any USB audio interface that macOS recognizes, including:
- Focusrite Scarlett (all models)
- PreSonus AudioBox
- Behringer UMC
- MOTU
- Universal Audio
- Native Instruments
- Any class-compliant USB audio device

## Contributing

1. Fork the repo
2. Create a feature branch
3. Submit a pull request

## License

[MIT](LICENSE)
