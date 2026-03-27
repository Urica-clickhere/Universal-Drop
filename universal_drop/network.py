"""Network utilities: get local IP and UDP broadcast discovery."""

import socket
import json
import threading
import time
from typing import Optional


def get_local_ip() -> str:
    """Get the local IP address on the LAN."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


BROADCAST_PORT = 52525
DISCOVERY_MSG_PREFIX = b"UNIVERSAL_DROP:"


class DeviceDiscovery:
    """UDP broadcast-based LAN device discovery."""

    def __init__(self, device_name: str, http_port: int):
        self.device_name = device_name
        self.http_port = http_port
        self.local_ip = get_local_ip()
        self.discovered_devices: dict[str, dict] = {}
        self._running = False
        self._broadcast_thread: Optional[threading.Thread] = None
        self._listen_thread: Optional[threading.Thread] = None

    def start(self):
        self._running = True
        self._broadcast_thread = threading.Thread(target=self._broadcast_loop, daemon=True)
        self._listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._broadcast_thread.start()
        self._listen_thread.start()

    def stop(self):
        self._running = False

    def _make_message(self) -> bytes:
        payload = json.dumps({
            "name": self.device_name,
            "ip": self.local_ip,
            "port": self.http_port,
        })
        return DISCOVERY_MSG_PREFIX + payload.encode("utf-8")

    def _broadcast_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(1)
        msg = self._make_message()
        while self._running:
            try:
                sock.sendto(msg, ("255.255.255.255", BROADCAST_PORT))
            except OSError:
                pass
            time.sleep(3)
        sock.close()

    def _listen_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(2)
        try:
            sock.bind(("", BROADCAST_PORT))
        except OSError:
            return
        while self._running:
            try:
                data, addr = sock.recvfrom(1024)
                if data.startswith(DISCOVERY_MSG_PREFIX):
                    payload = json.loads(data[len(DISCOVERY_MSG_PREFIX):].decode("utf-8"))
                    if payload["ip"] != self.local_ip:
                        self.discovered_devices[payload["ip"]] = {
                            "name": payload["name"],
                            "ip": payload["ip"],
                            "port": payload["port"],
                            "last_seen": time.time(),
                        }
            except socket.timeout:
                continue
            except (OSError, json.JSONDecodeError):
                continue
        sock.close()

    def get_devices(self) -> list[dict]:
        """Return list of recently discovered devices (seen in last 15s)."""
        now = time.time()
        return [
            d for d in self.discovered_devices.values()
            if now - d["last_seen"] < 15
        ]
