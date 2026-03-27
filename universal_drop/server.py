"""HTTP server for file sharing via browser."""

import os
import json
import html
import socket
import datetime
import mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote
from typing import Optional

TEMPLATES_DIR = Path(__file__).parent / "templates"


class DropHandler(BaseHTTPRequestHandler):
    """HTTP request handler for Universal Drop."""

    shared_dir: str = ""
    shared_texts: list = []
    discovery = None

    def log_message(self, format, *args):
        # Suppress default logging
        pass

    def do_GET(self):
        if self.path == "/":
            self._serve_template("index.html")
        elif self.path == "/files":
            self._serve_file_list()
        elif self.path.startswith("/download/"):
            self._serve_download()
        elif self.path == "/text":
            self._serve_texts()
        elif self.path == "/devices":
            self._serve_devices()
        else:
            self._send_error(404, "Not Found")

    def do_POST(self):
        if self.path == "/upload":
            self._handle_upload()
        elif self.path == "/text":
            self._handle_text()
        else:
            self._send_error(404, "Not Found")

    def _serve_template(self, name: str):
        template_path = TEMPLATES_DIR / name
        if not template_path.is_file():
            self._send_error(500, "Template not found")
            return
        content = template_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _serve_file_list(self):
        shared = Path(self.shared_dir)
        files = []
        if shared.is_dir():
            for f in sorted(shared.iterdir()):
                if f.is_file() and not f.name.startswith("."):
                    files.append({"name": f.name, "size": f.stat().st_size})
        self._send_json({"files": files})

    def _serve_download(self):
        filename = unquote(self.path[len("/download/"):])
        # Sanitize: only basename allowed
        filename = Path(filename).name
        filepath = Path(self.shared_dir) / filename
        if not filepath.is_file():
            self._send_error(404, "File not found")
            return

        file_size = filepath.stat().st_size
        mime, _ = mimetypes.guess_type(str(filepath))
        if not mime:
            mime = "application/octet-stream"

        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(file_size))
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()

        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def _serve_texts(self):
        self._send_json({"texts": self.shared_texts[-20:]})

    def _serve_devices(self):
        devices = []
        if self.discovery:
            devices = self.discovery.get_devices()
        self._send_json({"devices": devices})

    def _handle_upload(self):
        content_type = self.headers.get("Content-Type", "")
        if "multipart/form-data" not in content_type:
            self._send_error(400, "Expected multipart/form-data")
            return

        # Parse boundary
        boundary = None
        for part in content_type.split(";"):
            part = part.strip()
            if part.startswith("boundary="):
                boundary = part[len("boundary="):]
                break
        if not boundary:
            self._send_error(400, "No boundary found")
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        boundary_bytes = boundary.encode("utf-8")
        parts = body.split(b"--" + boundary_bytes)

        saved = []
        for part in parts:
            if part in (b"", b"--\r\n", b"--"):
                continue
            # Split headers and content
            header_end = part.find(b"\r\n\r\n")
            if header_end == -1:
                continue
            headers_raw = part[:header_end].decode("utf-8", errors="replace")
            file_data = part[header_end + 4:]
            # Remove trailing \r\n
            if file_data.endswith(b"\r\n"):
                file_data = file_data[:-2]

            # Extract filename
            filename = None
            for line in headers_raw.split("\r\n"):
                if "filename=" in line:
                    # Handle filename="xxx" or filename*=utf-8''xxx
                    start = line.find('filename="')
                    if start != -1:
                        start += len('filename="')
                        end = line.find('"', start)
                        if end != -1:
                            filename = line[start:end]
                    break

            if not filename or not file_data:
                continue

            # Sanitize filename
            filename = Path(filename).name
            if not filename:
                continue

            save_path = Path(self.shared_dir) / filename
            save_path.write_bytes(file_data)
            saved.append(filename)

        self._send_json({"ok": True, "saved": saved})

    def _handle_text(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)
        try:
            data = json.loads(body.decode("utf-8"))
            text = data.get("text", "").strip()
            if text:
                self.shared_texts.append({
                    "text": text,
                    "time": datetime.datetime.now().strftime("%H:%M:%S"),
                })
                # Keep last 50
                if len(self.shared_texts) > 50:
                    self.shared_texts[:] = self.shared_texts[-50:]
                self._send_json({"ok": True})
            else:
                self._send_json({"ok": False, "error": "empty text"})
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_error(400, "Invalid JSON")

    def _send_json(self, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, code: int, message: str):
        body = json.dumps({"error": message}).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_server(port: int, shared_dir: str, discovery=None) -> HTTPServer:
    """Create and return the HTTP server (does not start serving)."""
    Path(shared_dir).mkdir(parents=True, exist_ok=True)
    DropHandler.shared_dir = shared_dir
    DropHandler.shared_texts = []
    DropHandler.discovery = discovery
    server = HTTPServer(("0.0.0.0", port), DropHandler)
    return server
