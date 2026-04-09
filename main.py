#!/usr/bin/env python3
"""
LocalShare - Cross-platform file sharing application for Mac and Windows.

Usage:
    python main.py

Requirements:
    pip install zeroconf ifaddr

Features:
    - Auto-discovery of devices on local network
    - Send files between Mac and Windows
    - Connection and transfer logging
    - User name configuration
"""
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ui import main

if __name__ == "__main__":
    main()
