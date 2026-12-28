from __future__ import annotations

from io import StringIO

import pandas as pd


def parse_csv(content: str | bytes, encoding: str = "utf-8-sig") -> pd.DataFrame:
    if not content:
        return pd.DataFrame()
    try:
        if isinstance(content, bytes):
            text = content.decode(encoding)
        else:
            text = content
        if not text.strip():
            return pd.DataFrame()
        return pd.read_csv(StringIO(text))
    except (UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise ValueError("Invalid CSV response.") from exc


def parse_csv_bytes(content: bytes) -> pd.DataFrame:
    return parse_csv(content)
