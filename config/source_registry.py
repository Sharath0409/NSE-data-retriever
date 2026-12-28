from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class SourceRecord:
    exchange: str
    category: str
    official_source_name: str
    official_source_url: str
    retrieval_method: str
    expected_format: str
    last_successful_retrieval: Optional[str] = None
    http_status: Optional[int] = None
    data_available: bool = False
    source_verification_status: str = "Not tested"
    known_limitations: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


SOURCES = {
    "nse_equity_master": SourceRecord(
        "NSE", "Securities Information",
        "NSE Equity Securities Master",
        "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
        "HTTPS GET from official NSE archive",
        "CSV",
        known_limitations="Officially downloadable master; availability may vary.",
    ),
    "nse_bhavcopy": SourceRecord(
        "NSE", "Market Information",
        "NSE Daily Sec Bhavdata",
        "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{date}.csv",
        "HTTPS GET from official NSE archive",
        "CSV",
        known_limitations="Requires a valid trading date; generated only on market days.",
    ),
    "nse_connectivity": SourceRecord(
        "NSE", "Connectivity",
        "NSE India website",
        "https://www.nseindia.com/",
        "HTTPS GET",
        "HTML",
        known_limitations="Home-page access may be protected or region-dependent.",
    ),
    "bse_connectivity": SourceRecord(
        "BSE", "Connectivity",
        "BSE India website",
        "https://www.bseindia.com/",
        "HTTPS GET",
        "HTML",
        known_limitations="Home-page access may be protected or region-dependent.",
    ),
    "bse_bhavcopy": SourceRecord(
        "BSE", "Market Information",
        "BSE Equity Bhavcopy",
        "https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_YYYYMMDD_F_0000.CSV",
        "HTTPS GET from official BSE download URL",
        "CSV or compatible ZIP",
        known_limitations="Trading-date availability and exact CSV schema depend on BSE publication.",
    ),
    "nse_corporate_actions": SourceRecord(
        "NSE", "Corporate Actions", "NSE Corporate Actions",
        "https://www.nseindia.com/api/corporates-corporateActions",
        "HTTPS GET JSON from official NSE corporate-filings page",
        "JSON",
        known_limitations="Public endpoint may require normal exchange session behavior; small controlled requests recommended.",
    ),
    "nse_announcements": SourceRecord(
        "NSE", "Company Announcements", "NSE Corporate Announcements",
        "https://www.nseindia.com/api/corporate-announcements",
        "HTTPS GET JSON from official NSE corporate-filings page",
        "JSON",
        known_limitations="Large symbol-specific result sets; document links may use NSE archive hosts.",
    ),
    "nse_board_meetings": SourceRecord(
        "NSE", "Board Meetings", "NSE Board Meetings",
        "https://www.nseindia.com/api/corporate-board-meetings",
        "HTTPS GET JSON from official NSE corporate-filings page",
        "JSON",
    ),
    "nse_shareholding": SourceRecord(
        "NSE", "Shareholding Pattern", "NSE Shareholding Patterns",
        "https://www.nseindia.com/api/shareholding-patterns-sdd",
        "HTTPS GET JSON from official NSE corporate-filings page",
        "JSON",
    ),
    "nse_financial_results": SourceRecord(
        "NSE", "Financial Results", "NSE Corporate Financial Results",
        "https://www.nseindia.com/api/corporates-financial-results",
        "HTTPS GET JSON from official NSE corporate-filings page",
        "JSON",
        known_limitations="Records distinguish consolidated and standalone results, but detailed formats vary.",
    ),
    "nse_annual_reports": SourceRecord(
        "NSE", "Annual Reports", "NSE Annual Reports",
        "https://www.nseindia.com/api/annual-reports",
        "HTTPS GET JSON from official NSE corporate-filings page",
        "JSON",
    ),
    "nse_company_information": SourceRecord(
        "NSE", "Company Information", "NSE Equity Metadata and Company Directory",
        "https://www.nseindia.com/api/equity-metainfo",
        "HTTPS GET JSON from official NSE page",
        "JSON",
    ),
    "nse_block_deals": SourceRecord(
        "NSE", "Bulk & Block Deals", "NSE EGR Block Deals",
        "https://www.nseindia.com/api/NextApi/apiClient/egrApi",
        "HTTPS GET JSON from official NSE block-deals page",
        "JSON",
        known_limitations="Live response may be empty outside the block-deal window.",
    ),
    "bse_corporate_actions": SourceRecord(
        "BSE", "Corporate Actions", "BSE Corporate Action RSS",
        "https://www.bseindia.com/data/XML/CorpActionFeed.aspx",
        "HTTPS GET RSS/XML",
        "RSS/XML",
    ),
    "bse_announcements": SourceRecord(
        "BSE", "Company Announcements", "BSE Corporate Announcements RSS",
        "https://www.bseindia.com/data/xml/announcements.aspx",
        "HTTPS GET RSS/XML",
        "RSS/XML",
    ),
    "bse_financial_results": SourceRecord(
        "BSE", "Financial Results", "BSE Financial Results RSS",
        "https://www.bseindia.com/data/XML/FinancialResultsFeed.aspx",
        "HTTPS GET RSS/XML",
        "RSS/XML",
    ),
    "bse_board_meetings": SourceRecord(
        "BSE", "Board Meetings", "BSE Board Meetings RSS",
        "https://www.bseindia.com/data/XML/BoardMeetingsFeed.aspx",
        "HTTPS GET RSS/XML",
        "RSS/XML",
    ),
    "bse_shareholding": SourceRecord(
        "BSE", "Shareholding Pattern", "BSE Shareholding Pattern RSS",
        "https://www.bseindia.com/Data/XML/ShareholdingPattern_Feed.aspx",
        "HTTPS GET RSS/XML",
        "RSS/XML",
        known_limitations="Recent-only RSS feed; company-specific historical retrieval is unverified.",
    ),
    "bse_annual_reports": SourceRecord(
        "BSE", "Annual Reports", "BSE Annual Reports RSS",
        "https://www.bseindia.com/Data/XML/AnnualReportFeed.aspx",
        "HTTPS GET RSS/XML",
        "RSS/XML",
    ),
}

CATEGORIES = [
    "Corporate Actions", "Company Announcements", "Financial Results",
    "Board Meetings", "Shareholding Pattern", "Annual Reports",
    "Bulk & Block Deals", "Company Information", "Securities Information",
    "Market Information",
]


def mark_success(source_key: str, status: int, available: bool = True) -> None:
    record = SOURCES[source_key]
    record.last_successful_retrieval = datetime.now(timezone.utc).isoformat()
    record.http_status = status
    record.data_available = available
    record.source_verification_status = "Verified" if available else "Verified, no data"


def mark_failure(source_key: str, status: int | None = None, message: str = "") -> None:
    record = SOURCES[source_key]
    record.http_status = status
    record.data_available = False
    record.source_verification_status = "Unavailable"
    if message:
        record.known_limitations = message

