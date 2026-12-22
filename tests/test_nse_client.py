from exchanges.nse_client import NSEClient


def test_nse_initialization():
    assert NSEClient().exchange_name == "NSE"
