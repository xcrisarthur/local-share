"""Discovery module using mDNS/Zeroconf for LocalShare."""
import socket
import threading
import time
import logging
import platform
import subprocess
from typing import Dict, Callable, List, Optional
from zeroconf import Zeroconf, ServiceInfo, ServiceBrowser, ServiceListener, IPVersion
from config import DISCOVERY_SERVICE_TYPE, DISCOVERY_PORT, APP_NAME, OS_TYPE

# Suppress zeroconf verbose logging
logging.getLogger('zeroconf').setLevel(logging.WARNING)

# Platform detection
IS_MAC = platform.system() == 'Darwin'


class DiscoveredDevice:
    """Represents a discovered peer device."""
    
    def __init__(self, name: str, ip: str, port: int, device_type: str = "unknown"):
        self.name = name
        self.ip = ip
        self.port = port
        self.device_type = device_type  # 'mac', 'windows', 'linux'
        self.online = True
    
    def __repr__(self):
        return f"DiscoveredDevice({self.name} @ {self.ip}:{self.port})"


class DiscoveryService(ServiceListener):
    """mDNS service discovery for LocalShare."""
    
    def __init__(self, user_name: str, on_device_found: Optional[Callable] = None,
                 on_device_removed: Optional[Callable] = None):
        self.user_name = user_name
        self.device_type = OS_TYPE  # 'windows', 'darwin', 'linux'
        self.on_device_found = on_device_found
        self.on_device_removed = on_device_removed
        
        self.zeroconf = Zeroconf()
        self.devices: Dict[str, DiscoveredDevice] = {}
        self.browser: Optional[ServiceBrowser] = None
        self.service_info: Optional[ServiceInfo] = None
        self._running = False
        self._lock = threading.Lock()
    
    def _get_all_local_ips(self) -> List[str]:
        """Get all local IP addresses (for multi-interface systems)."""
        ips = []
        
        # Method 1: Connect to external host (most reliable)
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(2)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if not ip.startswith("127."):
                ips.append(ip)
            s.close()
        except Exception as e:
            logging.debug(f"Method 1 failed: {e}")
        
        # Method 2: Get hostname IP
        try:
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
        except Exception as e:
            logging.debug(f"Method 2 failed: {e}")
        
        # Method 3: For Mac, try to get IP from network interfaces
        if IS_MAC and not ips:
            try:
                # Use ifconfig on Mac
                result = subprocess.run(
                    ['ifconfig'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                for line in result.stdout.split('\n'):
                    if 'inet ' in line and '127.0.0.1' not in line:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part == 'inet' and i + 1 < len(parts):
                                ip = parts[i + 1]
                                if '/' in ip:
                                    ip = ip.split('/')[0]
                                if ip not in ips and not ip.startswith('127.'):
                                    ips.append(ip)
            except Exception as e:
                logging.debug(f"Mac ifconfig method failed: {e}")
        
        # Method 4: Get all interfaces using socket (cross-platform)
        if not ips:
            try:
                import netifaces
                for interface in netifaces.interfaces():
                    addrs = netifaces.ifaddresses(interface)
                    if netifaces.AF_INET in addrs:
                        for addr_info in addrs[netifaces.AF_INET]:
                            ip = addr_info.get('addr')
                            if ip and not ip.startswith('127.') and ip not in ips:
                                ips.append(ip)
            except ImportError:
                pass
            except Exception as e:
                logging.debug(f"netifaces method failed: {e}")
        
        return ips if ips else ["127.0.0.1"]
    
    def get_local_ip(self) -> str:
        """Get primary local IP address."""
        ips = self._get_all_local_ips()
        # Prefer private IP ranges (192.168.x.x, 10.x.x.x, 172.16-31.x.x)
        for ip in ips:
            if ip.startswith(('192.168.', '10.', '172.16.', '172.17.', '172.18.', 
                              '172.19.', '172.20.', '172.21.', '172.22.', '172.23.',
                              '172.24.', '172.25.', '172.26.', '172.27.', '172.28.',
                              '172.29.', '172.30.', '172.31.')):
                return ip
        return ips[0] if ips else "127.0.0.1"
    
    def start(self):
        """Start discovery service with error recovery."""
        if self._running:
            return
        
        max_attempts = 3
        for attempt in range(max_attempts):
            try:
                self._running = True
                
                # Create fresh Zeroconf instance
                if self.zeroconf:
                    try:
                        self.zeroconf.close()
                    except:
                        pass
                
                self.zeroconf = Zeroconf(ip_version=IPVersion.V4Only)
                
                # Register our own service
                local_ip = self.get_local_ip()
                service_name = f"{self.user_name}.{DISCOVERY_SERVICE_TYPE}"
                
                desc = {
                    'name': self.user_name,
                    'os': self.device_type,
                    'version': '1.0'
                }
                
                self.service_info = ServiceInfo(
                    DISCOVERY_SERVICE_TYPE,
                    service_name,
                    addresses=[socket.inet_aton(local_ip)],
                    port=DISCOVERY_PORT,
                    properties=desc,
                    server=f"{self.user_name}.local."
                )
                
                self.zeroconf.register_service(self.service_info)
                print(f"[Discovery] Registered as {self.user_name} @ {local_ip}:{DISCOVERY_PORT}")
                
                # Browse for other services
                self.browser = ServiceBrowser(
                    self.zeroconf, 
                    DISCOVERY_SERVICE_TYPE, 
                    self
                )
                
                return  # Success
                
            except Exception as e:
                print(f"[Discovery] Start attempt {attempt + 1} failed: {e}")
                if attempt < max_attempts - 1:
                    time.sleep(1)
                else:
                    self._running = False
                    raise
    
    def stop(self):
        """Stop discovery service safely."""
        if not self._running:
            return
        
        self._running = False
        
        try:
            if self.browser:
                self.browser.cancel()
                self.browser = None
        except Exception as e:
            print(f"[Discovery] Error stopping browser: {e}")
        
        try:
            if self.service_info and self.zeroconf:
                self.zeroconf.unregister_service(self.service_info)
        except Exception as e:
            print(f"[Discovery] Error unregistering service: {e}")
        
        try:
            if self.zeroconf:
                self.zeroconf.close()
        except Exception as e:
            print(f"[Discovery] Error closing zeroconf: {e}")
        
        self.service_info = None
        print("[Discovery] Stopped")
    
    def update_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        """Called when a service is updated."""
        self.add_service(zc, type_, name)
    
    def remove_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        """Called when a service is removed."""
        with self._lock:
            if name in self.devices:
                device = self.devices.pop(name)
                device.online = False
                print(f"[Discovery] Device left: {device.name}")
                if self.on_device_removed:
                    self.on_device_removed(device)
    
    def add_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        """Called when a new service is found."""
        try:
            # Skip our own service
            if name.startswith(f"{self.user_name}."):
                return
            
            info = zc.get_service_info(type_, name, timeout=2000)
            if not info:
                return
            
            # Parse device info
            device_name = name.split('.')[0]  # Remove service type suffix
            device_os = "unknown"
            
            if info.properties:
                try:
                    props = {k.decode() if isinstance(k, bytes) else k: 
                             v.decode() if isinstance(v, bytes) else v 
                             for k, v in info.properties.items()}
                    device_name = props.get('name', device_name)
                    device_os = props.get('os', 'unknown')
                except:
                    pass
            
            # Get IP address
            ip = "unknown"
            if info.addresses:
                try:
                    ip = socket.inet_ntoa(info.addresses[0])
                except:
                    pass
            else:
                ip = info.server if info.server else "unknown"
            
            device = DiscoveredDevice(
                name=device_name,
                ip=ip,
                port=info.port,
                device_type=device_os
            )
            
            with self._lock:
                # Update if exists, add if new
                self.devices[name] = device
            
            print(f"[Discovery] Device found: {device.name} ({device.device_type}) @ {device.ip}")
            if self.on_device_found:
                self.on_device_found(device)
                
        except Exception as e:
            print(f"[Discovery] Error in add_service: {e}")
    
    def get_online_devices(self) -> List[DiscoveredDevice]:
        """Get list of currently online devices."""
        with self._lock:
            return [d for d in self.devices.values() if d.online]
    
    def set_online_status(self, online: bool):
        """Update online status (re-register or unregister service)."""
        if not self._running:
            return
        
        if online and not self.service_info:
            # Re-register
            self.start()
        elif not online and self.service_info:
            # Unregister but keep browsing
            self.zeroconf.unregister_service(self.service_info)
            self.service_info = None
