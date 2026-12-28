import pandas as pd
from services.data_normalizer import normalize_date, normalize_isin, normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe

def unavailable(category: str = "Board Meetings") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_board_meetings(records: list[dict]) -> pd.DataFrame:
    rows = []
    for record in records:
        rows.append({
            "exchange": "NSE",
            "company": record.get("sm_name", ""),
            "symbol": normalize_symbol(record.get("bm_symbol")),
            "isin": normalize_isin(record.get("sm_isin")),
            "meeting_date": normalize_date(record.get("bm_date")),
            "purpose": record.get("bm_purpose", ""),
            "description": record.get("bm_desc", ""),
            "document_url": safe_exchange_document_url(record.get("attachment")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_board_meetings(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, record in frame.iterrows():
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("title", "")).rsplit("(", 1)[0].strip(),
            "security_code": str(record.get("title", "")).rsplit("(", 1)[-1].rstrip(")").strip(),
            "meeting_details": record.get("description", ""),
            "publication_date": normalize_date(record.get("pubDate")),
            "document_url": record.get("link", ""),
            "source_url": "https://www.bseindia.com/corporates/board_meeting",
        })
    return validate_dataframe(pd.DataFrame(rows))
