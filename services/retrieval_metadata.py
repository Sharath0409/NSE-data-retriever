from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

FRESHLY_RETRIEVED = "Freshly retrieved"
PUB_TIME_UNAVAILABLE = "Exchange publication time unavailable"
RETRIEVAL_FAILED = "Retrieval failed"
NO_RECORDS = "No records returned"
SOURCE_UNAVAILABLE = "Source temporarily unavailable"

VALID_FRESHNESS_STATES = frozenset({
    FRESHLY_RETRIEVED,
    PUB_TIME_UNAVAILABLE,
    RETRIEVAL_FAILED,
    NO_RECORDS,
    SOURCE_UNAVAILABLE,
})


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def extract_latest_publication_timestamp(values: Iterable[Any]) -> Optional[str]:
    """Return the first non-empty meaningful exchange timestamp string.

    Exchange endpoints typically sort newest-first; when multiple distinct
    values are present we try common date formats so the truly latest
    timestamp is selected without fabricating any timestamp.
    """
    candidates = [str(v).strip() for v in values if v is not None and str(v).strip() not in ("", "-", "None", "null", "NaT", "nan")]
    if not candidates:
        return None
    formats = (
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d-%b-%Y %H:%M:%S",
        "%d-%b-%Y %H:%M",
        "%d-%B-%Y %H:%M:%S",
        "%d-%b-%Y",
        "%d %b %Y",
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y",
        "%a, %d %b %Y %H:%M:%S %Z",
        "%a, %d %b %Y %H:%M:%S %z",
    )
    parsed: list[tuple[datetime, str]] = []
    for raw in candidates:
        normalized = raw.upper() if raw.count("-") == 2 and len(raw) >= 10 else raw
        for fmt in formats:
            try:
                dt = datetime.strptime(raw, fmt)
                parsed.append((dt.replace(tzinfo=None), raw))
                break
            except ValueError:
                try:
                    dt = datetime.strptime(normalized.title(), fmt)
                    parsed.append((dt.replace(tzinfo=None), raw))
                    break
                except ValueError:
                    continue
    if parsed:
        parsed.sort(key=lambda item: item[0], reverse=True)
        return parsed[0][1]
    return candidates[0]


def compute_freshness_state(
    http_status: Optional[int],
    record_count: int,
    publication_timestamp: Optional[str],
    error: Optional[str] = None,
    temporarily_unavailable: bool = False,
) -> str:
    if temporarily_unavailable or (http_status in {403, 429, 502, 503, 504}):
        return SOURCE_UNAVAILABLE
    if error:
        return RETRIEVAL_FAILED
    if record_count <= 0:
        return NO_RECORDS
    if not publication_timestamp:
        return PUB_TIME_UNAVAILABLE
    return FRESHLY_RETRIEVED


@dataclass
class RetrievalResult:
    exchange: str
    company: str
    identifier: str
    category: str
    source_name: str
    source_url: str
    request_url: str
    retrieval_method: str
    publication_timestamp: Optional[str]
    retrieval_timestamp: str
    http_status: Optional[int]
    record_count: int
    freshness_state: str
    status_message: str
    data: Any
    filter_note: str = ""
    ok: bool = True

    def metadata_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload.pop("data", None)
        return payload
