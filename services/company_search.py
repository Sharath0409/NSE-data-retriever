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
    exact_mask = pd.Series(False, index=frame.index)
    for column in fields:
        values = frame[column].astype("string").fillna("")
        column_mask = values.str.contains(query, case=False, regex=False)
        if "symbol" in str(column).lower():
            normalized = values.map(normalize_symbol)
            column_mask |= normalized.eq(query_symbol)
            exact_mask |= normalized.eq(query_symbol)
        if "isin" in str(column).lower():
            normalized = values.map(normalize_isin)
            column_mask |= normalized.eq(query_isin)
            exact_mask |= normalized.eq(query_isin)
        if "name" in str(column).lower() or "company" in str(column).lower():
            exact_mask |= values.str.strip().str.casefold().eq(str(query).strip().casefold())
        mask |= column_mask
    matches = frame.loc[exact_mask if exact_mask.any() else mask].copy()
    return matches
