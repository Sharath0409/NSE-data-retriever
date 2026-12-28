from __future__ import annotations

from typing import Optional

from retrieval.http_client import HTTPClient


class BaseExchangeClient:
    exchange_name = "Exchange"

    def __init__(self, http_client: Optional[HTTPClient] = None):
        self.http = http_client or HTTPClient()
        self.last_request_url: str = ""
        self.last_http_status: Optional[int] = None
        self.last_retrieval_timestamp: str = ""
