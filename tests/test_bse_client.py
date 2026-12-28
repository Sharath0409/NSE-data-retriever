from exchanges.bse_client import BSEClient
from datetime import date
from io import BytesIO
from zipfile import ZipFile

from retrieval.http_client import HTTPClient, RetrievalError


def test_bse_initialization():
    assert BSEClient().exchange_name == "BSE"


class Response:
    def __init__(self, content=b"", status_code=200, content_type="text/csv"):
        self.content = content
        self.status_code = status_code
        self.headers = {"Content-Type": content_type}
        self.url = "https://www.bseindia.com/download/BhavCopy/Equity/test"


class Session:
    def __init__(self, responses):
        self.headers = {}
        self.responses = responses

    def get(self, url, **kwargs):
        return self.responses[0] if len(self.responses) == 1 else self.responses.pop(0)


def test_bse_valid_direct_csv():
    session = Session([Response(b"TradDt,BizDt,TckrSymb\n20251222,20251222,ABC")])
    client = HTTPClient(session=session, throttle_seconds=0)
    content = BSEClient(client).get_bhavcopy(date(2025, 12, 22))
    assert b"TckrSymb" in content


def test_bse_valid_zip():
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        archive.writestr("EQ2225.CSV", "TradDt,TckrSymb\n20251222,ABC")
    session = Session([Response(output.getvalue(), content_type="application/zip")])
    content = BSEClient(HTTPClient(session=session, throttle_seconds=0)).get_bhavcopy(date(2025, 12, 22))
    assert b"TckrSymb" in content


def test_bse_invalid_zip():
    session = Session([Response(b"PK-not-a-valid-zip", content_type="application/zip")])
    try:
        BSEClient(HTTPClient(session=session, throttle_seconds=0)).get_bhavcopy(date(2025, 12, 22))
        assert False
    except RetrievalError:
        assert True


def test_bse_html_error():
    session = Session([Response(b"<html>not found</html>", content_type="text/html")])
    try:
        BSEClient(HTTPClient(session=session, throttle_seconds=0)).get_bhavcopy(date(2025, 12, 22))
        assert False
    except RetrievalError:
        assert True


def test_bse_empty_response():
    session = Session([Response(b"", content_type="text/csv")])
    try:
        BSEClient(HTTPClient(session=session, throttle_seconds=0)).get_bhavcopy(date(2025, 12, 22))
        assert False
    except RetrievalError:
        assert True


def test_bse_http_errors():
    for status in (403, 404, 429):
        session = Session([Response(status_code=status, content_type="text/html")])
        try:
            BSEClient(HTTPClient(session=session, throttle_seconds=0, read_timeout=0.01)).get_bhavcopy(date(2025, 12, 22))
            assert False
        except RetrievalError as exc:
            assert exc.status == status


def test_bse_announcements_reject_reversed_dates():
    client = BSEClient(HTTPClient(session=Session([]), throttle_seconds=0))
    try:
        client.get_announcements(
            scrip_code="532155",
            from_date=date(2026, 1, 2),
            to_date=date(2026, 1, 1),
        )
        assert False
    except RetrievalError as exc:
        assert exc.status == 400


def test_bse_announcements_reject_window_over_365_days():
    client = BSEClient(HTTPClient(session=Session([]), throttle_seconds=0))
    try:
        client.get_announcements(
            scrip_code="532155",
            from_date=date(2025, 1, 1),
            to_date=date(2026, 1, 2),
        )
        assert False
    except RetrievalError as exc:
        assert exc.status == 400
