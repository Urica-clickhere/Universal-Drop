"""Main entry point: python -m universal_drop"""

import argparse
import os
import signal
import socket
import sys
import threading
from pathlib import Path

from .network import get_local_ip, DeviceDiscovery
from .server import start_server
from .transfer import FileReceiver
from .qr import generate_qr_terminal


def main():
    parser = argparse.ArgumentParser(
        prog="universal-drop",
        description="全能传 Universal Drop - LAN file sharing",
    )
    parser.add_argument(
        "-p", "--port", type=int, default=53000,
        help="HTTP server port (default: 53000)",
    )
    parser.add_argument(
        "-d", "--dir", type=str, default=None,
        help="Shared directory (default: ~/UniversalDrop)",
    )
    parser.add_argument(
        "-n", "--name", type=str, default=None,
        help="Device name for discovery",
    )
    parser.add_argument(
        "--no-qr", action="store_true",
        help="Don't display QR code",
    )
    args = parser.parse_args()

    # Shared directory
    shared_dir = args.dir or os.path.join(str(Path.home()), "UniversalDrop")
    os.makedirs(shared_dir, exist_ok=True)

    # Device name
    device_name = args.name or socket.gethostname()

    # Get LAN IP
    local_ip = get_local_ip()
    url = f"http://{local_ip}:{args.port}"

    # Start UDP discovery
    discovery = DeviceDiscovery(device_name, args.port)
    discovery.start()

    # Start TCP file receiver
    receiver = FileReceiver(
        shared_dir,
        on_receive=lambda path, ip: print(f"  Received: {path} from {ip}"),
    )
    receiver.start()

    # Start HTTP server
    server = start_server(args.port, shared_dir, discovery)

    # Print banner
    print()
    print("  ╔══════════════════════════════════════════╗")
    print("  ║      全能传 Universal Drop               ║")
    print("  ╚══════════════════════════════════════════╝")
    print()
    print(f"  Device:  {device_name}")
    print(f"  LAN IP:  {local_ip}")
    print(f"  URL:     {url}")
    print(f"  Shared:  {shared_dir}")
    print()

    if not args.no_qr:
        print("  Scan QR code to connect:")
        print()
        qr_text = generate_qr_terminal(url)
        for line in qr_text.split("\n"):
            print(f"    {line}")
        print()

    print("  Open the URL above on your phone browser.")
    print("  Press Ctrl+C to stop.")
    print()

    # Graceful shutdown
    def shutdown(sig, frame):
        print("\n  Shutting down...")
        discovery.stop()
        receiver.stop()
        server.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Serve forever
    server.serve_forever()


if __name__ == "__main__":
    main()
