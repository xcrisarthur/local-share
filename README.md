# LocalShare - Cross-Platform File Sharing

Share files between **Mac** and **Windows** over local WiFi network.

Made by **CRISTIANTO TRI ARTHURITO**

---

## Quick Start

### For Windows Users

**Option 1: Standalone EXE (Easiest)**
1. Download `LocalShare.exe` from `dist/` folder
2. Double-click to run
3. Enter your name when prompted
4. Click **"Go Online"**
5. Select device and send files!

**Option 2: Run with Python**
```bash
pip install zeroconf ifaddr
python main.py
```

### For Mac Users

**⚠️ WAJIB: Install Python dari python.org (BUKAN Homebrew)**

Python dari Homebrew tidak include Tkinter (GUI library) dan punya "externally-managed environment".

1. **Download Python 3.11+** dari [python.org/downloads](https://python.org/downloads/)
   - Pilih **"macOS 64-bit universal2 installer"**
   - Pastikan centang **"Install Tcl/Tk"** saat instalasi
   - Restart Terminal setelah install

2. **Extract** `LocalShare-Mac-Source.zip`

3. **Gatekeeper Fix (WAJIB):**
   ```bash
   cd ~/Downloads/LocalShare-Source
   xattr -dr com.apple.quarantine .
   chmod +x "Start LocalShare.command"
   ./"Start LocalShare.command"
   ```

**Alternative: Pure Terminal**
```bash
cd ~/Downloads/LocalShare-Source
python3 -m pip install --user zeroconf ifaddr netifaces
python3 main.py
```

**Jangan pakai:** `brew install python` (tidak ada tkinter)

**Option 2: Build DMG (Professional)**
1. Copy this folder to a Mac
2. Open Terminal, run: `./build_mac_dmg.sh`
3. This creates `LocalShare-Installer.dmg`
4. User mounts DMG and drags app to Applications

**Option 3: Run with Python**
```bash
pip3 install zeroconf ifaddr netifaces
python3 main.py
```

---

## Features

- **Auto-discovery** - Finds devices automatically on same network
- **Cross-platform** - Mac ↔ Windows ↔ Mac
- **Progress bar** - See file transfer progress
- **Integrity check** - MD5 hash verification
- **Retry on failure** - Automatic retry (3x)
- **History log** - View past connections and transfers
- **Large files** - Support files over 1GB
- **Mac-optimized** - Better network detection, HiDPI support

---

## How It Works

1. **Go Online** - Click button to make device discoverable
2. **Discover** - Other devices appear in the list
3. **Send** - Select device, click "Send File", choose file
4. **Receive** - Files saved automatically to Downloads/LocalShare/

---

## Requirements

| Platform | Requirements |
|----------|-------------|
| **Windows** | Windows 10+, Python 3.8+ (if not using EXE) |
| **Mac** | macOS 10.14+, Python 3.8+ (if not using DMG) |
| **Network** | Same WiFi/LAN, ports 5454-5455 open |

---

## Mac-Specific Setup

### First Time on Mac (WAJIB BACA)

**⚠️ Python harus dari python.org (BUKAN Homebrew)**

Python dari Homebrew:
- ❌ Tidak ada Tkinter (GUI library)
- ❌ "externally-managed environment" error
- ❌ Perlu install `python-tk` manual

**Langkah Install:**

1. **Download Python 3.11+** dari [python.org/downloads](https://python.org/downloads/)
   - Pilih **"macOS 64-bit universal2 installer"**
   - Run installer, pastikan centang **"Install Tcl/Tk"**
   - Restart Terminal setelah install

2. **Verify Python & Tkinter:**
   ```bash
   python3 -c "import tkinter; print(tkinter.Tcl().eval('info patchlevel'))"
   ```
   Jika error, install ulang Python dari python.org

3. **Download & Extract** `LocalShare-Mac-Source.zip`
4. **Gatekeeper Fix:**
   ```bash
   cd ~/Downloads/LocalShare-Source
   xattr -dr com.apple.quarantine .
   chmod +x "Start LocalShare.command"
   ./"Start LocalShare.command"
   ```

### Security & Permissions

**"is damaged and can't be opened" (Gatekeeper):**
```bash
xattr -dr com.apple.quarantine .
```

**"No module named '_tkinter'":**
- Python dari Homebrew. Solusi:
  ```bash
  brew install python-tk@3.11  # ganti 3.11 dengan versi kamu
  ```
- Atau install ulang Python dari python.org (recommended)

**"externally-managed-environment":**
```bash
python3 -m pip install --user zeroconf ifaddr netifaces
```

**"Permission denied":**
```bash
chmod +x "Start LocalShare.command"
```

**Firewall/Network Access:**
- Mac may ask to allow "Python" or "Terminal" network access
- Click **"Allow"** or **"Always Allow"**
- This is required for device discovery

**Private WiFi Address (iOS/macOS):**
- Disable "Private WiFi Address" in WiFi settings for better discovery
- System Preferences → Network → WiFi → Details → disable Private WiFi

---

## Building Distribution Files

### Build Windows EXE
```bash
python package_for_share.py
```
Output: `dist/LocalShare.exe` and `dist/LocalShare-Windows.zip`

### Build Mac DMG (Recommended for sharing to Mac users)
```bash
# On a Mac:
./build_mac_dmg.sh
```
Output: `LocalShare-Mac.dmg`

This creates a proper `LocalShare.app` inside a DMG so Mac users can:
- open the DMG
- drag `LocalShare.app` to `Applications`
- launch it like a normal Mac app

### Build Simple Mac Package
```bash
python package_for_share.py
```
Output: `dist/LocalShare-Mac-Source.zip`

Use the source ZIP only as a fallback. For non-technical Mac users, prefer the DMG.

---

## Troubleshooting

### Devices not found?
- Check same WiFi network
- Disable VPN
- Allow through firewall
- Disable "Private WiFi Address" on Mac/iPhone
- Click "Refresh"

### Transfer failed?
- Check receiver still online
- Try smaller file first
- Check disk space
- Retry (auto-retry 3x enabled)

### Mac Issues

**"No module named '_tkinter'" atau "ModuleNotFoundError: No module named 'tkinter'":**

Ini terjadi kalau Python dari Homebrew (brew install python). Homebrew Python tidak include Tkinter.

**Solusi 1 (Recommended): Install Python dari python.org**
1. Download dari [python.org/downloads](https://python.org/downloads/)
2. Pilih "macOS 64-bit universal2 installer"
3. Pastikan centang "Install Tcl/Tk" saat instalasi
4. Restart Terminal

**Solusi 2: Install python-tk via Homebrew**
```bash
brew install python-tk@3.11  # ganti 3.11 dengan versi Python kamu
```

**"externally-managed-environment" error:**

Python 3.11+ dari Homebrew atau Apple punya restriction ini.

```bash
# Solusi: install dengan --user flag
python3 -m pip install --user zeroconf ifaddr netifaces

# Atau untuk semua requirements
python3 -m pip install --user -r requirements.txt
```

**"is damaged and can't be opened" (Gatekeeper):**
```bash
cd ~/Downloads/LocalShare-Source
xattr -dr com.apple.quarantine .
chmod +x "Start LocalShare.command"
```

**"Python is not installed":**
- Download dari [python.org](https://python.org/downloads/) (bukan App Store)
- Pilih macOS 64-bit universal2 installer

**Network not working:**
- Check System Preferences → Security → Firewall
- Allow Python dan Terminal network access
- Disable VPN jika aktif

### Windows SmartScreen?
- Click "More info" → "Run anyway"

---

## File Storage

Received files saved to:
- **Mac**: `~/Downloads/LocalShare/`
- **Windows**: `%USERPROFILE%\Downloads\LocalShare\`

**Fallback location** (if Downloads not writable):
- **Mac**: `~/LocalShare_Received/`
- **Windows**: `%USERPROFILE%\LocalShare_Received\`

---

## Data & Logs

Stored in:
- **Mac**: `~/.localshare/`
- **Windows**: `%USERPROFILE%\.localshare\`

Files:
- `localshare.db` - Connection & transfer history
- `config.json` - User settings

---

## File Structure

```
local-share/
├── main.py              # Entry point
├── ui.py               # GUI (Tkinter)
├── discovery.py        # mDNS device discovery (Mac-optimized)
├── network.py          # TCP file transfer (Mac-optimized)
├── database.py         # SQLite logging
├── config.py           # Settings
├── requirements.txt    # Dependencies
├── build_mac_dmg.sh   # Mac DMG builder
├── package_for_share.py # Windows/Mac packager
├── README.md          # This file
└── dist/              # Distribution files
    ├── LocalShare.exe              # Windows standalone
    ├── LocalShare-Windows.zip      # Windows package
    ├── LocalShare-Mac-Source.zip   # Mac package with launcher
    └── LocalShare-Complete.zip     # All platforms
```

---

## Mac Improvements

This version includes Mac-specific optimizations:

- **Python.org Requirement** - Clear docs: Homebrew Python tidak ada Tkinter
- **Tkinter Detection** - Launcher check GUI availability sebelum run
- **Externally-Managed Env Fix** - Support `--user` dan `--break-system-packages` flags
- **Gatekeeper Fix Documentation** - Clear instructions untuk `xattr -dr com.apple.quarantine .`
- **Multiple IP detection methods** - Works with various network setups
- **ifconfig fallback** - Uses Mac network tools when needed
- **HiDPI/Retina support** - Proper UI scaling on Mac displays
- **Launcher script** - `Start LocalShare.command` dengan auto-setup
- **Permission fallbacks** - Saves to home directory if Downloads locked
- **netifaces support** - Better network interface enumeration

---

## License

Free for personal use.

Made by **CRISTIANTO TRI ARTHURITO**
