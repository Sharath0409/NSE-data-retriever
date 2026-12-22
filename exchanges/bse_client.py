from __future__ import annotations

from datetime import date
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from config.source_registry import mark_failure, mark_success
from exchanges.base_client import BaseExchangeClient
from retrieval.http_client import RetrievalError


class BSEClient(BaseExchangeClient):
    exchange_name = "BSE"

    def check_connectivity(self):
        try:
            response = self.http.get("https://www.bseindia.com/")
            mark_success("bse_connectivity", response.status_code)
            return {"exchange": "BSE", "status": "reachable", "http_status": response.status_code}
        except RetrievalError as exc:
            mark_failure("bse_connectivity", exc.status, str(exc))
            return {"exchange": "BSE", "status": "unavailable", "http_status": exc.status, "error": str(exc)}

    def get_bhavcopy(self, trading_date: date):
        date_text = trading_date.strftime("%Y%m%d")
        old_date_text = trading_date.strftime("%d%m%y")
        urls = [
            f"https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{date_text}_F_0000.CSV",
            f"https://www.bseindia.com/download/BhavCopy/Equity/EQ{old_date_text}_CSV.ZIP",
        ]
        try:
            last_error = None
            for url in urls:
                try:
                    response = self.http.get(url)
                except RetrievalError as exc:
                    last_error = exc
                    continue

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
            mark_failure(
                "bse_bhavcopy",
                getattr(response, "status_code", None),
                "Official URL did not return a valid ZIP archive.",
            )
            raise RetrievalError(
                "Official BSE response was not a valid ZIP archive.",
                getattr(response, "status_code", None),
            ) from exc
        except RetrievalError as exc:
            mark_failure("bse_bhavcopy", exc.status, str(exc))
            raise

    def get_disclosure_feed(self, category: str):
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
            mark_success(source_key, response.status_code)
            return response.content
        except RetrievalError as exc:
            mark_failure(source_key, exc.status, str(exc))
            raise
