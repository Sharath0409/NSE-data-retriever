from __future__ import annotations

from retrieval.csv_parser import parse_csv
from services.data_normalizer import normalize_isin, normalize_symbol
from services.data_validator import validate_dataframe


def parse_nse_equity_master(content: bytes):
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
