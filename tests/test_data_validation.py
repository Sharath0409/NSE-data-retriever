import pandas as pd

from services.data_normalizer import normalize_isin, normalize_symbol, normalize_date
from services.data_validator import validate_dataframe


def test_normalizers():
    assert normalize_symbol(" relIance ") == "RELIANCE"
    assert normalize_isin(" ine002a01018 ") == "INE002A01018"
    assert normalize_date("22-12-2026") == "2026-12-22"


def test_dataframe_validation_deduplicates():
    frame = pd.DataFrame({"A": [1, 1], "B": [2, 2]})
    clean = validate_dataframe(frame)
    assert len(clean) == 1
