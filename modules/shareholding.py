import pandas as pd
from services.data_normalizer import normalize_date, normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe

def unavailable(category: str = "Shareholding Pattern") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_shareholding(records: list[dict]) -> pd.DataFrame:
    rows = []
    for record in records:
        rows.append({
            "exchange": "NSE",
            "company": record.get("companyName", ""),
            "symbol": normalize_symbol(record.get("symbol")),
            "reporting_period": normalize_date(record.get("reportingDate")),
            "beneficial_owner_date": normalize_date(record.get("benposeDate")),
            "status": record.get("status", ""),
            "submission_date": normalize_date(record.get("submissionDate")),
            "document_url": safe_exchange_document_url(record.get("ixbrl")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings",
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
            "publication_date": normalize_date(record.get("pubDate")),
            "document_url": record.get("link", ""),
            "source_url": "https://www.bseindia.com/corporates/Sharehold_Searchnew",
        })
    return validate_dataframe(pd.DataFrame(rows))
