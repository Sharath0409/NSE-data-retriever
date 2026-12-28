from __future__ import annotations

import os
from datetime import date

import pytest

from exchanges.bse_client import BSEClient
from exchanges.nse_client import NSEClient
from services.live_retrieval import retrieve_live_data
from services.retrieval_metadata import SOURCE_UNAVAILABLE


pytestmark = pytest.mark.integration

SKIP_LIVE = os.getenv("RUN_LIVE_EXCHANGE_TESTS") != "1"

CONTROLLED_COMPANIES = [
    ("GAIL", "532155", "INE129A01019"),
    ("RELIANCE", "500325", "INE002A01018"),
    ("INFY", "500209", "INE009A01021"),
    ("SBIN", "500112", "INE062A01020"),
]


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
def test_live_nse_connectivity():
    res = NSEClient().check_connectivity()
    assert res["exchange"] == "NSE"
    assert "retrieved_at" in res


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
def test_live_bse_connectivity():
    res = BSEClient().check_connectivity()
    assert res["exchange"] == "BSE"
    assert res["http_status"] == 200


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
def test_live_nse_bhavcopy():
    res = retrieve_live_data("NSE", "Bhavcopy", trading_date=date(2026, 12, 22))
    assert res.ok
    assert res.http_status == 200
    assert res.record_count > 100


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
def test_live_bse_bhavcopy():
    content = BSEClient().get_bhavcopy(date(2026, 12, 22))
    assert b"TradDt" in content
    assert b"," in content


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
@pytest.mark.parametrize("symbol,scrip_code,isin", CONTROLLED_COMPANIES)
def test_live_nse_all_company_categories(symbol, scrip_code, isin):
    client = NSEClient()
    for category in (
        "Corporate Actions",
        "Company Announcements",
        "Financial Results",
        "Board Meetings",
        "Shareholding Pattern",
        "Annual Reports",
        "Company Information",
    ):
        res = retrieve_live_data(
            "NSE",
            category,
            query=symbol,
            from_date=date(2025, 1, 1),
            to_date=date(2026, 12, 22),
            nse_client=client,
        )
        assert res.ok, f"NSE {category} failed for {symbol}: {res.status_message}"
        assert res.http_status == 200
        assert res.retrieval_timestamp
        if category == "Company Information":
            assert res.data.iloc[0]["isin"] == isin
        if "symbol" in res.data.columns and not res.data.empty:
            assert (res.data["symbol"].str.upper() == symbol).all()


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
def test_live_nse_market_categories():
    client = NSEClient()
    master = retrieve_live_data("NSE", "Securities Master", nse_client=client)
    assert master.ok and master.record_count > 1000

    bulk = retrieve_live_data("NSE", "Bulk Deals", nse_client=client)
    assert bulk.ok and bulk.http_status == 200

    block = retrieve_live_data("NSE", "Block Deals", nse_client=client)
    assert block.ok and block.http_status == 200


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
@pytest.mark.parametrize("symbol,scrip_code,isin", CONTROLLED_COMPANIES)
def test_live_bse_all_company_categories(symbol, scrip_code, isin):
    client = BSEClient()
    for category in (
        "Corporate Actions",
        "Company Announcements",
        "Financial Results",
        "Board Meetings",
        "Annual Reports",
        "Company Information",
    ):
        res = retrieve_live_data(
            "BSE",
            category,
            query=scrip_code,
            from_date=date(2025, 12, 23),
            to_date=date(2026, 12, 22),
            bse_client=client,
        )
        assert res.ok, f"BSE {category} failed for {scrip_code}: {res.status_message}"
        assert res.http_status == 200
        assert res.retrieval_timestamp
        if category == "Company Information":
            assert res.data.iloc[0]["isin"] == isin
            assert str(res.data.iloc[0]["security_code"]) == scrip_code


@pytest.mark.skipif(SKIP_LIVE, reason="Live exchange tests are opt-in.")
def test_live_bse_market_and_restricted_categories():
    client = BSEClient()
    master = retrieve_live_data("BSE", "Securities Master", bse_client=client)
    assert master.ok and master.record_count > 1000

    sh = retrieve_live_data("BSE", "Shareholding Pattern", bse_client=client)
    assert sh.ok and sh.http_status == 200

    bulk = retrieve_live_data("BSE", "Bulk Deals", bse_client=client)
    assert not bulk.ok and bulk.freshness_state == SOURCE_UNAVAILABLE

    block = retrieve_live_data("BSE", "Block Deals", bse_client=client)
    assert not block.ok and block.freshness_state == SOURCE_UNAVAILABLE
