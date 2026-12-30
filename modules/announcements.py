from __future__ import annotations

import pandas as pd
from services.data_normalizer import normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe


def _clean_doc_url(value: object, bse_prefix: str = "") -> str:
    text = str(value or "").strip()
    if not text or text.endswith("/null") or text.lower() in {"null", "none", "-"}:
        return ""
    if text.startswith("http://"):
        text = "https://" + text[len("http://"):]
    if text.startswith("https://"):
        return safe_exchange_document_url(text)
    if text.startswith("/"):
        return safe_exchange_document_url(f"https://www.bseindia.com{text}")
    if bse_prefix:
        return safe_exchange_document_url(f"{bse_prefix}/{text}")
    return safe_exchange_document_url(text)


def unavailable(category: str = "Company Announcements") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_announcements(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        pub_ts = str(record.get("exchdisstime") or record.get("an_dt") or record.get("dt") or "").strip()
        rows.append({
            "exchange": "NSE",
            "company": record.get("sm_name", ""),
            "symbol": normalize_symbol(record.get("symbol")),
            "isin": record.get("sm_isin", ""),
            "announcement_date": record.get("an_dt", record.get("dt", "")),
            "publication_timestamp": pub_ts,
            "category": record.get("desc", ""),
            "subject": record.get("desc", ""),
            "description": record.get("attchmntText", ""),
            "document_url": _clean_doc_url(record.get("attchmntFile", "")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-announcements",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_announcements_api(payload: dict) -> pd.DataFrame:
    table = payload.get("Table", []) if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
    if not isinstance(table, list):
        return pd.DataFrame()
    rows = []
    for record in table:
        if not isinstance(record, dict):
            continue
        att_name = str(record.get("ATTACHMENTNAME") or "").strip()
        pub_ts = str(record.get("DissemDT") or record.get("DT_TM") or record.get("NEWS_DT") or "").strip()
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("SLONGNAME", "")).strip(),
            "security_code": str(record.get("SCRIP_CD", "")).strip(),
            "announcement_date": str(record.get("NEWS_DT") or record.get("DT_TM") or "").strip(),
            "publication_timestamp": pub_ts,
            "category": str(record.get("CATEGORYNAME", "")).strip(),
            "subcategory": str(record.get("SUBCATNAME", "")).strip(),
            "subject": str(record.get("NEWSSUB") or record.get("HEADLINE") or "").strip(),
            "description": str(record.get("MORE") or record.get("HEADLINE") or "").strip(),
            "document_url": _clean_doc_url(att_name, bse_prefix="https://www.bseindia.com/xml-data/corpfiling/AttachLive"),
            "source_url": str(record.get("NSURL") or "https://www.bseindia.com/corporates/ann.html").strip(),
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
            "announcement_date": record.get("pubDate", ""),
            "publication_timestamp": str(record.get("pubDate", "") or "").strip(),
            "subject": record.get("description", ""),
            "description": record.get("description", ""),
            "document_url": _clean_doc_url(record.get("link", "")),
            "source_url": "https://www.bseindia.com/corporates/ann.html",
        })
    return validate_dataframe(pd.DataFrame(rows))
