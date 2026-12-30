from __future__ import annotations

import pandas as pd
from services.data_normalizer import clean_exchange_document_url
from services.data_validator import validate_dataframe


def unavailable(category: str = "Company Information") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_company_information(meta: dict, directory: list[dict]) -> pd.DataFrame:
    if not isinstance(meta, dict):
        return pd.DataFrame()
    row = {
        "exchange": "NSE",
        "company": meta.get("companyName", ""),
        "symbol": meta.get("symbol", ""),
        "isin": meta.get("isin", ""),
        "industry": meta.get("industry", ""),
        "listing_date": meta.get("listingDate", ""),
        "security_series": ", ".join(meta.get("activeSeries", [])) if isinstance(meta.get("activeSeries"), list) else "",
        "segment": meta.get("segment", ""),
        "is_suspended": meta.get("isSuspended", False),
        "is_delisted": meta.get("isDelisted", False),
        "source_url": "https://www.nseindia.com/get-quotes/equity",
    }
    if directory and isinstance(directory, list) and isinstance(directory[0], dict):
        first = directory[0]
        row.update({
            "address": str(first.get("address", "")).replace("<br>", ", ").strip(", "),
            "city": first.get("city", ""),
            "pincode": first.get("pincode", ""),
            "email": first.get("email", ""),
            "telephone": first.get("telephone", ""),
            "website": first.get("webAddress", ""),
        })
    return validate_dataframe(pd.DataFrame([row]))


def normalize_bse_company_information(
    header: dict,
    quote_header: dict | None = None,
    scrip_rows: list[dict] | None = None,
) -> pd.DataFrame:
    if not isinstance(header, dict):
        return pd.DataFrame()
    scrip = scrip_rows[0] if scrip_rows and isinstance(scrip_rows, list) and isinstance(scrip_rows[0], dict) else {}
    quote = quote_header if isinstance(quote_header, dict) else {}
    cmp_name = quote.get("Cmpname", {}) if isinstance(quote.get("Cmpname"), dict) else {}
    curr = quote.get("CurrRate", {}) if isinstance(quote.get("CurrRate"), dict) else {}
    company = cmp_name.get("FullN") or scrip.get("Scrip_Name") or ""
    row = {
        "exchange": "BSE",
        "company": company,
        "symbol": header.get("SecurityId") or scrip.get("scrip_id") or "",
        "security_code": header.get("SecurityCode") or scrip.get("SCRIP_CD") or "",
        "isin": header.get("ISIN") or scrip.get("ISIN_NUMBER") or "",
        "group": header.get("Group") or scrip.get("GROUP") or "",
        "index": header.get("Index", ""),
        "sector": header.get("Sector", ""),
        "industry": header.get("Industry", ""),
        "face_value": header.get("FaceVal") or scrip.get("FACE_VALUE") or "",
        "settlement_type": header.get("SetlType", ""),
        "market_cap_cr": scrip.get("Mktcap", ""),
        "status": scrip.get("Status", ""),
        "ltp": curr.get("LTP", ""),
        "eps": header.get("EPS", ""),
        "pe": header.get("PE", ""),
        "pb": header.get("PB", ""),
        "roe": header.get("ROE", ""),
        "source_url": clean_exchange_document_url(scrip.get("NSURL")) or "https://www.bseindia.com/",
    }
    return validate_dataframe(pd.DataFrame([row]))
