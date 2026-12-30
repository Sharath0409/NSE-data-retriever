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


def unavailable(category: str = "Shareholding Pattern") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_shareholding(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        # Support both corporate-share-holdings-master and legacy shareholding-patterns-sdd schemas.
        company = record.get("name") or record.get("companyName") or ""
        reporting_period = record.get("date") or record.get("reportingDate") or ""
        status = record.get("revisedStatus") or record.get("status") or ""
        if status == "-":
            status = "Original" if record.get("revisedData") == "N" else "Revised"
        pub_ts = str(
            record.get("broadcastDate")
            or record.get("systemDate")
            or record.get("submissionDate")
            or ""
        ).strip()
        doc = _clean_doc_url(record.get("xbrl") or record.get("ixbrl") or "")
        rows.append({
            "exchange": "NSE",
            "company": company,
            "symbol": normalize_symbol(record.get("symbol", "")),
            "isin": record.get("isin", ""),
            "reporting_period": normalize_date(reporting_period),
            "promoter_pct": record.get("pr_and_prgrp", ""),
            "public_pct": record.get("public_val", ""),
            "employee_trust_pct": record.get("employeeTrusts", ""),
            "status": status,
            "submission_date": normalize_date(record.get("submissionDate")),
            "publication_timestamp": pub_ts,
            "document_url": doc,
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-shareholding-pattern",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_shareholding(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, record in frame.iterrows():
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("title", "")).rsplit("(", 1)[0].strip(),
            "security_code": str(record.get("title", "")).rsplit("(", 1)[-1].rstrip(")").strip(),
            "details": record.get("description", ""),
            "publication_timestamp": str(record.get("pubDate", "") or "").strip(),
            "document_url": _clean_doc_url(record.get("link", "")),
            "source_url": "https://www.bseindia.com/corporates/Sharehold_Searchnew.aspx",
        })
    return validate_dataframe(pd.DataFrame(rows))
