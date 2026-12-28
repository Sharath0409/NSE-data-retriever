import pandas as pd
from services.data_normalizer import normalize_date, normalize_isin, normalize_symbol, safe_exchange_document_url
from services.data_validator import validate_dataframe

def unavailable(category: str = "Financial Results") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_financial_results(records: list[dict]) -> pd.DataFrame:
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        rows.append({
            "exchange": "NSE",
            "company": record.get("companyName", ""),
            "symbol": normalize_symbol(record.get("symbol")),
            "isin": normalize_isin(record.get("isin")),
            "period": record.get("period", ""),
            "financial_year": record.get("financialYear", ""),
            "from_date": normalize_date(record.get("fromDate")),
            "to_date": normalize_date(record.get("toDate")),
            "consolidated": record.get("consolidated", ""),
            "standalone": "Standalone" if str(record.get("consolidated", "")).lower().startswith("non") else "",
            "audited": record.get("audited", ""),
            "filing_date": normalize_date(record.get("filingDate")),
            "document_url": safe_exchange_document_url(record.get("resultDetailedDataLink")),
            "source_url": "https://www.nseindia.com/companies-listing/corporate-integrated-filing",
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
            "publication_date": normalize_date(record.get("pubDate")),
            "document_url": record.get("link", ""),
            "source_url": "https://www.bseindia.com/corporates/Comp_ResultsNew",
        })
    return validate_dataframe(pd.DataFrame(rows))
