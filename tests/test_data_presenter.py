from services.data_presenter import prepare_output_frame
import pandas as pd


def test_prepare_output_frame_uses_meaningful_column_names_and_action_link():
    frame = pd.DataFrame([{
        "exchange": "NSE",
        "company": "GAIL",
        "action": "Dividend",
        "action_url": "https://example.com/action",
    }])

    displayed, column_config = prepare_output_frame(frame)

    assert "Exchange" in displayed.columns
    assert "Company" in displayed.columns
    assert "Corporate Action" in displayed.columns
    assert "Direct Action URL" in displayed.columns
    assert "Direct Action URL" in column_config
