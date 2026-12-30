from __future__ import annotations

import pandas as pd
from services.data_normalizer import normalize_date, safe_exchange_document_url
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


def unavailable(category: str = "Annual Reports") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_annual_reports(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        pub_ts = str(record.get("disseminationDateTime") or record.get("broadcast_dttm") or "").strip()
        rows.append({
            "exchange": "NSE",
            "company": record.get("companyName", ""),
            "financial_year": f"{record.get('fromYr', '')}-{record.get('toYr', '')}",
            "submission_type": record.get("submission_type", ""),
            "broadcast_date": normalize_date(record.get("broadcast_dttm")),
            "publication_timestamp": pub_ts,
            "file_size": record.get("attFileSize", ""),
            "document_url": _clean_doc_url(record.get("fileName", "")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-annual-reports",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_annual_reports_api(payload: dict) -> pd.DataFrame:
    table = payload.get("Table", []) if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
    if not isinstance(table, list):
        return pd.DataFrame()
    rows = []
    for record in table:
        if not isinstance(record, dict):
            continue
        pub_ts = str(record.get("revised_date_time") or record.get("Fld_AuthoriseDate") or "").strip()
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("scrip_name", "")).strip(),
            "security_code": str(record.get("Scripcode", "")).strip(),
            "financial_year": str(record.get("Year", "")).strip(),
            "status": str(record.get("status", "")).strip(),
            "publication_timestamp": pub_ts,
            "document_url": _clean_doc_url(record.get("PDFDownload", "")),
            "source_url": "https://www.bseindia.com/corporates/HistoricalAnnualReport",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_annual_reports(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, record in frame.iterrows():
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("title", "")).rsplit("(", 1)[0].strip(),
            "security_code": str(record.get("title", "")).rsplit("(", 1)[-1].rstrip(")").strip(),
            "details": record.get("description", ""),
            "publication_timestamp": str(record.get("pubDate", "") or "").strip(),
            "document_url": _clean_doc_url(record.get("link", "")),
            "source_url": "https://www.bseindia.com/corporates/HistoricalAnnualReport",
        })
    return validate_dataframe(pd.DataFrame(rows))
