import os
from urllib.parse import quote
import qrcode


def create_event_qr(event_name: str, base_url: str = "http://localhost:8501") -> str:
    """Generate and save a QR code PNG for the given event name."""
    os.makedirs("qrcodes", exist_ok=True)
    url = f"{base_url.rstrip('/')}/?event={quote(event_name)}"
    img = qrcode.make(url)
    qr_path = os.path.join("qrcodes", f"{event_name}.png")
    img.save(qr_path)
    return qr_path
