#!/bin/bash

# LocalShare DMG Builder for macOS
# Run this on a Mac to create the DMG installer

APP_NAME="LocalShare"
DMG_NAME="LocalShare-Mac.dmg"
VOLUME_NAME="LocalShare Installer"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "${GREEN}Building LocalShare for macOS...${NC}"

# Check if running on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo "Error: This script must be run on macOS"
    exit 1
fi

# Install dependencies if needed
echo "${YELLOW}Checking dependencies...${NC}"

# Check for Python 3
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required. Please install from python.org"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1)
echo "Using: $PYTHON_VERSION"

# Install required packages
echo "${YELLOW}Installing Python packages...${NC}"
python3 -m pip install --user --quiet pyinstaller zeroconf ifaddr netifaces 2>/dev/null || \
python3 -m pip install --user pyinstaller zeroconf ifaddr netifaces

if [ $? -ne 0 ]; then
    echo "Error: Failed to install build dependencies"
    echo "Try: python3 -m pip install --user pyinstaller zeroconf ifaddr netifaces"
    exit 1
fi

PYINSTALLER_CMD="python3 -m PyInstaller"

# Create app bundle with PyInstaller
echo "${GREEN}Creating Mac app bundle...${NC}"
rm -rf build dist

$PYINSTALLER_CMD \
    --name "LocalShare" \
    --windowed \
    --onedir \
    --noconfirm \
    --osx-bundle-identifier "com.cristianto.localshare" \
    --hidden-import zeroconf \
    --hidden-import zeroconf._utils \
    --hidden-import zeroconf._handlers \
    --hidden-import ifaddr \
    --hidden-import netifaces \
    --hidden-import tkinter \
    --hidden-import tkinter.ttk \
    --clean \
    main.py

if [ $? -ne 0 ]; then
    echo "Error: PyInstaller failed"
    exit 1
fi

# Create DMG staging directory
echo "${GREEN}Preparing DMG contents...${NC}"

STAGING_DIR="$(mktemp -d)"
APP_PATH="dist/LocalShare.app"
APP_DEST="$STAGING_DIR/LocalShare.app"

if [ ! -d "$APP_PATH" ]; then
    echo "Error: App bundle not found at $APP_PATH"
    exit 1
fi

# Copy app to staging
cp -R "$APP_PATH" "$APP_DEST"

# Create Applications symlink
ln -s /Applications "$STAGING_DIR/Applications"

# Create README
cat > "$STAGING_DIR/README.txt" << 'EOF'
LOCALSHARE FOR MAC
==================

INSTALLATION:
1. Drag "LocalShare.app" to the "Applications" folder
2. Open from Applications or Launchpad
3. If macOS warns about an unidentified developer:
   - Right-click LocalShare.app
   - Choose Open
   - Click Open again

FIRST RUN:
1. Enter your name when prompted
2. Click "Go Online" to discover devices
3. Select a device and send files!

REQUIREMENTS:
- macOS 10.14 or later
- Same WiFi network as other devices

TROUBLESHOOTING:
- Make sure all devices are on the same WiFi
- Check Firewall settings in System Preferences
- Restart LocalShare if devices don't appear
- If the app is blocked, open it once via right-click > Open

WHERE FILES ARE SAVED:
~/Downloads/LocalShare/

Made by CRISTIANTO TRI ARTHURITO
EOF

# Create DMG
echo "${GREEN}Creating DMG...${NC}"

# Remove old DMG if exists
rm -f "$DMG_NAME"

# Create the DMG
hdiutil create \
    -srcfolder "$STAGING_DIR" \
    -volname "$VOLUME_NAME" \
    -fs HFS+ \
    -fsargs "-c c=64,a=16,e=16" \
    -format UDZO \
    -size 200m \
    "$DMG_NAME"

if [ $? -eq 0 ]; then
    echo "${GREEN}[OK] DMG created successfully!${NC}"
    echo ""
    echo "File: $DMG_NAME"
    ls -lh "$DMG_NAME"
    echo ""
    echo "This DMG can be shared with other Mac users."
    echo "They just double-click it and drag to Applications."
else
    echo "Error: DMG creation failed"
    exit 1
fi

# Cleanup
rm -rf "$STAGING_DIR"

echo "${GREEN}Done!${NC}"
