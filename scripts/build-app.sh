#!/bin/bash
# Build SoundDial.app for macOS
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
APP_DIR="/Applications/SoundDial.app"

echo "Building SoundDial.app..."

# Clean previous install
rm -rf "$APP_DIR"

# Create bundle structure
mkdir -p "$APP_DIR/Contents/MacOS"
mkdir -p "$APP_DIR/Contents/Resources"

# Copy Python package
cp -r "$PROJECT_DIR/sounddial" "$APP_DIR/Contents/Resources/sounddial"

# Generate icon if Pillow is available
if python3 -c "from PIL import Image" 2>/dev/null; then
    echo "Generating app icon..."
    python3 "$SCRIPT_DIR/create-icon.py" "$APP_DIR/Contents/Resources"
fi

# Create launcher
cat > "$APP_DIR/Contents/MacOS/sounddial" << 'LAUNCHER'
#!/bin/bash
DIR="$(dirname "$0")"
RESOURCES="$DIR/../Resources"
export PYTHONPATH="$RESOURCES:$PYTHONPATH"
export PATH="/opt/homebrew/bin:$PATH"

# Save current output device BEFORE we do anything
ORIGINAL_OUTPUT=$(SwitchAudioSource -c -t output 2>/dev/null)

# No matter how Python exits (close, crash, kill), restore audio
restore_audio() {
    if [ -n "$ORIGINAL_OUTPUT" ]; then
        SwitchAudioSource -s "$ORIGINAL_OUTPUT" -t output 2>/dev/null
    fi
}
trap restore_audio EXIT

/opt/homebrew/bin/python3 -m sounddial "$@"
LAUNCHER
chmod +x "$APP_DIR/Contents/MacOS/sounddial"

# Create Info.plist
cat > "$APP_DIR/Contents/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>sounddial</string>
    <key>CFBundleIconFile</key>
    <string>SoundDial</string>
    <key>CFBundleIdentifier</key>
    <string>com.sounddial.app</string>
    <key>CFBundleName</key>
    <string>SoundDial</string>
    <key>CFBundleDisplayName</key>
    <string>SoundDial</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundleVersion</key>
    <string>1</string>
    <key>LSMinimumSystemVersion</key>
    <string>12.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>NSMicrophoneUsageDescription</key>
    <string>SoundDial needs audio access to route sound through your audio interface.</string>
</dict>
</plist>
PLIST

# Remove quarantine and ad-hoc sign
xattr -cr "$APP_DIR"
codesign --force --deep --sign - "$APP_DIR" 2>/dev/null

# Touch to refresh Finder
touch "$APP_DIR"

echo "Done! SoundDial.app installed to /Applications/"
echo "Launch from Spotlight or: open '$APP_DIR'"
