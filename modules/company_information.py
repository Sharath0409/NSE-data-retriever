import pandas as pd
from services.data_normalizer import normalize_date, normalize_isin, normalize_symbol
from services.data_validator import validate_dataframe

def unavailable(category: str = "Company Information") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_company_information(meta: dict, directory: list[dict]) -> pd.DataFrame:
    row = {
        "exchange": "NSE",
        "company": meta.get("companyName", ""),
        "symbol": normalize_symbol(meta.get("symbol")),
        "isin": normalize_isin(meta.get("isin")),
        "industry": meta.get("industry", ""),
        "listing_date": normalize_date(meta.get("listingDate")),
        "security_series": ", ".join(meta.get("activeSeries", [])),
        "source_url": "https://www.nseindia.com/get-quotes/equity",
    }
    if directory:
        first = directory[0]
        row.update({
            "address": first.get("address", ""),
            "city": first.get("city", ""),
            "pincode": first.get("pincode", ""),
            "email": first.get("email", ""),
            "telephone": first.get("telephone", ""),
            "website": first.get("webAddress", ""),
        })
    return validate_dataframe(pd.DataFrame([row]))
