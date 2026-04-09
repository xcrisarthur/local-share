"""Network module for file transfer in LocalShare."""
import os
import sys
import socket
import threading
import struct
import json
import hashlib
import time
import platform
from typing import Callable, Optional, Dict
from datetime import datetime
from pathlib import Path
from config import FILE_TRANSFER_PORT, BUFFER_SIZE

# Platform detection
IS_MAC = platform.system() == 'Darwin'


# Larger buffer for better performance
CHUNK_SIZE = 65536  # 64KB chunks for large files
MAX_RETRIES = 3
TIMEOUT_SECONDS = 60
TRANSFER_TIMEOUT = 300  # 5 minutes for large files


class FileTransferServer:
    """TCP server for receiving files."""
    
    def __init__(self, user_name: str, on_transfer_start: Optional[Callable] = None,
                 on_transfer_progress: Optional[Callable] = None,
                 on_transfer_complete: Optional[Callable] = None):
        self.user_name = user_name
        self.on_transfer_start = on_transfer_start
        self.on_transfer_progress = on_transfer_progress
        self.on_transfer_complete = on_transfer_complete
        
        self.server_socket: Optional[socket.socket] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
        # Get appropriate save directory for platform
        self.save_directory = self._get_save_directory()
        self._ensure_save_directory()
    
    def _get_save_directory(self) -> str:
        """Get appropriate downloads directory for platform."""
        home = Path.home()
        
        if IS_MAC:
            # Mac: ~/Downloads/LocalShare
            return str(home / "Downloads" / "LocalShare")
        else:
            # Windows: C:\Users\<user>\Downloads\LocalShare
            return str(home / "Downloads" / "LocalShare")
    
    def _ensure_save_directory(self):
        """Ensure save directory exists with proper permissions."""
        try:
            os.makedirs(self.save_directory, exist_ok=True)
            # Verify we can write to it
            test_file = os.path.join(self.save_directory, ".write_test")
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
        except PermissionError:
            # Fallback to user home if Downloads not writable
            fallback = os.path.join(Path.home(), "LocalShare_Received")
            os.makedirs(fallback, exist_ok=True)
            self.save_directory = fallback
            print(f"[Network] Using fallback directory: {fallback}")
        except Exception as e:
            print(f"[Network] Warning: Could not create save directory: {e}")
    
    def start(self):
        """Start the file transfer server."""
        if self._running:
            return
        
        self._running = True
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            self.server_socket.bind(("0.0.0.0", FILE_TRANSFER_PORT))
            self.server_socket.listen(5)
            print(f"[Network] File server listening on port {FILE_TRANSFER_PORT}")
            
            self._thread = threading.Thread(target=self._accept_loop, daemon=True)
            self._thread.start()
        except Exception as e:
            print(f"[Network] Failed to start server: {e}")
            self._running = False
    
    def stop(self):
        """Stop the file transfer server."""
        self._running = False
        if self.server_socket:
            self.server_socket.close()
    
    def _accept_loop(self):
        """Accept incoming connections."""
        while self._running:
            try:
                self.server_socket.settimeout(1.0)
                client, address = self.server_socket.accept()
                threading.Thread(
                    target=self._handle_client, 
                    args=(client, address),
                    daemon=True
                ).start()
            except socket.timeout:
                continue
            except Exception as e:
                if self._running:
                    print(f"[Network] Accept error: {e}")
    
    def _receive_all(self, sock: socket.socket, length: int, timeout: int = 30) -> bytes:
        """Receive exact number of bytes with timeout."""
        sock.settimeout(timeout)
        data = b''
        while len(data) < length:
            try:
                chunk = sock.recv(min(CHUNK_SIZE, length - len(data)))
                if not chunk:
                    raise ConnectionError("Connection closed unexpectedly")
                data += chunk
            except socket.timeout:
                raise TimeoutError(f"Timeout receiving data ({len(data)}/{length} bytes)")
        return data

    def _handle_client(self, client: socket.socket, address: tuple):
        """Handle incoming file transfer with improved reliability."""
        temp_path = None
        try:
            client.settimeout(TIMEOUT_SECONDS)
            
            # Receive header length
            header_len_bytes = self._receive_all(client, 4, 10)
            header_len = struct.unpack('!I', header_len_bytes)[0]
            
            # Receive header data
            header_data = self._receive_all(client, header_len, 10).decode('utf-8')
            header = json.loads(header_data)
            
            sender_name = header.get('sender_name', 'Unknown')
            file_name = header.get('file_name', 'unnamed')
            file_size = header.get('file_size', 0)
            expected_hash = header.get('file_hash', None)
            
            print(f"[Network] Receiving {file_name} ({file_size} bytes) from {sender_name}")
            
            if self.on_transfer_start:
                self.on_transfer_start(sender_name, address[0], file_name, file_size)
            
            # Prepare save path with timestamp to avoid conflicts
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name, ext = os.path.splitext(file_name)
            safe_name = f"{name}_{timestamp}{ext}"
            save_path = os.path.join(self.save_directory, safe_name)
            temp_path = save_path + ".tmp"
            
            # Ensure directory exists
            os.makedirs(self.save_directory, exist_ok=True)
            
            # Receive file data with larger chunks
            received = 0
            hasher = hashlib.md5()
            last_progress_update = 0
            
            with open(temp_path, 'wb') as f:
                client.settimeout(TRANSFER_TIMEOUT)
                while received < file_size:
                    to_read = min(CHUNK_SIZE, file_size - received)
                    chunk = client.recv(to_read)
                    if not chunk:
                        raise ConnectionError(f"Connection lost at {received}/{file_size} bytes")
                    
                    f.write(chunk)
                    hasher.update(chunk)
                    received += len(chunk)
                    
                    # Update progress every 5%
                    if self.on_transfer_progress and file_size > 0:
                        progress = (received / file_size) * 100
                        if progress - last_progress_update >= 5:
                            self.on_transfer_progress(file_name, progress)
                            last_progress_update = progress
            
            # Verify hash if provided
            file_hash = hasher.hexdigest()
            hash_match = (expected_hash is None) or (file_hash == expected_hash)
            
            success = (received == file_size) and hash_match
            
            if success:
                os.rename(temp_path, save_path)
            else:
                if temp_path and os.path.exists(temp_path):
                    os.remove(temp_path)
                if not hash_match:
                    raise ValueError(f"File hash mismatch: expected {expected_hash}, got {file_hash}")
            
            if self.on_transfer_complete:
                self.on_transfer_complete(
                    sender_name, address[0], file_name, file_size,
                    success, save_path if success else ""
                )
            
            # Send acknowledgment
            response = {
                'success': success,
                'received': received,
                'hash_match': hash_match
            }
            response_data = json.dumps(response).encode('utf-8')
            client.sendall(struct.pack('!I', len(response_data)))
            client.sendall(response_data)
            
            status = "Success" if success else "Failed"
            hash_info = f" (hash OK)" if hash_match else " (hash FAIL)"
            print(f"[Network] {status}: {save_path}{hash_info}")
            
        except Exception as e:
            print(f"[Network] Transfer error: {e}")
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except:
                    pass
            if self.on_transfer_complete:
                self.on_transfer_complete(
                    "Unknown", address[0], "unknown", 0, False, ""
                )
        finally:
            try:
                client.close()
            except:
                pass


class FileTransferClient:
    """TCP client for sending files with retry and resume support."""
    
    def __init__(self, on_progress: Optional[Callable] = None):
        self.on_progress = on_progress
    
    def _calculate_hash(self, file_path: str) -> str:
        """Calculate MD5 hash of file for integrity check."""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def _send_file_internal(self, file_path: str, target_ip: str, target_name: str,
                           sender_name: str) -> Dict:
        """Internal file send with full error handling."""
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        
        # Calculate hash before sending
        file_hash = self._calculate_hash(file_path)
        
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(TIMEOUT_SECONDS)
            sock.connect((target_ip, FILE_TRANSFER_PORT))
            
            # Send header with hash
            header = {
                'sender_name': sender_name,
                'file_name': file_name,
                'file_size': file_size,
                'file_hash': file_hash,
                'timestamp': datetime.now().isoformat()
            }
            header_data = json.dumps(header).encode('utf-8')
            sock.sendall(struct.pack('!I', len(header_data)))
            sock.sendall(header_data)
            
            # Send file data with larger chunks
            sent = 0
            last_progress = 0
            sock.settimeout(TRANSFER_TIMEOUT)
            
            with open(file_path, 'rb') as f:
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    sock.sendall(chunk)
                    sent += len(chunk)
                    
                    if self.on_progress and file_size > 0:
                        progress = (sent / file_size) * 100
                        if progress - last_progress >= 5:  # Update every 5%
                            self.on_progress(file_name, progress)
                            last_progress = progress
            
            # Receive response
            response_len_data = sock.recv(4)
            if len(response_len_data) < 4:
                raise ConnectionError("Failed to receive response length")
            
            response_len = struct.unpack('!I', response_len_data)[0]
            response_data = b''
            while len(response_data) < response_len:
                chunk = sock.recv(min(CHUNK_SIZE, response_len - len(response_data)))
                if not chunk:
                    break
                response_data += chunk
            
            response = json.loads(response_data.decode('utf-8'))
            
            return {
                'success': response.get('success', False) and sent == file_size,
                'sent': sent,
                'file_size': file_size,
                'hash_match': response.get('hash_match', True)
            }
            
        finally:
            if sock:
                try:
                    sock.close()
                except:
                    pass
    
    def send_file(self, file_path: str, target_ip: str, target_name: str,
                  sender_name: str, timeout: int = 30) -> Dict:
        """Send a file to target device with retries."""
        if not os.path.exists(file_path):
            return {'success': False, 'error': 'File not found'}
        
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                if attempt > 0:
                    print(f"[Network] Retry attempt {attempt + 1}/{MAX_RETRIES}...")
                    time.sleep(1)  # Wait before retry
                
                result = self._send_file_internal(
                    file_path, target_ip, target_name, sender_name
                )
                
                if result['success']:
                    return result
                
                last_error = "Transfer failed on remote side"
                
            except socket.timeout:
                last_error = f"Connection timeout (attempt {attempt + 1})"
                print(f"[Network] Timeout on attempt {attempt + 1}")
            except ConnectionRefusedError:
                last_error = f"Connection refused - is receiver online? (attempt {attempt + 1})"
                print(f"[Network] Connection refused on attempt {attempt + 1}")
            except Exception as e:
                last_error = str(e)
                print(f"[Network] Error on attempt {attempt + 1}: {e}")
        
        return {
            'success': False,
            'error': f"Failed after {MAX_RETRIES} attempts. Last error: {last_error}",
            'attempts': MAX_RETRIES
        }
