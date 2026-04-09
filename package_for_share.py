"""
Package LocalShare for distribution to Mac and Windows users.
Creates organized ZIP packages with README.
"""
import os
import sys
import shutil
import zipfile
import subprocess
import platform


def build_windows():
    """Build Windows executable."""
    print("Building Windows executable...")
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "LocalShare",
        "--windowed",
        "--onefile",
        "--noconfirm",
        "--clean",
        "--hidden-import", "zeroconf",
        "--hidden-import", "zeroconf._utils",
        "--hidden-import", "zeroconf._handlers",
        "--hidden-import", "ifaddr",
        "--hidden-import", "tkinter",
        "--hidden-import", "logging.handlers",
        "main.py"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Build failed: {result.stderr}")
        return None
    
    exe_path = "dist/LocalShare.exe"
    if os.path.exists(exe_path):
        return exe_path
    return None


def create_windows_package():
    """Create Windows distribution package."""
    print("=" * 60)
    print("Creating Windows Package")
    print("=" * 60)
    
    exe_path = build_windows()
    if not exe_path:
        print("Failed to build Windows executable!")
        return False
    
    # Create package directory
    pkg_dir = "dist/LocalShare-Windows"
    if os.path.exists(pkg_dir):
        shutil.rmtree(pkg_dir)
    os.makedirs(pkg_dir)
    
    # Copy files
    shutil.copy(exe_path, pkg_dir)
    
    # Create Windows-specific README
    with open(f"{pkg_dir}/README.txt", 'w', encoding='utf-8') as f:
        f.write("""LOCALSHARE FOR WINDOWS
========================

QUICK START:
1. Double-click LocalShare.exe
2. Enter your name when asked
3. Click "Go Online"
4. Select a device and send files!

TROUBLESHOOTING:
- If Windows SmartScreen appears, click "More info" → "Run anyway"
- If devices don't appear, check Windows Firewall settings
- Make sure all devices are on the same WiFi

REQUIREMENTS:
- Windows 10 or later
- Same WiFi network as other devices

WHERE FILES ARE SAVED:
Downloads\\LocalShare\\

Made by CRISTIANTO TRI ARTHURITO
""")
    
    # Create ZIP
    zip_path = "dist/LocalShare-Windows.zip"
    if os.path.exists(zip_path):
        os.remove(zip_path)
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(pkg_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arc_name = os.path.relpath(file_path, pkg_dir)
                zf.write(file_path, arc_name)
    
    size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"[OK] Created: {zip_path} ({size_mb:.1f} MB)")
    
    # Cleanup
    shutil.rmtree(pkg_dir)
    
    return True


def create_source_package():
    """Create source code package for Mac users to run."""
    print("=" * 60)
    print("Creating Source Package (for Mac)")
    print("=" * 60)
    
    pkg_dir = "dist/LocalShare-Source"
    if os.path.exists(pkg_dir):
        shutil.rmtree(pkg_dir)
    os.makedirs(pkg_dir)
    
    # Copy source files
    files_to_copy = [
        'main.py', 'ui.py', 'discovery.py', 'network.py',
        'database.py', 'config.py', 'requirements.txt',
        'README-SHARE.md'
    ]
    
    for file in files_to_copy:
        if os.path.exists(file):
            shutil.copy(file, pkg_dir)
    
    # Create Mac-specific README with Gatekeeper fix - Terminal first approach
    with open(f"{pkg_dir}/README-MAC.txt", 'w', encoding='utf-8') as f:
        f.write("""LOCALSHARE FOR MAC
====================

========================================
⚠️  IMPORTANT: REQUIREMENTS
========================================

**Python harus dari python.org (BUKAN Homebrew)**

Kenapa? Python dari Homebrew tidak include Tkinter (GUI library) dan
memiliki "externally-managed environment" yang menyulitkan instalasi.

**Install Python (WAJIB sebelum mulai):**

1. Download Python 3.11+ dari: https://python.org/downloads/
2. Pilih "macOS 64-bit universal2 installer"
3. Run installer, pastikan check "Install Tcl/Tk" tercentang
4. Setelah install, restart Terminal

**Jangan install Python via:**
- ❌ brew install python (tidak ada tkinter)
- ❌ pyenv (perlu setup tambahan)

========================================
⚠️  GATEKEEPER FIX (WAJIB)
========================================

Semua file .command dari internet akan terblock macOS Gatekeeper.

**Terminal Command (WAJIB dijalankan):**

1. Buka Terminal (Cmd+Space, ketik "Terminal")
2. Navigate ke folder:
   cd ~/Downloads/LocalShare-Source
3. Fix Gatekeeper:
   xattr -dr com.apple.quarantine .
4. Beri permission:
   chmod +x "Start LocalShare.command"
5. Jalankan:
   ./"Start LocalShare.command"

========================================
ALTERNATIVE: Terminal Langsung
========================================

Kalau .command file tetap tidak jalan:

1. Buka Terminal
2. Navigate:
   cd ~/Downloads/LocalShare-Source
3. Install deps:
   python3 -m pip install --user zeroconf ifaddr netifaces
4. Jalankan:
   python3 main.py

========================================
TROUBLESHOOTING
========================================

**"No module named '_tkinter'":**
-> Python dari Homebrew. Solusi:
   brew install python-tk@3.11
   (ganti 3.11 dengan versi Python kamu)
   Atau install ulang Python dari python.org

**"externally-managed-environment":**
-> Sudah dihandle launcher, tapi kalau manual install:
   python3 -m pip install --user zeroconf ifaddr netifaces

**"Permission denied":**
-> chmod +x "Start LocalShare.command"

**"is damaged and can't be opened":**
-> Gatekeeper fix belum dijalankan (lihat atas)

========================================
WHERE FILES ARE SAVED
========================================
~/Downloads/LocalShare/

Made by CRISTIANTO TRI ARTHURITO
""")
    
    # Create robust Mac launcher script with externally-managed env support
    launcher_script = '''#!/bin/bash
# LocalShare Launcher for Mac
# This script sets up and runs LocalShare on macOS

echo "================================"
echo "LocalShare for Mac"
echo "================================"
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check Python installation
echo "Checking Python..."
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed."
    echo "Please install Python 3.8 or later from python.org"
    echo "Download: https://python.org/downloads/"
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1)
echo "Found: $PYTHON_VERSION"

# Check Python version is 3.8+
PYTHON_MINOR=$(python3 -c "import sys; print(sys.version_info.minor)")
PYTHON_MAJOR=$(python3 -c "import sys; print(sys.version_info.major)")
if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 8 ]); then
    echo "ERROR: Python 3.8 or later required."
    echo "Current: $PYTHON_VERSION"
    echo "Please update Python from python.org"
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi

# Check tkinter availability (GUI library)
echo ""
echo "Checking GUI support..."
if ! python3 -c "import tkinter" 2>/dev/null; then
    echo "ERROR: Tkinter not found!"
    echo ""
    echo "LocalShare requires Tkinter for the GUI."
    echo ""
    echo "To fix this, install Python from python.org (not Homebrew):"
    echo "1. Download from: https://python.org/downloads/"
    echo "2. Run the macOS 64-bit installer"
    echo "3. Make sure to check 'Install Tcl/Tk' during installation"
    echo ""
    echo "Or install tkinter via Homebrew:"
    echo "   brew install python-tk"
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi
echo "GUI support: OK"

# Install dependencies
echo ""
echo "Installing dependencies..."
echo "This may take a few minutes on first run..."

# Try different install methods for macOS externally-managed environments
if python3 -m pip install --user -r requirements.txt 2>/dev/null; then
    echo "Dependencies installed with --user flag"
elif python3 -m pip install --break-system-packages -r requirements.txt 2>/dev/null; then
    echo "Dependencies installed with --break-system-packages"
elif python3 -m pip install -r requirements.txt 2>/dev/null; then
    echo "Dependencies installed"
else
    echo ""
    echo "WARNING: Could not install dependencies automatically."
    echo "Try installing manually:"
    echo "   python3 -m pip install --user zeroconf ifaddr netifaces"
    echo ""
    echo "Trying to run anyway..."
fi

# Run LocalShare
echo ""
echo "Starting LocalShare..."
echo "================================"
python3 main.py

# If app crashed, show message
if [ $? -ne 0 ]; then
    echo ""
    echo "================================"
    echo "LocalShare closed unexpectedly."
    echo "================================"
    read -p "Press Enter to exit..."
fi
'''
    
    launcher_path = os.path.join(pkg_dir, "Start LocalShare.command")
    with open(launcher_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(launcher_script)
    os.chmod(launcher_path, 0o755)
    
    # Create "Fix Permission" helper script for Gatekeeper issues
    fix_script = '''#!/bin/bash
# Fix Permission Script for LocalShare Mac
# Use this if you get "is damaged and can't be opened" error

echo "================================"
echo "LocalShare Permission Fix"
echo "================================"
echo ""
echo "Menghapus atribut quarantine dari Gatekeeper..."
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Remove quarantine from launcher
echo "[1/2] Fixing Start LocalShare.command..."
xattr -d com.apple.quarantine "Start LocalShare.command" 2>/dev/null
if [ $? -eq 0 ]; then
    echo "    [OK] Fixed!"
else
    echo "    [INFO] File already clean or not quarantined"
fi

# Remove quarantine from all files in folder
echo "[2/2] Fixing all files in folder..."
xattr -dr com.apple.quarantine . 2>/dev/null
echo "    [OK] Done!"

echo ""
echo "================================"
echo "Permission fix completed!"
echo "================================"
echo ""
echo "Sekarang coba double-click 'Start LocalShare.command'"
echo ""
read -p "Press Enter to exit..."
'''
    
    fix_path = os.path.join(pkg_dir, "Fix Permission.command")
    with open(fix_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(fix_script)
    os.chmod(fix_path, 0o755)
    
    # Create ZIP
    zip_path = "dist/LocalShare-Mac-Source.zip"
    if os.path.exists(zip_path):
        os.remove(zip_path)
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(pkg_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arc_name = os.path.relpath(file_path, pkg_dir)
                zf.write(file_path, arc_name)
    
    size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"[OK] Created: {zip_path} ({size_mb:.1f} MB)")
    
    # Cleanup
    shutil.rmtree(pkg_dir)
    
    return True


def create_combined_package():
    """Create combined package with both versions."""
    print("=" * 60)
    print("Creating Combined Package")
    print("=" * 60)
    
    pkg_dir = "dist/LocalShare-AllPlatforms"
    if os.path.exists(pkg_dir):
        shutil.rmtree(pkg_dir)
    os.makedirs(pkg_dir)
    
    # Create subdirectories
    os.makedirs(f"{pkg_dir}/Windows", exist_ok=True)
    os.makedirs(f"{pkg_dir}/Mac", exist_ok=True)
    
    # Copy Windows EXE
    if os.path.exists("dist/LocalShare.exe"):
        shutil.copy("dist/LocalShare.exe", f"{pkg_dir}/Windows/")
    
    # Copy source for Mac
    files_to_copy = ['main.py', 'ui.py', 'discovery.py', 'network.py',
                     'database.py', 'config.py', 'requirements.txt']
    for file in files_to_copy:
        if os.path.exists(file):
            shutil.copy(file, f"{pkg_dir}/Mac/")
    
    # Copy main README
    if os.path.exists("README-SHARE.md"):
        shutil.copy("README-SHARE.md", f"{pkg_dir}/README.md")
    
    # Create ZIP
    zip_path = "dist/LocalShare-Complete.zip"
    if os.path.exists(zip_path):
        os.remove(zip_path)
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(pkg_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arc_name = os.path.relpath(file_path, pkg_dir)
                zf.write(file_path, arc_name)
    
    size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"[OK] Created: {zip_path} ({size_mb:.1f} MB)")
    
    # Cleanup
    shutil.rmtree(pkg_dir)
    
    return True


def main():
    """Main packaging function."""
    print("\n" + "=" * 60)
    print("LOCALSHARE PACKAGER")
    print("=" * 60)
    print()
    
    # Create dist directory
    os.makedirs("dist", exist_ok=True)
    
    current_os = platform.system()
    
    success = []
    
    # Always create Windows package (can build on Windows)
    if current_os == "Windows":
        success.append(("Windows", create_windows_package()))
    else:
        print("Note: Windows package can only be built on Windows")
        print("      (Copy Windows .exe manually if available)")
    
    # Create source package (works on any OS)
    success.append(("Source (Mac)", create_source_package()))
    
    # Create combined package
    success.append(("Combined", create_combined_package()))
    
    # Summary
    print()
    print("=" * 60)
    print("PACKAGING COMPLETE!")
    print("=" * 60)
    print()
    
    for name, ok in success:
        status = "[OK]" if ok else "[FAIL]"
        print(f"{status} {name}")
    
    print()
    print("Files in dist/ folder:")
    for f in os.listdir("dist"):
        if f.endswith('.zip') or f.endswith('.exe'):
            size = os.path.getsize(f"dist/{f}") / (1024 * 1024)
            print(f"  • {f} ({size:.1f} MB)")
    
    print()
    print("Share these files with others!")
    print()


if __name__ == "__main__":
    main()
