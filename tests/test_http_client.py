import requests

from retrieval.http_client import HTTPClient, RetrievalError


class FakeResponse:
    status_code = 200
    headers = {}
    content = b"ok"
    url = "https://www.nseindia.com/"


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        return FakeResponse()


def test_client_initialization():
    client = HTTPClient(throttle_seconds=0)
    assert client.connection_timeout > 0
    assert "NSE-BSE-Public" in client.session.headers["User-Agent"]


def test_https_allowlist():
    client = HTTPClient(throttle_seconds=0)
    client.validate_url("https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv")
    try:
        client.validate_url("http://nsearchives.nseindia.com/file.csv")
        assert False
    except RetrievalError:
        pass
    try:
        client.validate_url("https://example.com/file.csv")
        assert False
    except RetrievalError:
        pass


def test_fake_get():
    session = FakeSession()
    client = HTTPClient(session=session, throttle_seconds=0)
    response = client.get("https://www.nseindia.com/")
    assert response.status_code == 200
