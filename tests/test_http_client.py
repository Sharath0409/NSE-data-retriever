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


class RedirectResponse:
    def __init__(self, status_code, location=None, url="https://www.nseindia.com/"):
        self.status_code = status_code
        self.headers = {"Location": location} if location else {}
        self.content = b""
        self.url = url
        self.closed = False

    def close(self):
        self.closed = True


class RedirectSession:
    def __init__(self, responses):
        self.headers = {}
        self.responses = responses
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.responses.pop(0)


def test_redirect_destination_is_validated_before_request():
    redirect = RedirectResponse(302, "https://example.com/evil")
    session = RedirectSession([redirect])
    client = HTTPClient(session=session, throttle_seconds=0)

    try:
        client.get("https://www.nseindia.com/")
        assert False
    except RetrievalError:
        pass

    assert len(session.calls) == 1
    assert redirect.closed


def test_redirect_chain_is_followed_manually():
    session = RedirectSession([
        RedirectResponse(302, "/final"),
        RedirectResponse(200, url="https://www.nseindia.com/final"),
    ])
    client = HTTPClient(session=session, throttle_seconds=0)

    response = client.get("https://www.nseindia.com/start")

    assert response.status_code == 200
    assert [call[0] for call in session.calls] == [
        "https://www.nseindia.com/start",
        "https://www.nseindia.com/final",
    ]
