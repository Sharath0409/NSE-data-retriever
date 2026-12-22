from __future__ import annotations

import time
from dataclasses import dataclass, field
from threading import RLock
from typing import Any


@dataclass
class SessionData:
    created_at: float = field(default_factory=time.monotonic)
    last_activity: float = field(default_factory=time.monotonic)
    retrievals: dict[str, Any] = field(default_factory=dict)


class SessionManager:
    def __init__(self, timeout_seconds: int = 1800):
        self.timeout_seconds = timeout_seconds
        self._sessions: dict[str, SessionData] = {}
        self._lock = RLock()

    def get(self, session_id: str) -> SessionData:
        now = time.monotonic()
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                session = SessionData(created_at=now, last_activity=now)
                self._sessions[session_id] = session
            elif now - session.last_activity > self.timeout_seconds:
                session = SessionData(created_at=now, last_activity=now)
                self._sessions[session_id] = session
            else:
                session.last_activity = now
            return session

    def clear(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def cleanup_expired(self) -> int:
        now = time.monotonic()
        with self._lock:
            expired = [
                key for key, value in self._sessions.items()
                if now - value.last_activity > self.timeout_seconds
            ]
            for key in expired:
                del self._sessions[key]
            return len(expired)
