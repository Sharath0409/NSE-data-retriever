from __future__ import annotations

import time
from typing import Dict, Optional
from urllib.parse import urljoin, urlparse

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
    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


def _close_response(response: Optional[requests.Response]) -> None:
    if response is None:
        return
    close_fn = getattr(response, "close", None)
    if callable(close_fn):
        close_fn()


def _read_bounded_content(response: requests.Response, max_bytes: int) -> bytes:
    headers = getattr(response, "headers", None) or {}
    content_length = headers.get("Content-Length") or headers.get("content-length")
    if content_length and str(content_length).isdigit() and int(content_length) > max_bytes:
        _close_response(response)
        raise RetrievalError("Response exceeds the configured size limit.", response.status_code)

    iter_content = getattr(response, "iter_content", None)
    if callable(iter_content) and getattr(response, "_content", False) is False:
        chunks = []
        total = 0
        for chunk in iter_content(chunk_size=65536):
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                _close_response(response)
                raise RetrievalError("Response exceeds the configured size limit.", response.status_code)
            chunks.append(chunk)
        content = b"".join(chunks)
        response._content = content
        return content

    content = response.content
    if len(content) > max_bytes:
        _close_response(response)
        raise RetrievalError("Response exceeds the configured size limit.", response.status_code)
    return content


class HTTPClient:
    def __init__(
        self,
        connection_timeout: float = CONNECTION_TIMEOUT,
        read_timeout: float = READ_TIMEOUT,
        max_response_bytes: int = MAX_RESPONSE_BYTES,
        throttle_seconds: float = 0.5,
        session: Optional[requests.Session] = None,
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
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
        })

    def validate_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise RetrievalError("Only HTTPS exchange URLs are allowed.")
        if parsed.username or parsed.password:
            raise RetrievalError("Embedded credentials in exchange URLs are not allowed.")
        hostname = (parsed.hostname or "").lower()
        if hostname not in ALLOWED_EXCHANGE_DOMAINS:
            raise RetrievalError("URL domain is not an allowlisted official exchange domain.")

    def get(
        self,
        url: str,
        retries: int = 2,
        headers: Optional[Dict[str, str]] = None,
    ) -> requests.Response:
        self.validate_url(url)
        current_url = url
        req_headers = {
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
        }
        if headers:
            req_headers.update(headers)

        attempt = 0
        redirect_count = 0
        while True:
            elapsed = time.monotonic() - self._last_request
            if elapsed < self.throttle_seconds:
                time.sleep(self.throttle_seconds - elapsed)
            self._last_request = time.monotonic()
            response = None
            try:
                response = self.session.get(
                    current_url,
                    timeout=(self.connection_timeout, self.read_timeout),
                    stream=True,
                    allow_redirects=False,
                    headers=req_headers,
                )

                status = response.status_code
                if status in {301, 302, 303, 307, 308}:
                    redirect_count += 1
                    if redirect_count > 5:
                        _close_response(response)
                        raise RetrievalError("Exchange redirect chain exceeded the safe limit.")
                    response_headers = getattr(response, "headers", None) or {}
                    location = response_headers.get("Location") or response_headers.get("location")
                    if not location:
                        _close_response(response)
                        raise RetrievalError("Exchange returned a redirect without a valid destination.")
                    next_url = urljoin(current_url, str(location).strip())
                    _close_response(response)
                    self.validate_url(next_url)
                    current_url = next_url
                    continue

                if status == 429 and attempt < retries:
                    retry_after = (getattr(response, "headers", None) or {}).get("Retry-After")
                    delay = float(retry_after) if retry_after and str(retry_after).isdigit() else float(2 ** attempt)
                    delay = min(delay, 10.0)
                    _close_response(response)
                    time.sleep(delay)
                    attempt += 1
                    continue
                if status in {408, 500, 502, 503, 504} and attempt < retries:
                    _close_response(response)
                    delay = min(float(2 ** attempt), 8.0)
                    attempt += 1
                    time.sleep(delay)
                    continue
                if status >= 400:
                    _close_response(response)
                    raise RetrievalError(
                        f"Official exchange request failed with HTTP {status}.",
                        status,
                    )
                _read_bounded_content(response, self.max_response_bytes)
                return response
            except RetrievalError:
                raise
            except requests.exceptions.Timeout as exc:
                _close_response(response)
                if attempt < retries:
                    delay = min(float(2 ** attempt), 8.0)
                    attempt += 1
                    time.sleep(delay)
                    continue
                raise RetrievalError("The official exchange request timed out.") from exc
            except requests.exceptions.SSLError as exc:
                _close_response(response)
                raise RetrievalError("The official exchange TLS certificate could not be verified.") from exc
            except (requests.exceptions.ConnectionError, requests.exceptions.ChunkedEncodingError) as exc:
                _close_response(response)
                if attempt < retries and isinstance(exc, requests.exceptions.ChunkedEncodingError):
                    delay = min(float(2 ** attempt), 4.0)
                    attempt += 1
                    time.sleep(delay)
                    continue
                raise RetrievalError("Unable to connect to the official exchange.") from exc
            except requests.exceptions.RequestException as exc:
                _close_response(response)
                raise RetrievalError(f"Exchange request failed: {exc}") from exc
