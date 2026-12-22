from __future__ import annotations

import re
from datetime import datetime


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
    for fmt in ("%d-%b-%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%b-%y", "%d %b %Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return text
