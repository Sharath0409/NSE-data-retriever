import pandas as pd
from services.data_validator import validate_dataframe

def unavailable(category: str = "Bulk & Block Deals") -> pd.DataFrame:
    return pd.DataFrame(columns=["status", "category", "message"])


def normalize_nse_block_deals(payload: dict) -> pd.DataFrame:
    data = payload.get("data", []) if isinstance(payload, dict) else []
    frame = pd.DataFrame(data if isinstance(data, list) else [])
    if frame.empty:
        return pd.DataFrame()
    else:
        frame["exchange"] = "NSE"
        frame["source_url"] = "https://www.nseindia.com/market-data/block-deals"
    return validate_dataframe(frame)
