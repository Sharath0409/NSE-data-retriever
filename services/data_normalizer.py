from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlparse


def normalize_symbol(value: object) -> str:
    if value is None:
        return ""
    return re.sub(r"[^A-Z0-9&._-]", "", str(value).strip().upper())


def normalize_isin(value: object) -> str:
    if value is None:
        return ""
    return re.sub(r"[^A-Z0-9]", "", str(value).strip().upper())


def normalize_date(value: object) -> str:
    if value is None or str(value).strip() == "":
        return ""
    text = str(value).strip()
    for fmt in (
        "%d-%b-%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%b-%y",
        "%d %b %Y", "%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M",
        "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S",
    ):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return text


def normalize_numeric(value: object) -> float | int | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"-", "--", "na", "n/a", "null", "none"}:
        return None
    match = re.search(r"[-+]?\d[\d,]*(?:\.\d+)?", text)
    if not match:
        return None
    cleaned = match.group(0).replace(",", "")
    try:
        number = float(cleaned)
    except ValueError:
        return None
    return int(number) if number.is_integer() else number


def safe_exchange_document_url(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    parsed = urlparse(text)
    if parsed.scheme != "https":
        return ""
    if parsed.username or parsed.password:
        return ""
    hostname = (parsed.hostname or "").lower()
    if hostname == "nseindia.com" or hostname.endswith(".nseindia.com"):
        return text
    if hostname == "nseindia.in" or hostname.endswith(".nseindia.in"):
        return text
    if hostname == "bseindia.com" or hostname.endswith(".bseindia.com"):
        return text
    return ""


def clean_exchange_document_url(
    value: object,
    relative_origin: str = "https://www.bseindia.com",
    prefix: str = "",
) -> str:
    """Normalize and restrict a document or source URL to official NSE/BSE HTTPS domains."""
    if value is None:
        return ""
    text = str(value).strip()
    if not text or text.endswith("/null") or text.lower() in {"null", "none", "-"}:
        return ""
    # Reject protocol-relative URLs (e.g. //evil.example/file.pdf).
    if text.startswith("//"):
        return ""
    if text.startswith("/"):
        return safe_exchange_document_url(f"{relative_origin.rstrip('/')}{text}")
    if text.startswith("http://"):
        text = "https://" + text[len("http://"):]
    if text.startswith("https://"):
        return safe_exchange_document_url(text)
    if prefix:
        return safe_exchange_document_url(f"{prefix.rstrip('/')}/{text.lstrip('/')}")
    return safe_exchange_document_url(text)
