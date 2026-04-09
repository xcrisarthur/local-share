"""Configuration and constants for LocalShare."""
import os
import platform

APP_NAME = "LocalShare"
APP_VERSION = "1.0.0"
DISCOVERY_SERVICE_TYPE = "_localshare._tcp.local."
DISCOVERY_PORT = 5454
FILE_TRANSFER_PORT = 5455
BUFFER_SIZE = 8192

# Paths
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".localshare")
DB_FILE = os.path.join(CONFIG_DIR, "localshare.db")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

OS_TYPE = platform.system().lower()  # 'windows', 'darwin' (mac), 'linux'

def ensure_dirs():
    """Ensure configuration directories exist."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
