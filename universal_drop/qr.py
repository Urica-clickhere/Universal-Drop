"""QR code generation for terminal display."""


def generate_qr_terminal(url: str) -> str:
    """Generate a QR code as a string for terminal display using block characters."""
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.make(fit=True)
        matrix = qr.get_matrix()
    except ImportError:
        # Fallback: simple text-based QR using segno if available, or just URL
        try:
            import segno
            qr = segno.make(url)
            buf = []
            # Use segno's text representation
            import io
            sio = io.StringIO()
            qr.terminal(out=sio)
            return sio.getvalue()
        except ImportError:
            return f"[QR library not installed. Visit: {url}]"

    # Convert matrix to Unicode block characters (2 rows per line)
    lines = []
    rows = len(matrix)
    cols = len(matrix[0]) if rows > 0 else 0

    for r in range(0, rows, 2):
        line = []
        for c in range(cols):
            top = matrix[r][c] if r < rows else False
            bottom = matrix[r + 1][c] if r + 1 < rows else False
            if top and bottom:
                line.append("\u2588")      # Full block
            elif top and not bottom:
                line.append("\u2580")      # Upper half block
            elif not top and bottom:
                line.append("\u2584")      # Lower half block
            else:
                line.append(" ")
        lines.append("".join(line))

    return "\n".join(lines)
