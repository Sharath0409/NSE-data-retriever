import os

import pytest
from datetime import date

from exchanges.bse_client import BSEClient
from exchanges.nse_client import NSEClient


pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_EXCHANGE_TESTS") != "1",
    reason="Live exchange tests are opt-in.",
)
def test_live_nse_connectivity():
    assert NSEClient().check_connectivity()["exchange"] == "NSE"


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_EXCHANGE_TESTS") != "1",
    reason="Live exchange tests are opt-in.",
)
def test_live_bse_connectivity():
    assert BSEClient().check_connectivity()["exchange"] == "BSE"


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_EXCHANGE_TESTS") != "1",
    reason="Live exchange tests are opt-in.",
)
def test_live_bse_bhavcopy():
    content = BSEClient().get_bhavcopy(date(2026, 12, 22))
    assert b"TradDt" in content
    assert b"," in content


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_EXCHANGE_TESTS") != "1",
    reason="Live exchange tests are opt-in.",
)
def test_live_nse_disclosure_sources():
    from exchanges.nse_client import NSEClient

    client = NSEClient()
    meta = client.get_equity_metainfo("GAIL")
    actions = client.get_corporate_actions("GAIL")
    announcements = client.get_announcements("GAIL")
    meetings = client.get_board_meetings("GAIL")
    shareholding = client.get_shareholding("GAIL")
    results = client.get_financial_results("GAIL", "Quarterly")
    reports = client.get_annual_reports("GAIL")
    block_deals = client.get_block_deals()
    assert meta["symbol"] == "GAIL"
    assert meta["isin"] == "INE129A01019"
    assert isinstance(actions, list)
    assert isinstance(announcements, list)
    assert isinstance(meetings, list)
    assert isinstance(shareholding, list)
    assert isinstance(results, list)
    assert isinstance(reports, list)
    assert isinstance(block_deals, dict)


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_EXCHANGE_TESTS") != "1",
    reason="Live exchange tests are opt-in.",
)
def test_live_required_company_identifiers():
    client = NSEClient()
    expected = {
        "GAIL": "INE129A01019",
        "RELIANCE": "INE002A01018",
        "INFY": "INE009A01021",
        "SBIN": "INE062A01020",
    }
    for symbol, isin in expected.items():
        meta = client.get_equity_metainfo(symbol)
        assert meta["symbol"] == symbol
        assert meta["isin"] == isin


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_EXCHANGE_TESTS") != "1",
    reason="Live exchange tests are opt-in.",
)
def test_live_bse_disclosure_feeds():
    from exchanges.bse_client import BSEClient
    from retrieval.xml_parser import parse_rss_items

    client = BSEClient()
    for category in (
        "Corporate Actions",
        "Company Announcements",
        "Financial Results",
        "Board Meetings",
        "Shareholding Pattern",
        "Annual Reports",
    ):
        content = client.get_disclosure_feed(category)
        frame = parse_rss_items(content)
        if category == "Annual Reports":
            assert frame.empty or "title" in frame.columns
        else:
            assert not frame.empty
            assert "title" in frame.columns
