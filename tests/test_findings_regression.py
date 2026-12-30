from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pandas as pd
import requests

from config.source_registry import SOURCES, mark_failure, mark_schema_result, mark_success
from exchanges.bse_client import BSEClient
from exchanges.nse_client import NSEClient
from modules.announcements import normalize_bse_announcements_api, normalize_nse_announcements
from modules.annual_reports import normalize_bse_annual_reports_api, normalize_nse_annual_reports
from modules.board_meetings import normalize_nse_board_meetings
from modules.company_information import normalize_bse_company_information
from modules.corporate_actions import normalize_corporate_actions
from modules.financial_results import normalize_nse_integrated_results
from modules.securities_information import parse_bse_equity_master
from modules.shareholding import normalize_bse_shareholding
from retrieval.http_client import HTTPClient, RetrievalError
from services.data_normalizer import clean_exchange_document_url, safe_exchange_document_url
from services.live_retrieval import _bse_announcement_pages, retrieve_live_data
from services.retrieval_metadata import RETRIEVAL_FAILED


class ClosableResponse:
    def __init__(self, status_code=200, json_data=None, content=b"ok", url="https://www.nseindia.com/api/test", headers=None):
        self.status_code = status_code
        self._json = json_data
        self.content = content
        self.url = url
        self.headers = headers or {"Content-Type": "application/json"}
        self.closed = False

    def json(self):
        return self._json

    def close(self):
        self.closed = True


class SequenceSession:
    def __init__(self, items):
        self.headers = {}
        self.items = list(items)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def test_bse_announcements_paginates_deduplicates_and_filters_across_pages():
    page1_rows = [
        {
            "NEWSID": f"id-{i}",
            "SCRIP_CD": 532155,
            "SLONGNAME": "GAIL (India) Ltd",
            "CATEGORYNAME": "Company Update",
            "NEWSSUB": f"General update {i}",
            "DissemDT": "2026-12-20T10:00:00",
        }
        for i in range(50)
    ]
    page2_rows = [
        # Duplicate from page 1 to verify deduplication across shifting pages
        page1_rows[-1],
        {
            "NEWSID": "id-50",
            "SCRIP_CD": 532155,
            "SLONGNAME": "GAIL (India) Ltd",
            "CATEGORYNAME": "Board Meeting",
            "NEWSSUB": "Outcome for Interim Dividend",
            "ATTACHMENTNAME": "div.pdf",
            "NSURL": "https://www.bseindia.com/xml-data/corpfiling/AttachLive/div.pdf",
            "DissemDT": "2026-12-16T12:58:48",
        },
    ]

    responses = [
        ClosableResponse(status_code=200, content=b"<html>home</html>", url="https://www.bseindia.com/", headers={"Content-Type": "text/html"}),
        ClosableResponse(status_code=200, json_data={"Table": page1_rows, "Table1": [{"ROWCNT": 51}]}),
        ClosableResponse(status_code=200, json_data={"Table": page2_rows, "Table1": [{"ROWCNT": 51}]}),
    ]
    bse = BSEClient(HTTPClient(session=SequenceSession(responses), throttle_seconds=0))

    res = retrieve_live_data(
        "BSE",
        "Company Announcements",
        query="532155",
        from_date=date(2026, 1, 1),
        to_date=date(2026, 12, 22),
        announcement_type="Dividend",
        bse_client=bse,
    )
    assert res.ok is True
    assert res.record_count == 1
    assert "Fetched 2 page(s) (51 of 51 reported record(s))." in res.filter_note
    assert "across all fetched pages" in res.filter_note
    assert res.data.iloc[0]["subject"] == "Outcome for Interim Dividend"


def test_bse_announcements_pagination_cap_marks_partial():
    page_rows = [
        {"NEWSID": f"p1-{i}", "SCRIP_CD": 532155, "NEWSSUB": f"Row {i}"}
        for i in range(50)
    ]
    page2_rows = [
        {"NEWSID": f"p2-{i}", "SCRIP_CD": 532155, "NEWSSUB": f"Row 2-{i}"}
        for i in range(50)
    ]
    responses = [
        ClosableResponse(status_code=200, content=b"ok", url="https://www.bseindia.com/", headers={"Content-Type": "text/html"}),
        ClosableResponse(status_code=200, json_data={"Table": page_rows, "Table1": [{"ROWCNT": 200}]}),
        ClosableResponse(status_code=200, json_data={"Table": page2_rows, "Table1": [{"ROWCNT": 200}]}),
    ]
    bse = BSEClient(HTTPClient(session=SequenceSession(responses), throttle_seconds=0))
    payload, meta = _bse_announcement_pages(bse, "532155", date(2026, 1, 1), date(2026, 12, 22), max_pages=2)
    assert len(payload["Table"]) == 100
    assert meta["truncated"] is True
    assert meta["is_complete"] is False
    assert meta["reported_total"] == 200

    mark_schema_result("bse_announcements", 200, frame_available=True, schema_valid=True, truncated=True)
    assert SOURCES["bse_announcements"].source_verification_status == "Partial (pagination cap reached)"


def test_bse_announcements_invalid_shape_marks_schema_mismatch():
    responses = [
        ClosableResponse(status_code=200, content=b"ok", url="https://www.bseindia.com/", headers={"Content-Type": "text/html"}),
        ClosableResponse(status_code=200, json_data={"unexpected": "shape"}),
    ]
    bse = BSEClient(HTTPClient(session=SequenceSession(responses), throttle_seconds=0))
    res = retrieve_live_data("BSE", "Company Announcements", query="532155", bse_client=bse)
    assert res.ok is False
    assert res.freshness_state == RETRIEVAL_FAILED
    assert SOURCES["bse_announcements"].schema_status == "Schema mismatch"
    assert SOURCES["bse_announcements"].source_verification_status == "Schema mismatch"


def test_document_url_validation_rejects_untrusted_and_protocol_relative_urls():
    assert safe_exchange_document_url("https://nsearchives.nseindia.in/corporate/a.pdf").startswith("https://")
    assert safe_exchange_document_url("https://www.bseindia.com/doc.pdf").startswith("https://")
    assert safe_exchange_document_url("https://evil.example/a.pdf") == ""
    assert safe_exchange_document_url("https://user:pass@www.bseindia.com/a.pdf") == ""
    assert clean_exchange_document_url("//evil.example/a.pdf") == ""
    assert clean_exchange_document_url("javascript:alert(1)") == ""
    assert clean_exchange_document_url("/XBRLFILES/doc.html") == "https://www.bseindia.com/XBRLFILES/doc.html"

    # Normalizers must strip untrusted exchange-returned URLs (validate_dataframe turns "" into None).
    assert not normalize_nse_announcements([{"symbol": "GAIL", "attchmntFile": "https://evil.example/x.pdf"}]).iloc[0]["document_url"]
    bse_ann = normalize_bse_announcements_api([{"SCRIP_CD": 532155, "ATTACHMENTNAME": "a.pdf", "NSURL": "https://evil.example/spoof"}])
    assert bse_ann.iloc[0]["source_url"] == "https://www.bseindia.com/corporates/ann.html"
    assert not normalize_nse_annual_reports([{"companyName": "X", "fileName": "//evil.example/ar.pdf"}]).iloc[0]["document_url"]
    assert not normalize_bse_annual_reports_api([{"Scripcode": "532155", "PDFDownload": "https://evil.example/ar.pdf"}]).iloc[0]["document_url"]
    assert not normalize_nse_board_meetings([{"sm_name": "X", "attachment": "https://evil.example/bm.pdf", "ixbrl": "https://evil.example/bm.html"}]).iloc[0]["document_url"]
    assert not normalize_nse_integrated_results({"data": [{"smName": "X", "pdf_attach": "https://evil.example/r.pdf"}]}).iloc[0]["document_url"]
    assert not normalize_bse_shareholding(pd.DataFrame([{"title": "X (532155)", "link": "//evil.example/s.html"}])).iloc[0]["document_url"]
    assert normalize_bse_company_information({"SecurityCode": "532155"}, {}, [{"NSURL": "https://evil.example/c"}]).iloc[0]["source_url"] == "https://www.bseindia.com/"
    assert not parse_bse_equity_master([{"SCRIP_CD": "532155", "NSURL": "https://evil.example/m"}]).iloc[0]["SOURCE_URL"]
    ca = normalize_corporate_actions(pd.DataFrame([{"symbol": "GAIL", "document_url": "https://evil.example/ca.pdf"}]))
    assert ca.iloc[0]["action_url"] == "https://www.nseindia.com/companies-listing/corporate-filings-actions"


def test_http_client_closes_retryable_and_error_responses():
    r_503 = ClosableResponse(status_code=503)
    r_429 = ClosableResponse(status_code=429, headers={"Retry-After": "0"})
    r_ok = ClosableResponse(status_code=200, content=b"ok")
    session = SequenceSession([r_503, r_429, r_ok])
    client = HTTPClient(session=session, throttle_seconds=0)
    with patch("retrieval.http_client.time.sleep"):
        resp = client.get("https://www.nseindia.com/api/test", retries=2)
    assert resp.status_code == 200
    assert r_503.closed is True
    assert r_429.closed is True

    r_404 = ClosableResponse(status_code=404)
    client_err = HTTPClient(session=SequenceSession([r_404]), throttle_seconds=0)
    try:
        client_err.get("https://www.nseindia.com/api/missing")
        assert False
    except RetrievalError as exc:
        assert exc.status == 404
    assert r_404.closed is True

    oversize = ClosableResponse(status_code=200, content=b"x" * 20, headers={"Content-Length": "20"})
    client_big = HTTPClient(session=SequenceSession([oversize]), max_response_bytes=10, throttle_seconds=0)
    try:
        client_big.get("https://www.nseindia.com/api/big")
        assert False
    except RetrievalError:
        pass
    assert oversize.closed is True


def test_http_client_timeout_retries_use_exponential_backoff():
    r_ok = ClosableResponse(status_code=200, content=b"ok")
    session = SequenceSession([
        requests.exceptions.Timeout("t1"),
        requests.exceptions.Timeout("t2"),
        r_ok,
    ])
    client = HTTPClient(session=session, throttle_seconds=0)
    sleeps = []
    with patch("retrieval.http_client.time.sleep", side_effect=lambda s: sleeps.append(s)):
        resp = client.get("https://www.nseindia.com/api/slow", retries=2)
    assert resp.status_code == 200
    assert sleeps == [1.0, 2.0]


def test_source_registry_separates_connectivity_schema_data_and_history():
    mark_success("nse_corporate_actions", 200)
    rec = SOURCES["nse_corporate_actions"]
    assert rec.connectivity_status == "Reachable"
    assert rec.source_verification_status == "Reachable (unvalidated)"
    assert rec.data_available is False

    nse = NSEClient(HTTPClient(session=SequenceSession([
        ClosableResponse(status_code=200, json_data=[{"unexpected_key": "value"}]),
    ]), throttle_seconds=0))
    bad = retrieve_live_data("NSE", "Corporate Actions", query="GAIL", nse_client=nse)
    assert bad.ok is False
    assert bad.freshness_state == RETRIEVAL_FAILED
    assert SOURCES["nse_corporate_actions"].schema_status == "Schema mismatch"
    assert SOURCES["nse_corporate_actions"].source_verification_status == "Schema mismatch"

    mark_schema_result("nse_corporate_actions", 200, frame_available=True, schema_valid=True)
    assert SOURCES["nse_corporate_actions"].source_verification_status == "Verified"
    assert SOURCES["nse_corporate_actions"].historical_status != "Not assessed"

    mark_failure("nse_corporate_actions", 503, "down")
    assert SOURCES["nse_corporate_actions"].connectivity_status == "Unavailable"
