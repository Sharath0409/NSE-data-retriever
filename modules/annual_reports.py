import pandas as pd
from services.data_normalizer import normalize_date, normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe

def unavailable(category: str = "Annual Reports") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_annual_reports(records: list[dict]) -> pd.DataFrame:
    rows = []
    for record in records:
        rows.append({
            "exchange": "NSE",
            "company": record.get("companyName", ""),
            "financial_year": (
                f"{record.get('fromYr')}-{record.get('toYr')}"
                if record.get("fromYr") and record.get("toYr")
                else None
            ),
            "submission_type": record.get("submission_type", ""),
            "broadcast_date": normalize_date(record.get("broadcast_dttm")),
            "document_url": safe_exchange_document_url(record.get("fileName")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings",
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
            "publication_date": normalize_date(record.get("pubDate")),
            "document_url": record.get("link", ""),
            "source_url": "https://www.bseindia.com/corporates/HistoricalAnnualReport",
        })
    return validate_dataframe(pd.DataFrame(rows))
