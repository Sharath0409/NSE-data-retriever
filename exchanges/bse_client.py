from __future__ import annotations

import json
from datetime import date, timedelta
from io import BytesIO
from typing import Any, Optional
from urllib.parse import urlencode
from zipfile import BadZipFile, ZipFile

from config.source_registry import mark_failure, mark_success
from exchanges.base_client import BaseExchangeClient
from retrieval.http_client import RetrievalError
from services.data_normalizer import normalize_isin, normalize_symbol
from services.retrieval_metadata import utc_now_iso


BSE_API_HEADERS = {
    "Referer": "https://www.bseindia.com/",
    "Origin": "https://www.bseindia.com",
}


class BSEClient(BaseExchangeClient):
    exchange_name = "BSE"

    def __init__(self, http_client=None):
        super().__init__(http_client=http_client)
        self._session_initialized = False

    def _record_meta(self, url: str, status_code: Optional[int]) -> None:
        self.last_request_url = url
        self.last_http_status = status_code
        self.last_retrieval_timestamp = utc_now_iso()

    def _ensure_session(self) -> None:
        """Perform a normal BSE homepage GET so official public APIs accept the session."""
        if self._session_initialized:
            return
        try:
            self.http.get("https://www.bseindia.com/", retries=1)
            self._session_initialized = True
        except RetrievalError:
            # Let the subsequent API request fail transparently with its actual error.
            self._session_initialized = False

    def _get_json(
        self,
        url: str,
        params: Optional[dict[str, Any]],
        source_key: str,
    ) -> Any:
        self._ensure_session()
        query = urlencode(params or {})
        full_url = url + ("?" + query if query else "")
        try:
            response = self.http.get(full_url, retries=2, headers=BSE_API_HEADERS)
            final_url = getattr(response, "url", full_url) or full_url
            self._record_meta(final_url, response.status_code)
            if "error_bse.html" in final_url.lower():
                raise RetrievalError(
                    "Official BSE API redirected to an error page.",
                    response.status_code,
                )
            content_type = (getattr(response, "headers", None) or {}).get("Content-Type", "").lower()
            raw_content = getattr(response, "content", b"") or b""
            if "text/html" in content_type or raw_content.lstrip().startswith(b"<"):
                raise RetrievalError(
                    "Official BSE endpoint returned HTML instead of JSON.",
                    response.status_code,
                )
            try:
                payload = response.json()
            except ValueError as exc:
                raise RetrievalError(
                    "Official BSE response was not valid JSON.",
                    response.status_code,
                ) from exc
            # Some BSE APIs (e.g. TabResults_PAR) return a JSON-encoded string.
            if isinstance(payload, str):
                stripped = payload.strip()
                if stripped.startswith("{") or stripped.startswith("["):
                    try:
                        payload = json.loads(stripped)
                    except ValueError:
                        pass
            mark_success(source_key, response.status_code)
            return payload
        except RetrievalError as exc:
            self._record_meta(full_url, exc.status)
            mark_failure(source_key, exc.status, str(exc))
            raise

    def check_connectivity(self) -> dict[str, Any]:
        url = "https://www.bseindia.com/"
        try:
            response = self.http.get(url)
            self._session_initialized = True
            self._record_meta(getattr(response, "url", url) or url, response.status_code)
            mark_success("bse_connectivity", response.status_code)
            return {
                "exchange": "BSE",
                "status": "reachable",
                "http_status": response.status_code,
                "retrieved_at": self.last_retrieval_timestamp,
            }
        except RetrievalError as exc:
            self._record_meta(url, exc.status)
            mark_failure("bse_connectivity", exc.status, str(exc))
            return {
                "exchange": "BSE",
                "status": "unavailable",
                "http_status": exc.status,
                "error": str(exc),
                "retrieved_at": self.last_retrieval_timestamp,
            }

    def get_bhavcopy(self, trading_date: date) -> bytes:
        date_text = trading_date.strftime("%Y%m%d")
        old_date_text = trading_date.strftime("%d%m%y")
        urls = [
            f"https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{date_text}_F_0000.CSV",
            f"https://www.bseindia.com/download/BhavCopy/Equity/EQ{old_date_text}_CSV.ZIP",
        ]
        response = None
        try:
            last_error = None
            for url in urls:
                try:
                    response = self.http.get(url)
                except RetrievalError as exc:
                    last_error = exc
                    self._record_meta(url, exc.status)
                    continue

                self._record_meta(getattr(response, "url", url) or url, response.status_code)
                content = response.content
                content_type = response.headers.get("Content-Type", "").lower()
                if not content:
                    last_error = RetrievalError("Official BSE response was empty.", response.status_code)
                    continue
                if content.lstrip().startswith(b"<"):
                    last_error = RetrievalError(
                        "Official BSE URL returned an HTML page instead of bhavcopy data.",
                        response.status_code,
                    )
                    continue

                if content.startswith(b"PK"):
                    try:
                        with ZipFile(BytesIO(content)) as archive:
                            csv_names = [
                                name for name in archive.namelist()
                                if name.lower().endswith(".csv")
                            ]
                            if not csv_names:
                                raise RetrievalError(
                                    "BSE ZIP did not contain a CSV file.",
                                    response.status_code,
                                )
                            content = archive.read(csv_names[0])
                    except BadZipFile as exc:
                        raise RetrievalError(
                            "Official BSE ZIP archive is invalid.",
                            response.status_code,
                        ) from exc
                elif "text/html" in content_type:
                    raise RetrievalError(
                        "Official BSE URL returned HTML instead of a CSV or ZIP.",
                        response.status_code,
                    )

                if b"," not in content[:4096]:
                    raise RetrievalError(
                        "Official BSE response did not contain a recognizable CSV body.",
                        response.status_code,
                    )
                mark_success("bse_bhavcopy", response.status_code)
                return content
            if last_error:
                raise last_error
            raise RetrievalError("No official BSE bhavcopy URL was available.")
        except BadZipFile as exc:
            status = getattr(response, "status_code", None)
            mark_failure(
                "bse_bhavcopy",
                status,
                "Official URL did not return a valid ZIP archive.",
            )
            raise RetrievalError(
                "Official BSE response was not a valid ZIP archive.",
                status,
            ) from exc
        except RetrievalError as exc:
            mark_failure("bse_bhavcopy", exc.status, str(exc))
            raise

    def get_equity_master(self, scrip_code: str = "") -> list[dict[str, Any]]:
        payload = self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w",
            {
                "Group": "",
                "Scripcode": scrip_code.strip(),
                "industry": "",
                "segment": "Equity",
                "status": "Active",
            },
            "bse_equity_master",
        )
        return payload if isinstance(payload, list) else []

    def resolve_company(self, query: str) -> list[dict[str, Any]]:
        """Resolve a BSE company live by scrip code, symbol, ISIN, or name."""
        clean = (query or "").strip()
        if not clean:
            return []
        if clean.isdigit() and 5 <= len(clean) <= 6:
            rows = self.get_equity_master(scrip_code=clean)
            return [
                {
                    "security_code": str(r.get("SCRIP_CD", "")).strip(),
                    "symbol": normalize_symbol(r.get("scrip_id", "")),
                    "company": str(r.get("Scrip_Name", "")).strip(),
                    "isin": normalize_isin(r.get("ISIN_NUMBER", "")),
                    "group": str(r.get("GROUP", "")).strip(),
                }
                for r in rows
            ]

        rows = self.get_equity_master()
        q_sym = normalize_symbol(clean)
        q_isin = normalize_isin(clean)
        q_low = clean.lower()

        exact_hits = []
        partial_hits = []
        for r in rows:
            code = str(r.get("SCRIP_CD", "")).strip()
            sym = normalize_symbol(r.get("scrip_id", ""))
            name = str(r.get("Scrip_Name", "")).strip()
            isin = normalize_isin(r.get("ISIN_NUMBER", ""))
            rec = {
                "security_code": code,
                "symbol": sym,
                "company": name,
                "isin": isin,
                "group": str(r.get("GROUP", "")).strip(),
            }
            if code == clean or sym == q_sym or (q_isin and isin == q_isin) or name.lower() == q_low:
                exact_hits.append(rec)
            elif q_low in name.lower() or (q_sym and q_sym in sym):
                partial_hits.append(rec)
        return exact_hits if exact_hits else partial_hits

    def get_corporate_actions(
        self,
        scrip_code: str = "",
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        purpose_code: str = "",
    ) -> Any:
        params = {
            "Fdate": from_date.strftime("%Y%m%d") if from_date else "",
            "Purposecode": purpose_code,
            "TDate": to_date.strftime("%Y%m%d") if to_date else "",
            "ddlcategorys": "E",
            "ddlindustrys": "",
            "scripcode": scrip_code.strip(),
            "segment": "0",
            "strSearch": "S",
        }
        return self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/DefaultData/w",
            params,
            "bse_corporate_actions",
        )

    def get_announcements(
        self,
        scrip_code: str = "",
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        category: str = "-1",
        page: int = 1,
    ) -> Any:
        # BSE AnnSubCategoryGetData requires strPrevDate/strToDate within a 365-day window.
        eff_to = to_date or date.today()
        eff_from = from_date or (eff_to - timedelta(days=365))
        if eff_from > eff_to:
            raise RetrievalError(
                "BSE Announcements API requires the From date to be on or before the To date.",
                status=400,
            )
        if (eff_to - eff_from).days > 365:
            raise RetrievalError(
                "BSE Announcements API supports a maximum date range of 365 days per request. Please narrow From/To date.",
                status=400,
            )
        params = {
            "pageno": str(page),
            "strCat": category or "-1",
            "strPrevDate": eff_from.strftime("%Y%m%d"),
            "strScrip": scrip_code.strip(),
            "strSearch": "P",
            "strToDate": eff_to.strftime("%Y%m%d"),
            "strType": "C",
        }
        return self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w",
            params,
            "bse_announcements",
        )

    def get_financial_results(self, scrip_code: str) -> Any:
        return self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/TabResults_PAR/w",
            {"scripcode": scrip_code.strip(), "tabtype": "RESULTS"},
            "bse_financial_results",
        )

    def get_board_meetings(self, scrip_code: str) -> Any:
        return self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/BoardMeeting/w",
            {"scripcode": scrip_code.strip()},
            "bse_board_meetings",
        )

    def get_annual_reports(self, scrip_code: str) -> Any:
        return self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/AnnualReport_New/w",
            {"scripcode": scrip_code.strip()},
            "bse_annual_reports",
        )

    def get_company_header(self, scrip_code: str) -> Any:
        return self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/ComHeadernew/w",
            {"quotetype": "EQ", "scripcode": scrip_code.strip(), "seriesid": ""},
            "bse_company_information",
        )

    def get_scrip_header_data(self, scrip_code: str) -> Any:
        return self._get_json(
            "https://api.bseindia.com/BseIndiaAPI/api/getScripHeaderData/w",
            {"Debtflag": "", "scripcode": scrip_code.strip(), "seriesid": ""},
            "bse_company_information",
        )

    def get_bulk_deals(self) -> Any:
        raise RetrievalError(
            "BSE bulk deals API is unavailable (official public routes returned error page / HTTP 403).",
            status=403,
        )

    def get_block_deals(self) -> Any:
        raise RetrievalError(
            "BSE block deals API is unavailable (official public routes returned error page / HTTP 403).",
            status=403,
        )

    def get_disclosure_feed(self, category: str) -> bytes:
        feeds = {
            "Corporate Actions": ("bse_corporate_actions", "https://www.bseindia.com/data/XML/CorpActionFeed.aspx"),
            "Company Announcements": ("bse_announcements", "https://www.bseindia.com/data/xml/announcements.aspx"),
            "Financial Results": ("bse_financial_results", "https://www.bseindia.com/data/XML/FinancialResultsFeed.aspx"),
            "Board Meetings": ("bse_board_meetings", "https://www.bseindia.com/data/XML/BoardMeetingsFeed.aspx"),
            "Shareholding Pattern": ("bse_shareholding", "https://www.bseindia.com/Data/XML/ShareholdingPattern_Feed.aspx"),
            "Annual Reports": ("bse_annual_reports", "https://www.bseindia.com/Data/XML/AnnualReportFeed.aspx"),
        }
        feed = feeds.get(category)
        if not feed:
            raise RetrievalError("No verified BSE disclosure feed is registered for this category.")
        source_key, url = feed
        try:
            response = self.http.get(url)
            self._record_meta(getattr(response, "url", url) or url, response.status_code)
            mark_success(source_key, response.status_code)
            return response.content
        except RetrievalError as exc:
            self._record_meta(url, exc.status)
            mark_failure(source_key, exc.status, str(exc))
            raise
