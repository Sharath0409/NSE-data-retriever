from __future__ import annotations

from datetime import date
from typing import Any, Optional
from urllib.parse import urlencode

from config.source_registry import mark_failure, mark_success
from exchanges.base_client import BaseExchangeClient
from retrieval.csv_parser import parse_csv
from retrieval.http_client import RetrievalError
from services.data_normalizer import normalize_isin, normalize_symbol
from services.retrieval_metadata import utc_now_iso


def _fmt_nse_date(value: date) -> str:
    return value.strftime("%d-%m-%Y")


class NSEClient(BaseExchangeClient):
    exchange_name = "NSE"

    def _record_meta(self, url: str, status_code: Optional[int]) -> None:
        self.last_request_url = url
        self.last_http_status = status_code
        self.last_retrieval_timestamp = utc_now_iso()

    def _get_json(self, url: str, params: dict[str, Any], source_key: str) -> Any:
        query = urlencode(params)
        full_url = url + ("?" + query if query else "")
        try:
            response = self.http.get(full_url, retries=2)
            self._record_meta(getattr(response, "url", full_url) or full_url, response.status_code)
            raw_content = getattr(response, "content", b"") or b""
            content_type = (getattr(response, "headers", None) or {}).get("Content-Type", "").lower()
            if "text/html" in content_type or raw_content.lstrip().startswith(b"<"):
                raise RetrievalError(
                    "Official NSE endpoint returned HTML instead of JSON.",
                    response.status_code,
                )
            try:
                payload = response.json()
            except ValueError as exc:
                raise RetrievalError(
                    "Official NSE response was not valid JSON.",
                    response.status_code,
                ) from exc
            mark_success(source_key, response.status_code)
            return payload
        except RetrievalError as exc:
            self._record_meta(full_url, exc.status)
            mark_failure(source_key, exc.status, str(exc))
            raise

    def _get_bytes(self, url: str, source_key: str) -> bytes:
        try:
            response = self.http.get(url, retries=2)
            self._record_meta(getattr(response, "url", url) or url, response.status_code)
            mark_success(source_key, response.status_code)
            return response.content
        except RetrievalError as exc:
            self._record_meta(url, exc.status)
            mark_failure(source_key, exc.status, str(exc))
            raise

    def check_connectivity(self) -> dict[str, Any]:
        url = "https://www.nseindia.com/"
        try:
            response = self.http.get(url)
            self._record_meta(getattr(response, "url", url) or url, response.status_code)
            mark_success("nse_connectivity", response.status_code)
            return {
                "exchange": "NSE",
                "status": "reachable",
                "http_status": response.status_code,
                "retrieved_at": self.last_retrieval_timestamp,
            }
        except RetrievalError as exc:
            self._record_meta(url, exc.status)
            mark_failure("nse_connectivity", exc.status, str(exc))
            return {
                "exchange": "NSE",
                "status": "unavailable",
                "http_status": exc.status,
                "error": str(exc),
                "retrieved_at": self.last_retrieval_timestamp,
            }

    def get_equity_master(self) -> bytes:
        return self._get_bytes(
            "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
            "nse_equity_master",
        )

    def resolve_company(self, query: str) -> list[dict[str, Any]]:
        """Fetch live NSE equity master and return matching company records."""
        clean = (query or "").strip()
        if not clean:
            return []
        frame = parse_csv(self.get_equity_master())
        if frame.empty:
            return []
        frame.columns = [str(c).strip() for c in frame.columns]
        q_sym = normalize_symbol(clean)
        q_isin = normalize_isin(clean)
        q_low = clean.lower()

        exact_hits = []
        partial_hits = []
        for _, row in frame.iterrows():
            sym = normalize_symbol(row.get("SYMBOL", ""))
            name = str(row.get("NAME OF COMPANY", "")).strip()
            isin = normalize_isin(row.get("ISIN NUMBER", ""))
            rec = {
                "symbol": sym,
                "company": name,
                "isin": isin,
                "series": str(row.get("SERIES", "")).strip(),
                "listing_date": str(row.get("DATE OF LISTING", "")).strip(),
            }
            if sym == q_sym or (q_isin and isin == q_isin) or name.lower() == q_low:
                exact_hits.append(rec)
            elif q_low in name.lower() or (q_sym and q_sym in sym):
                partial_hits.append(rec)
        return exact_hits if exact_hits else partial_hits

    def get_bhavcopy(self, trading_date: date) -> bytes:
        date_text = trading_date.strftime("%d%m%Y")
        url = f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{date_text}.csv"
        return self._get_bytes(url, "nse_bhavcopy")

    def get_equity_metainfo(self, symbol: str) -> Any:
        return self._get_json(
            "https://www.nseindia.com/api/equity-metainfo",
            {"symbol": symbol.strip().upper()},
            "nse_company_information",
        )

    def get_corporate_actions(
        self,
        symbol: str,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
    ) -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        if from_date:
            params["from_date"] = _fmt_nse_date(from_date)
        if to_date:
            params["to_date"] = _fmt_nse_date(to_date)
        return self._get_json(
            "https://www.nseindia.com/api/corporates-corporateActions",
            params,
            "nse_corporate_actions",
        )

    def get_announcements(
        self,
        symbol: str,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
    ) -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        if from_date:
            params["from_date"] = _fmt_nse_date(from_date)
        if to_date:
            params["to_date"] = _fmt_nse_date(to_date)
        return self._get_json(
            "https://www.nseindia.com/api/corporate-announcements",
            params,
            "nse_announcements",
        )

    def get_board_meetings(
        self,
        symbol: str,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
    ) -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        if from_date:
            params["from_date"] = _fmt_nse_date(from_date)
        if to_date:
            params["to_date"] = _fmt_nse_date(to_date)
        return self._get_json(
            "https://www.nseindia.com/api/corporate-board-meetings",
            params,
            "nse_board_meetings",
        )

    def get_event_calendar(self, symbol: str = "") -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        return self._get_json(
            "https://www.nseindia.com/api/event-calendar",
            params,
            "nse_event_calendar",
        )

    def get_shareholding(self, symbol: str) -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        return self._get_json(
            "https://www.nseindia.com/api/corporate-share-holdings-master",
            params,
            "nse_shareholding",
        )

    def get_integrated_financial_results(
        self,
        symbol: str,
        filing_type: str = "Integrated Filing- Financials",
    ) -> Any:
        params: dict[str, Any] = {"index": "equities", "type": filing_type}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        return self._get_json(
            "https://www.nseindia.com/api/integrated-filing-results",
            params,
            "nse_financial_results",
        )

    def get_financial_results(self, symbol: str, period: str = "Quarterly") -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        if period:
            params["period"] = period
        return self._get_json(
            "https://www.nseindia.com/api/corporates-financial-results",
            params,
            "nse_financial_results_legacy",
        )

    def get_annual_reports(self, symbol: str) -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        payload = self._get_json(
            "https://www.nseindia.com/api/annual-reports",
            params,
            "nse_annual_reports",
        )
        return payload.get("data", []) if isinstance(payload, dict) else payload

    def get_company_directory(self, symbol: str) -> Any:
        params: dict[str, Any] = {"index": "equities"}
        if symbol:
            params["symbol"] = symbol.strip().upper()
        payload = self._get_json(
            "https://www.nseindia.com/api/company-directory",
            params,
            "nse_company_information",
        )
        return payload.get("data", []) if isinstance(payload, dict) else payload

    def get_large_deals_snapshot(self) -> Any:
        return self._get_json(
            "https://www.nseindia.com/api/snapshot-capital-market-largedeal",
            {},
            "nse_bulk_deals",
        )

    def get_bulk_deals(self) -> Any:
        return self._get_json(
            "https://www.nseindia.com/api/snapshot-capital-market-largedeal",
            {},
            "nse_bulk_deals",
        )

    def get_bulk_deals_csv(self) -> bytes:
        return self._get_bytes(
            "https://nsearchives.nseindia.com/content/equities/bulk.csv",
            "nse_bulk_deals",
        )

    def get_block_deals(self) -> Any:
        return self._get_json(
            "https://www.nseindia.com/api/snapshot-capital-market-largedeal",
            {},
            "nse_block_deals",
        )

    def get_block_deals_csv(self) -> bytes:
        return self._get_bytes(
            "https://nsearchives.nseindia.com/content/equities/block.csv",
            "nse_block_deals",
        )

    def get_egr_block_deals(self) -> Any:
        return self._get_json(
            "https://www.nseindia.com/api/NextApi/apiClient/egrApi",
            {"functionName": "getEGRBlockDealData"},
            "nse_block_deals",
        )
