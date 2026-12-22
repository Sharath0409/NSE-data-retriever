from __future__ import annotations

import time
from urllib.parse import urlparse

import requests

from config.settings import (
    CONNECTION_TIMEOUT,
    MAX_RESPONSE_BYTES,
    READ_TIMEOUT,
    USER_AGENT,
)


ALLOWED_EXCHANGE_DOMAINS = frozenset({
    "nseindia.com",
    "www.nseindia.com",
    "nseindia.in",
    "www.nseindia.in",
    "nsearchives.nseindia.com",
    "nsearchives.nseindia.in",
    "bseindia.com",
    "www.bseindia.com",
    "api.bseindia.com",
})


class RetrievalError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class HTTPClient:
    def __init__(
        self,
        connection_timeout: float = CONNECTION_TIMEOUT,
        read_timeout: float = READ_TIMEOUT,
        max_response_bytes: int = MAX_RESPONSE_BYTES,
        throttle_seconds: float = 1.0,
        session: requests.Session | None = None,
    ):
        self.connection_timeout = connection_timeout
        self.read_timeout = read_timeout
        self.max_response_bytes = max_response_bytes
        self.throttle_seconds = throttle_seconds
        self.session = session or requests.Session()
        self._last_request = 0.0
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
            "Accept-Encoding": "gzip, deflate",
        })

    def validate_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise RetrievalError("Only HTTPS exchange URLs are allowed.")
        if parsed.hostname not in ALLOWED_EXCHANGE_DOMAINS:
            raise RetrievalError("URL domain is not an allowlisted official exchange domain.")

    def get(self, url: str, retries: int = 2) -> requests.Response:
        self.validate_url(url)
        attempt = 0
        while True:
            elapsed = time.monotonic() - self._last_request
            if elapsed < self.throttle_seconds:
                time.sleep(self.throttle_seconds - elapsed)
            self._last_request = time.monotonic()
            try:
                response = self.session.get(
                    url,
                    timeout=(self.connection_timeout, self.read_timeout),
                    stream=True,
                    allow_redirects=True,
                )
                if getattr(response, "url", None):
                    self.validate_url(response.url)
                if len(response.content) > self.max_response_bytes:
                    raise RetrievalError("Response exceeds the configured size limit.", response.status_code)
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    if attempt < retries:
                        delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
                        time.sleep(delay)
                        attempt += 1
                        continue
                if response.status_code in {408, 500, 502, 503} and attempt < retries:
                    attempt += 1
                    time.sleep(2 ** attempt)
                    continue
                if response.status_code >= 400:
                    raise RetrievalError(
                        f"Official exchange request failed with HTTP {response.status_code}.",
                        response.status_code,
                    )
                return response
            except RetrievalError:
                raise
            except requests.exceptions.Timeout as exc:
                if attempt < retries:
                    attempt += 1
                    continue
                raise RetrievalError("The official exchange request timed out.") from exc
            except requests.exceptions.SSLError as exc:
                raise RetrievalError("The official exchange TLS certificate could not be verified.") from exc
            except requests.exceptions.ConnectionError as exc:
                raise RetrievalError("Unable to connect to the official exchange.") from exc
