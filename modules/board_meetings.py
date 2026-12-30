from __future__ import annotations

import pandas as pd
from services.data_normalizer import normalize_date, normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe


def _clean_doc_url(value: object) -> str:
    text = str(value or "").strip()
    if not text or text.endswith("/null") or text.lower() in {"null", "none", "-"}:
        return ""
    if text.startswith("/"):
        return f"https://www.bseindia.com{text}"
    if text.startswith("http://"):
        text = "https://" + text[len("http://"):]
    return safe_exchange_document_url(text)


def unavailable(category: str = "Board Meetings") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_board_meetings(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        rows.append({
            "exchange": "NSE",
            "company": record.get("sm_name", ""),
            "symbol": normalize_symbol(record.get("bm_symbol", "")),
            "isin": record.get("sm_isin", ""),
            "meeting_date": normalize_date(record.get("bm_date")),
            "purpose": record.get("bm_purpose", ""),
            "description": record.get("bm_desc", ""),
            "publication_timestamp": str(record.get("sysTime") or record.get("bm_timestamp") or "").strip(),
            "document_url": _clean_doc_url(record.get("attachment", "")),
            "ixbrl_url": _clean_doc_url(record.get("ixbrl", "")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-board-meetings",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_board_meetings_api(payload: dict) -> pd.DataFrame:
    table = payload.get("Table", []) if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
    if not isinstance(table, list):
        return pd.DataFrame()
    rows = []
    for record in table:
        if not isinstance(record, dict):
            continue
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("LONG_NAME") or record.get("Short_name") or "").strip(),
            "security_code": str(record.get("scrip_code", "")).strip(),
            "meeting_date": normalize_date(record.get("meeting_date")),
            "purpose": str(record.get("Purpose_name", "")).strip(),
            # BSE BoardMeeting API returns meeting date in `tm`, not filing publication timestamp.
            "publication_timestamp": "",
            "source_url": "https://www.bseindia.com/corporates/board_meeting.aspx",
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
            "publication_timestamp": str(record.get("pubDate", "") or "").strip(),
            "document_url": _clean_doc_url(record.get("link", "")),
            "source_url": "https://www.bseindia.com/corporates/board_meeting",
        })
    return validate_dataframe(pd.DataFrame(rows))
