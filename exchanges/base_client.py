from retrieval.http_client import HTTPClient


class BaseExchangeClient:
    exchange_name = "Exchange"

    def __init__(self, http_client: HTTPClient | None = None):
        self.http = http_client or HTTPClient()

