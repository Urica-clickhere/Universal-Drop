"""TCP file transfer for reliable large file sending between devices."""

import socket
import struct
import os
import json
import threading
from pathlib import Path
from typing import Optional, Callable

TRANSFER_PORT = 52526
CHUNK_SIZE = 65536


class FileReceiver:
    """TCP server that receives files from other Universal Drop instances."""

    def __init__(self, save_dir: str, on_receive: Optional[Callable] = None):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.on_receive = on_receive
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _serve(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.settimeout(2)
        server.bind(("0.0.0.0", TRANSFER_PORT))
        server.listen(5)
        while self._running:
            try:
                conn, addr = server.accept()
                threading.Thread(
                    target=self._handle_connection,
                    args=(conn, addr),
                    daemon=True,
                ).start()
            except socket.timeout:
                continue
        server.close()

    def _handle_connection(self, conn: socket.socket, addr):
        try:
            # Read header length (4 bytes, big-endian)
            header_len_data = self._recv_exact(conn, 4)
            if not header_len_data:
                return
            header_len = struct.unpack(">I", header_len_data)[0]

            # Read header JSON
            header_data = self._recv_exact(conn, header_len)
            if not header_data:
                return
            header = json.loads(header_data.decode("utf-8"))

            filename = Path(header["filename"]).name  # sanitize
            filesize = header["filesize"]

            # Receive file data
            save_path = self.save_dir / filename
            received = 0
            with open(save_path, "wb") as f:
                while received < filesize:
                    chunk_size = min(CHUNK_SIZE, filesize - received)
                    data = self._recv_exact(conn, chunk_size)
                    if not data:
                        break
                    f.write(data)
                    received += len(data)

            # Send ACK
            conn.sendall(b"OK")

            if self.on_receive:
                self.on_receive(str(save_path), addr[0])
        except (OSError, json.JSONDecodeError, KeyError, struct.error):
            pass
        finally:
            conn.close()

    @staticmethod
    def _recv_exact(conn: socket.socket, n: int) -> Optional[bytes]:
        data = bytearray()
        while len(data) < n:
            chunk = conn.recv(n - len(data))
            if not chunk:
                return None
            data.extend(chunk)
        return bytes(data)


def send_file(target_ip: str, filepath: str, port: int = TRANSFER_PORT) -> bool:
    """Send a file to another Universal Drop instance via TCP."""
    filepath = Path(filepath)
    if not filepath.is_file():
        return False

    header = json.dumps({
        "filename": filepath.name,
        "filesize": filepath.stat().st_size,
    }).encode("utf-8")

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(30)
        sock.connect((target_ip, port))

        # Send header length + header
        sock.sendall(struct.pack(">I", len(header)))
        sock.sendall(header)

        # Send file data
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                sock.sendall(chunk)

        # Wait for ACK
        ack = sock.recv(2)
        sock.close()
        return ack == b"OK"
    except OSError:
        return False
