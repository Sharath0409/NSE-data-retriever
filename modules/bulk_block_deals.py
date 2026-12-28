from __future__ import annotations

import pandas as pd
from retrieval.csv_parser import parse_csv
from services.data_normalizer import normalize_date, normalize_symbol
from services.data_validator import validate_dataframe


def unavailable(category: str = "Bulk & Block Deals") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_block_deals(payload: dict) -> pd.DataFrame:
    data = payload.get("data", []) if isinstance(payload, dict) else []
    frame = pd.DataFrame(data if isinstance(data, list) else [])
    if frame.empty:
        frame = pd.DataFrame([{
            "exchange": "NSE",
            "deal_type": "Block",
            "trade_date": "",
            "status": "No block-deal records currently returned",
            "source_url": "https://www.nseindia.com/market-data/block-deals",
        }])
    else:
        frame["exchange"] = "NSE"
        frame["source_url"] = "https://www.nseindia.com/market-data/block-deals"
    return validate_dataframe(frame)


def _normalize_large_deal_rows(
    records: list[dict],
    deal_type: str,
    as_on_date: str = "",
) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        trade_date = record.get("date") or as_on_date or ""
        rows.append({
            "exchange": "NSE",
            "deal_type": deal_type,
            "trade_date": normalize_date(trade_date),
            "publication_timestamp": str(as_on_date or trade_date).strip(),
            "symbol": normalize_symbol(record.get("symbol", "")),
            "company": str(record.get("name", "")).strip(),
            "client_name": str(record.get("clientName", "")).strip(),
            "buy_sell": str(record.get("buySell", "")).strip(),
            "quantity": record.get("qty", ""),
            "price": record.get("watp", ""),
            "remarks": record.get("remarks", ""),
            "source_url": "https://www.nseindia.com/market-data/large-deals",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_nse_bulk_deals_snapshot(payload: dict) -> pd.DataFrame:
    if not isinstance(payload, dict):
        return pd.DataFrame()
    return _normalize_large_deal_rows(
        payload.get("BULK_DEALS_DATA", []),
        deal_type="Bulk",
        as_on_date=str(payload.get("as_on_date") or "").strip(),
    )


def normalize_nse_block_deals_snapshot(payload: dict) -> pd.DataFrame:
    if not isinstance(payload, dict):
        return pd.DataFrame()
    return _normalize_large_deal_rows(
        payload.get("BLOCK_DEALS_DATA", []),
        deal_type="Block",
        as_on_date=str(payload.get("as_on_date") or "").strip(),
    )


def normalize_nse_deals_csv(content: bytes | str, deal_type: str) -> pd.DataFrame:
    frame = validate_dataframe(parse_csv(content))
    if frame.empty:
        return frame
    rows = []
    for _, record in frame.iterrows():
        trade_date = str(record.get("Date", "")).strip()
        rows.append({
            "exchange": "NSE",
            "deal_type": deal_type,
            "trade_date": normalize_date(trade_date),
            "publication_timestamp": trade_date,
            "symbol": normalize_symbol(record.get("Symbol", "")),
            "company": str(record.get("Security Name", "")).strip(),
            "client_name": str(record.get("Client Name", "")).strip(),
            "buy_sell": str(record.get("Buy/Sell", "")).strip(),
            "quantity": record.get("Quantity Traded", ""),
            "price": record.get("Trade Price / Wght. Avg. Price", ""),
            "remarks": record.get("Remarks", ""),
            "source_url": f"https://nsearchives.nseindia.com/content/equities/{deal_type.lower()}.csv",
        })
    return validate_dataframe(pd.DataFrame(rows))
