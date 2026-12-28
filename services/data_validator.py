import pandas as pd


def validate_dataframe(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None:
        return pd.DataFrame()
    clean = frame.copy()
    clean = clean.drop_duplicates()
    clean = clean.dropna(how="all")
    clean.columns = [str(column).strip() for column in clean.columns]
    clean = clean.replace({"": None, "-": None, "--": None})
    return clean


def is_valid_symbol(symbol: str) -> bool:
    import re
    return bool(symbol and re.fullmatch(r"[A-Z0-9&._-]{1,30}", symbol.upper()))
