"""Security helpers: encryption, redaction, SSRF checks."""

import ipaddress
import re
from typing import Optional
from urllib.parse import urlparse

from cryptography.fernet import Fernet
from app.core.config import get_settings


def get_fernet() -> Fernet:
    """Derive a Fernet key from the configured encryption_key."""
    key = get_settings().encryption_key.encode()
    # Ensure 32 url-safe base64-encoded bytes; pad/truncate for demo
    import base64, hashlib
    digest = hashlib.sha256(key).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str) -> str:
    return get_fernet().encrypt(plaintext.encode()).decode()


def decrypt_secret(token: str) -> str:
    return get_fernet().decrypt(token.encode()).decode()


def redact_secrets(text: str) -> str:
    """Redact common secret patterns from logs."""
    patterns = [
        (r"(api[_-]?key|token|secret|password)[=:]\s*['\"]?[A-Za-z0-9_\-]{8,}", r"\1=***REDACTED***"),
        (r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", "Bearer ***REDACTED***"),
        (r"sk-[A-Za-z0-9]{20,}", "sk-***REDACTED***"),
    ]
    for pat, repl in patterns:
        text = re.sub(pat, repl, text, flags=re.IGNORECASE)
    return text


def is_safe_url(url: str, allow_private: bool = False) -> tuple[bool, Optional[str]]:
    """
    Basic SSRF protection.
    Returns (is_safe, reason).
    """
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False, "Only http/https allowed"
        host = parsed.hostname
        if not host:
            return False, "Missing hostname"
        # Block obvious localhost / metadata
        blocked_hosts = {
            "localhost", "127.0.0.1", "0.0.0.0",
            "metadata.google.internal", "169.254.169.254",
        }
        if host.lower() in blocked_hosts and not allow_private:
            return False, f"Blocked host: {host}"
        # Private IP ranges
        try:
            ip = ipaddress.ip_address(host)
            if not allow_private and (ip.is_private or ip.is_loopback or ip.is_link_local):
                return False, f"Private/loopback IP not allowed: {host}"
        except ValueError:
            pass  # hostname, not IP
        return True, None
    except Exception as e:
        return False, str(e)
