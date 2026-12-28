from __future__ import annotations

import pandas as pd

from services.data_normalizer import normalize_isin, normalize_symbol


def search_companies(frame: pd.DataFrame, query: str, search_field: str = "all") -> pd.DataFrame:
    if frame is None or frame.empty or not query:
        return pd.DataFrame()
    query = str(query).strip()
    query_symbol = normalize_symbol(query)
    query_isin = normalize_isin(query)
    fields = []
    for column in frame.columns:
        lower = str(column).lower()
        if search_field == "symbol" and "symbol" not in lower:
            continue
        if search_field == "security_code" and not any(word in lower for word in ("security_code", "security code", "scrip")):
            continue
        if search_field == "isin" and "isin" not in lower:
            continue
        if search_field == "company" and not any(word in lower for word in ("name", "company")):
            continue
        fields.append(column)
    if not fields:
        fields = list(frame.columns)
    mask = pd.Series(False, index=frame.index)
    for column in fields:
        values = frame[column].astype("string").fillna("")
        column_mask = values.str.contains(query, case=False, regex=False)
        if "symbol" in str(column).lower():
            column_mask |= values.map(normalize_symbol).eq(query_symbol)
        if "isin" in str(column).lower():
            column_mask |= values.map(normalize_isin).eq(query_isin)
        mask |= column_mask
    return frame.loc[mask].copy()
