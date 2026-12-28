from __future__ import annotations

from datetime import date
from urllib.parse import urlencode

import requests

from config.source_registry import mark_failure, mark_success
from exchanges.base_client import BaseExchangeClient
from retrieval.http_client import RetrievalError


class NSEClient(BaseExchangeClient):
    exchange_name = "NSE"

    def _get_json(self, url: str, params: dict, source_key: str):
        query = urlencode(params)
        try:
            response = self.http.get(url + ("?" + query if query else ""), retries=2)
            mark_success(source_key, response.status_code)
            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" in content_type or response.content.lstrip().startswith(b"<"):
                exc = RetrievalError("Official NSE URL returned an HTML error page instead of JSON.", response.status_code)
                mark_failure(source_key, exc.status, str(exc))
                raise exc
            try:
                payload = response.json()
            except (requests.exceptions.JSONDecodeError, ValueError) as exc:
                failure = RetrievalError("Official NSE URL returned invalid JSON.", response.status_code)
                mark_failure(source_key, failure.status, str(failure))
                raise failure from exc
            return payload
        except RetrievalError as exc:
            mark_failure(source_key, exc.status, str(exc))
            raise

    def check_connectivity(self):
        try:
            response = self.http.get("https://www.nseindia.com/")
            mark_success("nse_connectivity", response.status_code)
            return {"exchange": "NSE", "status": "reachable", "http_status": response.status_code}
        except RetrievalError as exc:
            mark_failure("nse_connectivity", exc.status, str(exc))
            return {"exchange": "NSE", "status": "unavailable", "http_status": exc.status, "error": str(exc)}

    def get_equity_master(self):
        url = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
        try:
            response = self.http.get(url)
            mark_success("nse_equity_master", response.status_code)
            return response.content
        except RetrievalError as exc:
            mark_failure("nse_equity_master", exc.status, str(exc))
            raise

    def get_bhavcopy(self, trading_date: date):
        date_text = trading_date.strftime("%d%m%Y")
        url = f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{date_text}.csv"
        try:
            response = self.http.get(url)
            mark_success("nse_bhavcopy", response.status_code)
            return response.content
        except RetrievalError as exc:
            mark_failure("nse_bhavcopy", exc.status, str(exc))
            raise

    def get_equity_metainfo(self, symbol: str):
        return self._get_json(
            "https://www.nseindia.com/api/equity-metainfo",
            {"symbol": symbol},
            "nse_company_information",
        )

    def get_corporate_actions(self, symbol: str):
        params = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol
        return self._get_json(
            "https://www.nseindia.com/api/corporates-corporateActions",
            params,
            "nse_corporate_actions",
        )

    def get_announcements(self, symbol: str):
        params = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol
        return self._get_json(
            "https://www.nseindia.com/api/corporate-announcements",
            params,
            "nse_announcements",
        )

    def get_board_meetings(self, symbol: str):
        params = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol
        return self._get_json(
            "https://www.nseindia.com/api/corporate-board-meetings",
            params,
            "nse_board_meetings",
        )

    def get_shareholding(self, symbol: str):
        params = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol
        return self._get_json(
            "https://www.nseindia.com/api/shareholding-patterns-sdd",
            params,
            "nse_shareholding",
        )

    def get_financial_results(self, symbol: str, period: str = "Quarterly"):
        params = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol
        if period:
            params["period"] = period
        return self._get_json(
            "https://www.nseindia.com/api/corporates-financial-results",
            params,
            "nse_financial_results",
        )

    def get_annual_reports(self, symbol: str):
        params = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol
        payload = self._get_json(
            "https://www.nseindia.com/api/annual-reports",
            params,
            "nse_annual_reports",
        )
        return payload.get("data", []) if isinstance(payload, dict) else payload

    def get_company_directory(self, symbol: str):
        params = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol
        payload = self._get_json(
            "https://www.nseindia.com/api/company-directory",
            params,
            "nse_company_information",
        )
        return payload.get("data", []) if isinstance(payload, dict) else payload

    def get_block_deals(self):
        payload = self._get_json(
            "https://www.nseindia.com/api/NextApi/apiClient/egrApi",
            {"functionName": "getEGRBlockDealData"},
            "nse_block_deals",
        )
        return payload
