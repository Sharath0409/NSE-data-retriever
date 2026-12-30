from __future__ import annotations

import pandas as pd

from retrieval.csv_parser import parse_csv
from services.data_normalizer import clean_exchange_document_url, normalize_isin, normalize_symbol
from services.data_validator import validate_dataframe


def parse_nse_equity_master(content: bytes) -> pd.DataFrame:
    frame = validate_dataframe(parse_csv(content))
    if frame.empty:
        return frame
    symbol_column = next((c for c in frame.columns if c.lower() in {"symbol", "nse symbol"}), None)
    isin_column = next((c for c in frame.columns if "isin" in c.lower()), None)
    name_column = next((c for c in frame.columns if "name" in c.lower()), None)
    if symbol_column:
        frame[symbol_column] = frame[symbol_column].map(normalize_symbol)
    if isin_column:
        frame[isin_column] = frame[isin_column].map(normalize_isin)
    if name_column:
        frame[name_column] = frame[name_column].astype(str).str.strip()
    return frame


def parse_bse_equity_master(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list) or not records:
        return pd.DataFrame()
    rows = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        rows.append({
            "exchange": "BSE",
            "SECURITY_CODE": str(rec.get("SCRIP_CD", "")).strip(),
            "SYMBOL": normalize_symbol(rec.get("scrip_id", "")),
            "NAME OF COMPANY": str(rec.get("Scrip_Name", "")).strip(),
            "ISIN NUMBER": normalize_isin(rec.get("ISIN_NUMBER", "")),
            "GROUP": str(rec.get("GROUP", "")).strip(),
            "FACE VALUE": str(rec.get("FACE_VALUE", "")).strip(),
            "STATUS": str(rec.get("Status", "")).strip(),
            "SEGMENT": str(rec.get("Segment", "")).strip(),
            "MARKET CAP (CR)": str(rec.get("Mktcap", "")).strip(),
            "SOURCE_URL": clean_exchange_document_url(rec.get("NSURL")),
        })
    return validate_dataframe(pd.DataFrame(rows))
