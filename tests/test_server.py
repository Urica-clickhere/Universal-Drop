"""Tests for the HTTP server."""

import json
import os
import tempfile
import threading
import time
import urllib.request
import urllib.parse

import pytest

from universal_drop.server import start_server
from universal_drop.network import get_local_ip


@pytest.fixture
def shared_dir():
    with tempfile.TemporaryDirectory() as d:
        yield d


@pytest.fixture
def server(shared_dir):
    srv = start_server(0, shared_dir)  # port 0 = random available port
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.3)
    yield srv
    srv.shutdown()


def get_port(server):
    return server.server_address[1]


def test_index_page(server):
    port = get_port(server)
    resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/")
    assert resp.status == 200
    body = resp.read().decode()
    assert "Universal Drop" in body


def test_file_list_empty(server):
    port = get_port(server)
    resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/files")
    data = json.loads(resp.read())
    assert data["files"] == []


def test_file_list_with_files(server, shared_dir):
    # Create a test file
    test_file = os.path.join(shared_dir, "hello.txt")
    with open(test_file, "w") as f:
        f.write("hello world")

    port = get_port(server)
    resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/files")
    data = json.loads(resp.read())
    assert len(data["files"]) == 1
    assert data["files"][0]["name"] == "hello.txt"
    assert data["files"][0]["size"] == 11


def test_download_file(server, shared_dir):
    test_file = os.path.join(shared_dir, "test.txt")
    with open(test_file, "w") as f:
        f.write("download me")

    port = get_port(server)
    resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/download/test.txt")
    assert resp.read() == b"download me"


def test_text_sharing(server):
    port = get_port(server)

    # Send text
    data = json.dumps({"text": "Hello from test"}).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/text",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    resp = urllib.request.urlopen(req)
    result = json.loads(resp.read())
    assert result["ok"] is True

    # Retrieve texts
    resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/text")
    data = json.loads(resp.read())
    assert len(data["texts"]) == 1
    assert data["texts"][0]["text"] == "Hello from test"


def test_devices_endpoint(server):
    port = get_port(server)
    resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/devices")
    data = json.loads(resp.read())
    assert "devices" in data


def test_get_local_ip():
    ip = get_local_ip()
    assert ip  # Should return something
