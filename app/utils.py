import io
import re
import secrets
import string
import segno
from urllib.parse import urlparse

SAFE_CHARS = string.ascii_letters + string.digits

def generate_code(length: int = 6) -> str:
    return "".join(secrets.choice(SAFE_CHARS) for _ in range(length))

def sanitize_code(code: str) -> str:
    return re.sub(r"[^a-zA-Z0-9-_]", "", code.strip())

def validate_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False

def generate_qr_svg(url: str) -> str:
    qr = segno.make(url, error="m")
    out = io.StringIO()
    qr.save(out, kind="svg", scale=5, dark="#1e293b", light="#ffffff")
    return out.getvalue()
