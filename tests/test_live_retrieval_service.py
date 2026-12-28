from __future__ import annotations

from datetime import date

import pandas as pd

from exchanges.bse_client import BSEClient
from exchanges.nse_client import NSEClient
from modules.announcements import normalize_bse_announcements_api
from modules.annual_reports import normalize_bse_annual_reports_api
from modules.board_meetings import normalize_bse_board_meetings_api
from modules.bulk_block_deals import (
    normalize_nse_block_deals_snapshot,
    normalize_nse_bulk_deals_snapshot,
    normalize_nse_deals_csv,
)
from modules.company_information import normalize_bse_company_information
from modules.corporate_actions import normalize_bse_corporate_actions_api
from modules.financial_results import (
    normalize_bse_financial_results_api,
    normalize_nse_integrated_results,
)
from modules.securities_information import parse_bse_equity_master
from modules.shareholding import normalize_nse_shareholding
from retrieval.http_client import HTTPClient, RetrievalError
from services.live_retrieval import retrieve_live_data
from services.retrieval_metadata import (
    FRESHLY_RETRIEVED,
    NO_RECORDS,
    PUB_TIME_UNAVAILABLE,
    RETRIEVAL_FAILED,
    SOURCE_UNAVAILABLE,
    compute_freshness_state,
)


class MockResponse:
    def __init__(self, json_data=None, content=b"", status_code=200, url="https://www.nseindia.com/api/test", headers=None):
        self._json = json_data
        self.content = content
        self.status_code = status_code
        self.url = url
        self.headers = headers or {"Content-Type": "application/json; charset=utf-8"}

    def json(self):
        if isinstance(self._json, Exception):
            raise self._json
        return self._json


class RecordingSession:
    def __init__(self, handler):
        self.headers = {}
        self.calls = []
        self.handler = handler

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.handler(url)


def test_freshness_states():
    assert compute_freshness_state(200, 5, "2026-12-22T10:00:00") == FRESHLY_RETRIEVED
    assert compute_freshness_state(200, 5, None) == PUB_TIME_UNAVAILABLE
    assert compute_freshness_state(200, 0, None) == NO_RECORDS
    assert compute_freshness_state(403, 0, None, error="Forbidden") == SOURCE_UNAVAILABLE
    assert compute_freshness_state(429, 0, None, error="Rate limited") == SOURCE_UNAVAILABLE
    assert compute_freshness_state(503, 0, None, error="Down") == SOURCE_UNAVAILABLE
    assert compute_freshness_state(404, 0, None, error="Not found") == RETRIEVAL_FAILED


def test_http_client_sends_no_cache_headers():
    session = RecordingSession(lambda url: MockResponse(content=b"ok", url=url))
    client = HTTPClient(session=session, throttle_seconds=0)
    client.get("https://www.nseindia.com/api/test")
    req_headers = session.calls[0][1]["headers"]
    assert "no-cache" in req_headers["Cache-Control"]
    assert "no-store" in req_headers["Cache-Control"]
    assert req_headers["Pragma"] == "no-cache"


def test_nse_passes_company_and_date_filters_to_exchange():
    def handler(url):
        return MockResponse(
            json_data=[{
                "comp": "GAIL (India) Limited",
                "symbol": "GAIL",
                "isin": "INE129A01019",
                "series": "EQ",
                "subject": "Interim Dividend - Rs 5 Per Share",
                "caBroadcastDate": "16-Dec-2026 12:41:39",
                "exDate": "22-Dec-2026",
                "recDate": "22-Dec-2026",
            }],
            url=url,
        )

    session = RecordingSession(handler)
    nse = NSEClient(HTTPClient(session=session, throttle_seconds=0))
    res = retrieve_live_data(
        exchange="NSE",
        category="Corporate Actions",
        query="GAIL",
        from_date=date(2026, 1, 1),
        to_date=date(2026, 12, 22),
        nse_client=nse,
    )
    assert res.ok is True
    assert res.freshness_state == FRESHLY_RETRIEVED
    assert res.record_count == 1
    assert res.company == "GAIL (India) Limited"
    assert res.publication_timestamp == "16-Dec-2026 12:41:39"
    sent_url = session.calls[0][0]
    assert "symbol=GAIL" in sent_url
    assert "from_date=01-01-2026" in sent_url
    assert "to_date=22-12-2026" in sent_url


def test_nse_invalid_json_and_html_rejected():
    session = RecordingSession(
        lambda url: MockResponse(
            json_data=ValueError("bad json"),
            content=b"<html>blocked</html>",
            headers={"Content-Type": "text/html"},
            url=url,
        )
    )
    nse = NSEClient(HTTPClient(session=session, throttle_seconds=0))
    res = retrieve_live_data(exchange="NSE", category="Corporate Actions", query="GAIL", nse_client=nse)
    assert res.ok is False
    assert res.freshness_state == RETRIEVAL_FAILED
    assert res.data.empty


def test_nse_error_403_and_invalid_date_range():
    session = RecordingSession(lambda url: MockResponse(status_code=403, content=b"denied", url=url))
    nse = NSEClient(HTTPClient(session=session, throttle_seconds=0))
    res = retrieve_live_data(exchange="NSE", category="Corporate Actions", query="GAIL", nse_client=nse)
    assert res.ok is False
    assert res.freshness_state == SOURCE_UNAVAILABLE
    assert res.http_status == 403

    bad_range = retrieve_live_data(
        exchange="NSE",
        category="Corporate Actions",
        query="GAIL",
        from_date=date(2026, 12, 22),
        to_date=date(2026, 1, 1),
        nse_client=nse,
    )
    assert bad_range.ok is False
    assert bad_range.freshness_state == RETRIEVAL_FAILED


def test_bse_passes_scrip_and_date_filters_and_handles_deals_unavailable():
    def handler(url):
        if url == "https://www.bseindia.com/":
            return MockResponse(content=b"<html>home</html>", headers={"Content-Type": "text/html"}, url=url)
        return MockResponse(
            json_data=[{
                "scrip_code": 532155,
                "short_name": "GAIL",
                "long_name": "Gail (India) Ltd",
                "Ex_date": "22 Dec 2026",
                "RD_Date": "22 Dec 2026",
                "Purpose": "Interim Dividend - Rs. - 5.0000",
            }],
            url=url,
        )

    session = RecordingSession(handler)
    bse = BSEClient(HTTPClient(session=session, throttle_seconds=0))
    res = retrieve_live_data(
        exchange="BSE",
        category="Corporate Actions",
        query="532155",
        from_date=date(2026, 1, 1),
        to_date=date(2026, 12, 22),
        bse_client=bse,
    )
    assert res.ok is True
    assert res.record_count == 1
    assert res.freshness_state == PUB_TIME_UNAVAILABLE
    api_call = session.calls[1][0]
    assert "scripcode=532155" in api_call
    assert "Fdate=20260101" in api_call
    assert "TDate=20261222" in api_call

    bulk = retrieve_live_data(exchange="BSE", category="Bulk Deals", bse_client=bse)
    assert bulk.ok is False
    assert bulk.freshness_state == SOURCE_UNAVAILABLE


def test_bse_error_page_redirect_detected():
    def handler(url):
        if url == "https://www.bseindia.com/":
            return MockResponse(content=b"ok", headers={"Content-Type": "text/html"}, url=url)
        return MockResponse(
            content=b"<html>error</html>",
            headers={"Content-Type": "text/html"},
            url="https://api.bseindia.com/error_Bse.html",
        )

    session = RecordingSession(handler)
    bse = BSEClient(HTTPClient(session=session, throttle_seconds=0))
    res = retrieve_live_data(exchange="BSE", category="Board Meetings", query="532155", bse_client=bse)
    assert res.ok is False
    assert res.freshness_state == RETRIEVAL_FAILED


def test_new_normalizers():
    nse_int = normalize_nse_integrated_results({
        "data": [{
            "smName": "GAIL (India) Limited",
            "symbol": "GAIL",
            "qe_Date": "30-SEP-2026",
            "type": "Integrated Filing- Financials",
            "consolidated": "Consolidated",
            "audited": "Un-Audited",
            "broadcast_Date": "30-Oct-2026 16:02:06",
            "pdf_attach": "https://nsearchives.nseindia.com/corporate/null",
            "ixbrl": "https://nsearchives.nseindia.in/corporate/ixbrl/test.html",
        }]
    })
    assert nse_int.iloc[0]["document_url"] == "https://nsearchives.nseindia.in/corporate/ixbrl/test.html"

    nse_sh = normalize_nse_shareholding([{
        "name": "GAIL (India) Limited",
        "symbol": "GAIL",
        "isin": "INE129A01019",
        "date": "30-SEP-2026",
        "pr_and_prgrp": "51.85",
        "public_val": "48.15",
        "employeeTrusts": "0",
        "revisedData": "N",
        "revisedStatus": "-",
        "submissionDate": "14-OCT-2026",
        "broadcastDate": "14-OCT-2026 16:22:54",
        "xbrl": "https://nsearchives.nseindia.in/corporate/xbrl/test.xml",
    }])
    assert nse_sh.iloc[0]["promoter_pct"] == "51.85"
    assert nse_sh.iloc[0]["status"] == "Original"

    deals_payload = {
        "as_on_date": "22-Dec-2026",
        "BULK_DEALS_DATA": [{"symbol": "ABC", "name": "ABC Ltd", "clientName": "Fund", "buySell": "BUY", "qty": "100", "watp": "50"}],
        "BLOCK_DEALS_DATA": [{"symbol": "XYZ", "name": "XYZ Ltd", "clientName": "MF", "buySell": "SELL", "qty": "200", "watp": "99"}],
    }
    assert normalize_nse_bulk_deals_snapshot(deals_payload).iloc[0]["deal_type"] == "Bulk"
    assert normalize_nse_block_deals_snapshot(deals_payload).iloc[0]["deal_type"] == "Block"
    csv_deals = normalize_nse_deals_csv(
        "Date,Symbol,Security Name,Client Name,Buy/Sell,Quantity Traded,Trade Price / Wght. Avg. Price,Remarks\n"
        "22-DEC-2026,ABC,ABC Ltd,Fund,BUY,100,50,-",
        "Bulk",
    )
    assert len(csv_deals) == 1

    bse_ca = normalize_bse_corporate_actions_api([{"scrip_code": 532155, "short_name": "GAIL", "long_name": "Gail (India) Ltd", "Purpose": "Dividend", "Ex_date": "22 Dec 2026"}])
    assert bse_ca.iloc[0]["security_code"] == "532155"
    assert "scripcode=532155" in bse_ca.iloc[0]["action_url"]

    bse_ann = normalize_bse_announcements_api({"Table": [{"SCRIP_CD": 532155, "SLONGNAME": "GAIL", "NEWSSUB": "Outcome", "CATEGORYNAME": "Board Meeting", "ATTACHMENTNAME": "abc.pdf", "DissemDT": "2026-12-16T12:58:48"}]})
    assert "AttachLive/abc.pdf" in bse_ann.iloc[0]["document_url"]

    bse_fin = normalize_bse_financial_results_api({"col1": "(in Cr.)", "col2": "Sep-26", "col3": "Jun-26", "col4": "FY25-26", "resultinCr": [{"title": "Revenue", "v1": "10", "v2": "9", "v3": "35"}]}, security_code="532155", company="GAIL", symbol="GAIL")
    assert bse_fin.iloc[0]["Sep-26"] == "10"

    bse_bm = normalize_bse_board_meetings_api({"Table": [{"scrip_code": 532155, "LONG_NAME": "GAIL", "Purpose_name": "Dividend", "meeting_date": "16 Dec 2026", "tm": "2026-12-16T00:00:00"}]})
    assert bse_bm.iloc[0]["meeting_date"] == "2026-12-16"

    bse_ar = normalize_bse_annual_reports_api({"Table": [{"Scripcode": "532155", "scrip_name": "GAIL", "Year": "2026", "PDFDownload": "https://www.bseindia.com/test.pdf", "Fld_AuthoriseDate": "2026-08-05T13:38:56"}]})
    assert bse_ar.iloc[0]["financial_year"] == "2026"

    bse_info = normalize_bse_company_information(
        {"SecurityId": "GAIL", "SecurityCode": "532155", "ISIN": "INE129A01019", "Sector": "Energy"},
        {"Cmpname": {"FullN": "Gail (India) Ltd"}, "CurrRate": {"LTP": "182.40"}},
        [{"SCRIP_CD": "532155", "Mktcap": "119929.82", "Status": "Active"}],
    )
    assert bse_info.iloc[0]["isin"] == "INE129A01019"
    assert bse_info.iloc[0]["ltp"] == "182.40"

    bse_master = parse_bse_equity_master([{"SCRIP_CD": "532155", "scrip_id": "GAIL", "Scrip_Name": "Gail (India) Ltd", "ISIN_NUMBER": "INE129A01019"}])
    assert bse_master.iloc[0]["SECURITY_CODE"] == "532155"


def test_no_cached_decorators_in_app():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    app_src = (root / "app.py").read_text(encoding="utf-8")
    assert "@st.cache_data" not in app_src
    assert "@st.cache_resource" not in app_src
    assert "lru_cache" not in app_src
