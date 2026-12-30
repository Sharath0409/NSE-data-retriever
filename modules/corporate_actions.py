from __future__ import annotations

import pandas as pd
from services.data_normalizer import normalize_date, normalize_isin, normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe
from urllib.parse import urlencode


def _clean_doc_url(value: object) -> str:
    text = str(value or "").strip()
    if not text or text.endswith("/null") or text.lower() in {"null", "none", "-"}:
        return ""
    if text.startswith("/"):
        if text.startswith("/corporates") or text.startswith("/api"):
            return f"https://www.bseindia.com{text}"
        return f"https://www.bseindia.com{text}"
    if text.startswith("http://"):
        text = "https://" + text[len("http://"):]
    if text.startswith("https://"):
        return safe_exchange_document_url(text)
    return ""


def _first_direct_url(record: dict, fallback: str) -> str:
    for key in (
        "actionUrl", "actionURL", "directUrl", "directURL",
        "attachmentFile", "attachment", "attchmntFile",
        "documentUrl", "document_url", "fileName", "pdfUrl", "link", "url",
    ):
        direct = _clean_doc_url(record.get(key, ""))
        if direct:
            return direct
    return fallback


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
    normalized = frame.copy()
    if "action_url" not in normalized.columns:
        if "document_url" in normalized.columns:
            normalized["action_url"] = normalized["document_url"].map(
                lambda value: str(value).strip() if str(value).strip() else "https://www.nseindia.com/companies-listing/corporate-filings-actions"
            )
        else:
            normalized["action_url"] = "https://www.nseindia.com/companies-listing/corporate-filings-actions"
    return validate_dataframe(normalized)


def normalize_nse_corporate_actions(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        symbol = normalize_symbol(record.get("symbol"))
        fallback = "https://www.nseindia.com/companies-listing/corporate-filings-actions"
        if symbol:
            fallback = f"{fallback}?{urlencode({'symbol': symbol})}"
        rows.append({
            "exchange": "NSE",
            "company": record.get("comp", ""),
            "symbol": symbol,
            "isin": normalize_isin(record.get("isin")),
            "series": record.get("series", ""),
            "action": record.get("subject", ""),
            "action_url": _first_direct_url(record, fallback),
            "announcement_date": normalize_date(record.get("caBroadcastDate")),
            "publication_timestamp": str(record.get("caBroadcastDate") or "").strip(),
            "ex_date": normalize_date(record.get("exDate")),
            "record_date": normalize_date(record.get("recDate")),
            "payment_date": normalize_date(record.get("ndEndDate")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-actions",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_corporate_actions_api(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        return pd.DataFrame()
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        security_code = str(record.get("scrip_code", "")).strip()
        fallback = "https://www.bseindia.com/corporates/corporates_act.html"
        if security_code:
            fallback = f"{fallback}?{urlencode({'scripcode': security_code})}"
        rows.append({
            "exchange": "BSE",
            "company": str(record.get("long_name", "")).strip(),
            "symbol": normalize_symbol(record.get("short_name")),
            "security_code": security_code,
            "action": str(record.get("Purpose", "")).strip(),
            "action_url": _first_direct_url(record, fallback),
            "ex_date": normalize_date(record.get("Ex_date")),
            "record_date": normalize_date(record.get("RD_Date")),
            "bc_start_date": normalize_date(record.get("BCRD_FROM")),
            "bc_end_date": normalize_date(record.get("BCRD_TO")),
            "nd_start_date": normalize_date(record.get("ND_START_DATE")),
            "nd_end_date": normalize_date(record.get("ND_END_DATE")),
            "payment_date": normalize_date(record.get("payment_date")),
            "publication_timestamp": "",
            "source_url": "https://www.bseindia.com/corporates/corporates_act.html",
        })
    return validate_dataframe(pd.DataFrame(rows))


def normalize_bse_corporate_actions(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, record in frame.iterrows():
        title = str(record.get("title", ""))
        description = str(record.get("description", ""))
        security_code = title.rsplit("(", 1)[-1].rstrip(")").strip()
        fallback = "https://www.bseindia.com/corporates/corporates_act.html"
        if security_code:
            fallback = f"{fallback}?{urlencode({'scripcode': security_code})}"
        rows.append({
            "exchange": "BSE",
            "company": title.rsplit("(", 1)[0].strip(),
            "security_code": security_code,
            "action": description,
            "action_url": _first_direct_url(record.to_dict(), _clean_doc_url(record.get("link", "")) or fallback),
            "announcement_date": normalize_date(record.get("pubDate")),
            "ex_date": "",
            "record_date": "",
            "publication_timestamp": str(record.get("pubDate", "") or "").strip(),
            "source_url": _clean_doc_url(record.get("link", "")),
        })
    return validate_dataframe(pd.DataFrame(rows))
