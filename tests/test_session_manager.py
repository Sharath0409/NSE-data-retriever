from services.session_manager import SessionManager


def test_session_isolation():
    manager = SessionManager(timeout_seconds=100)
    one = manager.get("one")
    two = manager.get("two")
    one.retrievals["secret"] = "A"
    assert "secret" not in two.retrievals


def test_session_clear():
    manager = SessionManager(timeout_seconds=100)
    session = manager.get("one")
    session.retrievals["data"] = [1]
    manager.clear("one")
    fresh = manager.get("one")
    assert fresh.retrievals == {}


def test_session_expiration():
    manager = SessionManager(timeout_seconds=-1)
    first = manager.get("one")
    first.retrievals["data"] = [1]
    second = manager.get("one")
    assert second.retrievals == {}
