from pathlib import Path

from retrieval.http_client import HTTPClient, RetrievalError


def test_no_database_files():
    root = Path(__file__).resolve().parents[1]
    forbidden = list(root.rglob("*.sqlite")) + list(root.rglob("*.db"))
    assert forbidden == []


def test_user_url_is_rejected():
    client = HTTPClient(throttle_seconds=0)
    try:
        client.validate_url("https://127.0.0.1/private")
        assert False
    except RetrievalError:
        assert True
