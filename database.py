"""Database module for LocalShare - logs connections and file transfers."""
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
from config import DB_FILE, CONFIG_FILE, ensure_dirs


class Database:
    """SQLite database for LocalShare."""
    
    def __init__(self):
        ensure_dirs()
        self.conn = sqlite3.connect(DB_FILE)
        self._create_tables()
    
    def _create_tables(self):
        """Create database tables if not exist."""
        cursor = self.conn.cursor()
        
        # User config table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_config (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')
        
        # Connection logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS connection_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_name TEXT NOT NULL,
                device_ip TEXT NOT NULL,
                direction TEXT NOT NULL,  -- 'connected_to' or 'connected_from'
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # File transfer logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transfer_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT NOT NULL,
                file_size INTEGER,
                sender_name TEXT NOT NULL,
                sender_ip TEXT NOT NULL,
                receiver_name TEXT NOT NULL,
                receiver_ip TEXT NOT NULL,
                status TEXT NOT NULL,  -- 'success', 'failed', 'in_progress'
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def get_user_name(self) -> Optional[str]:
        """Get saved user name."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM user_config WHERE key = 'user_name'")
        result = cursor.fetchone()
        return result[0] if result else None
    
    def set_user_name(self, name: str):
        """Save user name."""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT OR REPLACE INTO user_config (key, value) VALUES (?, ?)",
            ('user_name', name)
        )
        self.conn.commit()
    
    def log_connection(self, device_name: str, device_ip: str, direction: str):
        """Log a connection event."""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO connection_logs (device_name, device_ip, direction) VALUES (?, ?, ?)",
            (device_name, device_ip, direction)
        )
        self.conn.commit()
    
    def log_transfer(self, file_name: str, file_size: int, 
                     sender_name: str, sender_ip: str,
                     receiver_name: str, receiver_ip: str,
                     status: str = 'success'):
        """Log a file transfer."""
        cursor = self.conn.cursor()
        cursor.execute(
            """INSERT INTO transfer_logs 
                (file_name, file_size, sender_name, sender_ip, receiver_name, receiver_ip, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (file_name, file_size, sender_name, sender_ip, receiver_name, receiver_ip, status)
        )
        self.conn.commit()
    
    def get_connection_logs(self, limit: int = 50) -> List[Dict]:
        """Get connection history."""
        cursor = self.conn.cursor()
        cursor.execute(
            """SELECT device_name, device_ip, direction, timestamp 
                FROM connection_logs 
                ORDER BY timestamp DESC LIMIT ?""",
            (limit,)
        )
        rows = cursor.fetchall()
        return [
            {
                'device_name': r[0],
                'device_ip': r[1],
                'direction': r[2],
                'timestamp': r[3]
            }
            for r in rows
        ]
    
    def get_transfer_logs(self, limit: int = 50) -> List[Dict]:
        """Get file transfer history."""
        cursor = self.conn.cursor()
        cursor.execute(
            """SELECT file_name, file_size, sender_name, sender_ip, 
                       receiver_name, receiver_ip, status, timestamp
                FROM transfer_logs 
                ORDER BY timestamp DESC LIMIT ?""",
            (limit,)
        )
        rows = cursor.fetchall()
        return [
            {
                'file_name': r[0],
                'file_size': r[1],
                'sender_name': r[2],
                'sender_ip': r[3],
                'receiver_name': r[4],
                'receiver_ip': r[5],
                'status': r[6],
                'timestamp': r[7]
            }
            for r in rows
        ]
    
    def close(self):
        """Close database connection."""
        self.conn.close()
