from __future__ import annotations

import pandas as pd
from services.data_normalizer import normalize_date, normalize_isin, normalize_symbol
from services.data_validator import validate_dataframe


def unavailable(category: str = "Corporate Actions") -> pd.DataFrame:
    return pd.DataFrame([{
        "Status": "Unavailable",
        "Category": category,
        "Message": "No verified public retrieval adapter is available.",
    }])


def parse_corporate_actions_csv(content: str | bytes) -> pd.DataFrame:
    from retrieval.csv_parser import parse_csv

    frame = validate_dataframe(parse_csv(content))
    if frame.empty:
        return frame
    column_aliases = {
        "symbol": ("symbol", "security", "scrip", "ticker symbol", "security code"),
        "action": ("purpose", "subject", "action", "series"),
        "announcement_date": ("announcement date", "anndate", "notice date"),
        "ex_date": ("ex date", "ex-date", "ex_date"),
        "record_date": ("record date", "record_date"),
        "payment_date": ("payment date", "payment_date"),
    }
    normalized = pd.DataFrame(index=frame.index)
    for target, aliases in column_aliases.items():
        source = next(
            (column for column in frame.columns if str(column).strip().lower() in aliases),
            None,
        )
        if source is not None:
            values = frame[source]
            if target == "symbol":
                values = values.map(normalize_symbol)
            elif target in {"announcement_date", "ex_date", "record_date", "payment_date"}:
                values = values.map(normalize_date)
            normalized[target] = values
    if not normalized.empty:
        return normalize_corporate_actions(normalized)
    return pd.DataFrame()


def normalize_corporate_actions(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None:
        return pd.DataFrame()
    return validate_dataframe(frame)


def normalize_nse_corporate_actions(records: list[dict]) -> pd.DataFrame:
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        rows.append({
            "exchange": "NSE",
            "company": record.get("comp", ""),
            "symbol": normalize_symbol(record.get("symbol")),
            "isin": normalize_isin(record.get("isin")),
            "series": record.get("series", ""),
            "action": record.get("subject", ""),
            "announcement_date": normalize_date(record.get("caBroadcastDate")),
            "ex_date": normalize_date(record.get("exDate")),
            "record_date": normalize_date(record.get("recDate")),
            "payment_date": normalize_date(record.get("ndEndDate")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-actions",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_corporate_actions(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, record in frame.iterrows():
        title = str(record.get("title", ""))
        description = str(record.get("description", ""))
        rows.append({
            "exchange": "BSE",
            "company": title.rsplit("(", 1)[0].strip(),
            "security_code": title.rsplit("(", 1)[-1].rstrip(")").strip(),
            "action": description,
            "announcement_date": normalize_date(record.get("pubDate")),
            "ex_date": "",
            "record_date": "",
            "source_url": str(record.get("link", "")),
        })
    return validate_dataframe(pd.DataFrame(rows))
