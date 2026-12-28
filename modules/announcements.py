import pandas as pd
from services.data_normalizer import normalize_date, normalize_isin, normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe

def unavailable(category: str = "Company Announcements") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_announcements(records: list[dict]) -> pd.DataFrame:
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        rows.append({
            "exchange": "NSE",
            "company": record.get("sm_name", ""),
            "symbol": normalize_symbol(record.get("symbol")),
            "isin": normalize_isin(record.get("sm_isin")),
            "announcement_date": normalize_date(record.get("an_dt", record.get("dt"))),
            "subject": record.get("desc", ""),
            "description": record.get("attchmntText", ""),
            "document_url": safe_exchange_document_url(record.get("attchmntFile")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-announcements",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_announcements(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, record in frame.iterrows():
        title = str(record.get("title", ""))
        rows.append({
            "exchange": "BSE",
            "company": title.rsplit("(", 1)[0].strip(),
            "security_code": title.rsplit("(", 1)[-1].rstrip(")").strip(),
            "announcement_date": normalize_date(record.get("pubDate")),
            "subject": record.get("description", ""),
            "description": record.get("description", ""),
            "document_url": record.get("link", ""),
            "source_url": "https://www.bseindia.com/corporates/ann.html",
        })
    return validate_dataframe(pd.DataFrame(rows))
