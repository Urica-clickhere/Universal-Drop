# 全能传 Universal Drop

只要连着同一个 WiFi，在电脑上点一下，手机立刻收到文件。

LAN file sharing made simple — no app install needed, works via browser.

## Features

- **UDP Auto-Discovery** — Devices on the same LAN find each other automatically, no IP input needed
- **HTTP Browser Access** — Phone scans QR code, opens browser to download/upload files instantly
- **TCP Reliable Transfer** — Large files transfer between desktops without packet loss
- **Text Sharing** — Share clipboard text across devices with one click
- **Zero Config** — No account, no cloud, no internet required

## Quick Start

```bash
# Install
pip install -e .

# Run
python -m universal_drop

# Or with options
universal-drop --port 8080 --dir ~/myshare --name "My PC"
```

A QR code will appear in the terminal. Scan it with your phone camera — the browser opens and you can immediately upload/download files.

## How It Works

```
┌──────────┐   UDP Broadcast   ┌──────────┐
│  Device A │◄────────────────►│  Device B │
│ (Computer)│                   │  (Phone)  │
│           │   HTTP (Browser)  │           │
│  Server ──┼──────────────────►│  Browser  │
│           │                   │           │
│           │   TCP (Files)     │           │
│  Transfer ┼◄─────────────────►│  Transfer │
└──────────┘                   └──────────┘
```

1. **Start** `universal-drop` on your computer
2. **Scan** the QR code with your phone
3. **Upload/Download** files via the web interface
4. **Share text** — paste text on one device, read it on another

## CLI Options

| Option | Description | Default |
|--------|-------------|---------|
| `-p, --port` | HTTP server port | 53000 |
| `-d, --dir` | Shared file directory | ~/UniversalDrop |
| `-n, --name` | Device display name | hostname |
| `--no-qr` | Don't show QR code | false |

## Architecture

- **`network.py`** — UDP broadcast discovery (port 52525)
- **`server.py`** — HTTP server for web UI, file upload/download, text sharing
- **`transfer.py`** — TCP file transfer between devices (port 52526)
- **`qr.py`** — Terminal QR code generation
- **`templates/index.html`** — Responsive web UI

## Requirements

- Python 3.9+
- Same WiFi / LAN network
- No internet needed

## License

MIT
