from __future__ import annotations

import pandas as pd
from services.data_validator import validate_dataframe
from services.data_normalizer import safe_exchange_document_url


def _clean_doc_url(value: object) -> str:
    text = str(value or "").strip()
    if not text or text.endswith("/null") or text.lower() in {"null", "none", "-"}:
        return ""
    if text.startswith("/"):
        return f"https://www.bseindia.com{text}"
    if text.startswith("http://"):
        text = "https://" + text[len("http://"):]
    return safe_exchange_document_url(text)


def unavailable(category: str = "Financial Results") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_integrated_results(payload: dict | list) -> pd.DataFrame:
    records = payload.get("data", []) if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        doc = _clean_doc_url(record.get("pdf_attach")) or _clean_doc_url(record.get("ixbrl")) or _clean_doc_url(record.get("xbrl"))
        rows.append({
            "exchange": "NSE",
            "company": record.get("smName") or record.get("cmName") or "",
            "symbol": record.get("symbol", ""),
            "quarter_end": record.get("qe_Date", ""),
            "filing_type": record.get("type", ""),
            "submission_type": record.get("type_Sub", ""),
            "consolidated": record.get("consolidated", ""),
            "audited": record.get("audited", ""),
            "publication_timestamp": str(record.get("broadcast_Date") or record.get("creation_Date") or "").strip(),
            "document_url": doc,
            "ixbrl_url": _clean_doc_url(record.get("ixbrl")),
            "xbrl_url": _clean_doc_url(record.get("xbrl")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-integrated-filing",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_nse_financial_results(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        doc = (
            _clean_doc_url(record.get("resultDetailedDataLink"))
            or _clean_doc_url(record.get("xbrl"))
        )
        rows.append({
            "exchange": "NSE",
            "company": record.get("companyName", ""),
            "symbol": record.get("symbol", ""),
            "isin": record.get("isin", ""),
            "period": record.get("period", ""),
            "financial_year": record.get("financialYear", ""),
            "from_date": record.get("fromDate", ""),
            "to_date": record.get("toDate", ""),
            "consolidated": record.get("consolidated", ""),
            "standalone": "Standalone" if str(record.get("consolidated", "")).lower().startswith("non") else "",
            "audited": record.get("audited", ""),
            "filing_date": record.get("filingDate", ""),
            "publication_timestamp": str(record.get("exchdisstime") or record.get("broadCastDate") or record.get("filingDate") or "").strip(),
            "document_url": doc,
            "source_url": "https://www.nseindia.com/companies-listing/corporate-integrated-filing",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_financial_results_api(
    payload: dict,
    security_code: str = "",
    company: str = "",
    symbol: str = "",
) -> pd.DataFrame:
    if not isinstance(payload, dict):
        return pd.DataFrame()
    metrics = payload.get("resultinCr", [])
    if not isinstance(metrics, list) or not metrics:
        return pd.DataFrame()
    col_unit = str(payload.get("col1") or "Metric").strip()
    col2 = str(payload.get("col2") or "Period 1").strip()
    col3 = str(payload.get("col3") or "Period 2").strip()
    col4 = str(payload.get("col4") or "Period 3").strip()
    rows = []
    for item in metrics:
        if not isinstance(item, dict):
            continue
        rows.append({
            "exchange": "BSE",
            "company": company,
            "symbol": symbol,
            "security_code": security_code,
            "metric": f"{item.get('title', '')} {col_unit}".strip(),
            col2: item.get("v1", ""),
            col3: item.get("v2", ""),
            col4: item.get("v3", ""),
            "publication_timestamp": "",
            "source_url": f"https://www.bseindia.com/corporates/Comp_ResultsNew.aspx?scripcode={security_code}" if security_code else "https://www.bseindia.com/corporates/Comp_ResultsNew.aspx",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_financial_results(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, record in frame.iterrows():
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("title", "")).rsplit("(", 1)[0].strip(),
            "security_code": str(record.get("title", "")).rsplit("(", 1)[-1].rstrip(")").strip(),
            "period": record.get("description", ""),
            "publication_timestamp": str(record.get("pubDate", "") or "").strip(),
            "document_url": _clean_doc_url(record.get("link", "")),
            "source_url": "https://www.bseindia.com/corporates/Comp_ResultsNew",
        })
    return validate_dataframe(pd.DataFrame(rows))
