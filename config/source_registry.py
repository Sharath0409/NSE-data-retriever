from __future__ import annotations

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
    server_side_company_filter: bool = False
    server_side_date_filter: bool = False
    connectivity_status: str = "Not assessed"
    schema_status: str = "Not assessed"
    data_status: str = "Not assessed"
    historical_status: str = "Not assessed"

    def as_dict(self) -> dict:
        return asdict(self)


SOURCES: dict[str, SourceRecord] = {
    "nse_equity_master": SourceRecord(
        "NSE", "Securities Master",
        "NSE Equity Securities Master",
        "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
        "HTTPS GET from official NSE archive",
        "CSV",
        known_limitations="Full listed equity master CSV; search filters are applied in memory after fresh download.",
        server_side_company_filter=False,
        server_side_date_filter=False,
        historical_status="Current master snapshot only (no historical snapshots).",
    ),
    "nse_bhavcopy": SourceRecord(
        "NSE", "Bhavcopy",
        "NSE Daily Sec Bhavdata",
        "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{date}.csv",
        "HTTPS GET from official NSE archive",
        "CSV",
        known_limitations="Requires a valid trading date; published only on market trading days.",
        server_side_company_filter=False,
        server_side_date_filter=True,
        historical_status="Single trading-date file per request.",
    ),
    "nse_connectivity": SourceRecord(
        "NSE", "Connectivity",
        "NSE India website",
        "https://www.nseindia.com/",
        "HTTPS GET",
        "HTML",
        known_limitations="Home-page availability may vary by network or Akamai policy.",
        historical_status="Not applicable (connectivity probe).",
    ),
    "nse_corporate_actions": SourceRecord(
        "NSE", "Corporate Actions",
        "NSE Corporate Actions API",
        "https://www.nseindia.com/api/corporates-corporateActions",
        "HTTPS GET JSON from official NSE corporate-filings interface",
        "JSON",
        known_limitations="Supports exchange-side symbol and from_date/to_date filtering.",
        server_side_company_filter=True,
        server_side_date_filter=True,
        historical_status="Historical / multi-year records subject to exchange retention.",
    ),
    "nse_announcements": SourceRecord(
        "NSE", "Company Announcements",
        "NSE Corporate Announcements API",
        "https://www.nseindia.com/api/corporate-announcements",
        "HTTPS GET JSON from official NSE corporate-filings interface",
        "JSON",
        known_limitations="Supports exchange-side symbol and from_date/to_date filtering; announcement type filter is applied client-side because NSE API ignores desc param.",
        server_side_company_filter=True,
        server_side_date_filter=True,
        historical_status="Historical / multi-year records subject to exchange retention.",
    ),
    "nse_financial_results": SourceRecord(
        "NSE", "Financial Results",
        "NSE Integrated Filing - Financials API",
        "https://www.nseindia.com/api/integrated-filing-results",
        "HTTPS GET JSON from official NSE integrated-filings interface",
        "JSON",
        known_limitations="Current financial filings endpoint (replaces legacy periodic results after Jan 2025); supports symbol filtering.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Integrated filing regime only (use legacy endpoint for pre-Feb 2025 periods).",
    ),
    "nse_financial_results_legacy": SourceRecord(
        "NSE", "Financial Results (Legacy)",
        "NSE Corporate Financial Results API (Legacy)",
        "https://www.nseindia.com/api/corporates-financial-results",
        "HTTPS GET JSON from official NSE corporate-filings interface",
        "JSON",
        known_limitations="Legacy periodic results endpoint; records generally stop around Jan 2025 after SEBI integrated filing transition.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Legacy historical filings only (generally stops around Jan 2025).",
    ),
    "nse_board_meetings": SourceRecord(
        "NSE", "Board Meetings",
        "NSE Board Meetings API",
        "https://www.nseindia.com/api/corporate-board-meetings",
        "HTTPS GET JSON from official NSE corporate-filings interface",
        "JSON",
        known_limitations="Supports exchange-side symbol and from_date/to_date filtering.",
        server_side_company_filter=True,
        server_side_date_filter=True,
        historical_status="Historical / multi-year records subject to exchange retention.",
    ),
    "nse_event_calendar": SourceRecord(
        "NSE", "Event Calendar",
        "NSE Corporate Event Calendar API",
        "https://www.nseindia.com/api/event-calendar",
        "HTTPS GET JSON from official NSE event-calendar interface",
        "JSON",
        known_limitations="Supports exchange-side symbol filtering.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Historical / upcoming event records subject to exchange retention.",
    ),
    "nse_shareholding": SourceRecord(
        "NSE", "Shareholding Pattern",
        "NSE Shareholding Patterns Master API",
        "https://www.nseindia.com/api/corporate-share-holdings-master",
        "HTTPS GET JSON from official NSE corporate-filings interface",
        "JSON",
        known_limitations="Supports exchange-side symbol filtering with quarterly history and XBRL links.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Multi-year quarterly history subject to exchange retention.",
    ),
    "nse_annual_reports": SourceRecord(
        "NSE", "Annual Reports",
        "NSE Annual Reports API",
        "https://www.nseindia.com/api/annual-reports",
        "HTTPS GET JSON from official NSE corporate-filings interface",
        "JSON",
        known_limitations="Supports exchange-side symbol filtering; PDF attachments hosted on nsearchives.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Multi-year annual report archive subject to exchange retention.",
    ),
    "nse_company_information": SourceRecord(
        "NSE", "Company Information",
        "NSE Equity Metadata and Company Directory API",
        "https://www.nseindia.com/api/equity-metainfo",
        "HTTPS GET JSON from official NSE interface",
        "JSON",
        known_limitations="Combines equity-metainfo and company-directory for the requested symbol.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Current company profile snapshot only.",
    ),
    "nse_bulk_deals": SourceRecord(
        "NSE", "Bulk Deals",
        "NSE Large Deals Snapshot (Bulk Deals)",
        "https://www.nseindia.com/api/snapshot-capital-market-largedeal",
        "HTTPS GET JSON from official NSE large-deals snapshot (latest session)",
        "JSON",
        known_limitations="Exchange provides latest trading-session snapshot only; symbol filter is applied client-side. Historical bulk-deals API returned HTTP 503.",
        server_side_company_filter=False,
        server_side_date_filter=False,
        historical_status="Latest trading session snapshot only (historical API HTTP 503).",
    ),
    "nse_block_deals": SourceRecord(
        "NSE", "Block Deals",
        "NSE Large Deals Snapshot (Block Deals)",
        "https://www.nseindia.com/api/snapshot-capital-market-largedeal",
        "HTTPS GET JSON from official NSE large-deals snapshot (latest session)",
        "JSON",
        known_limitations="Exchange provides latest trading-session snapshot only; symbol filter is applied client-side. Historical block-deals API returned HTTP 503.",
        server_side_company_filter=False,
        server_side_date_filter=False,
        historical_status="Latest trading session snapshot only (historical API HTTP 503).",
    ),
    "bse_connectivity": SourceRecord(
        "BSE", "Connectivity",
        "BSE India website",
        "https://www.bseindia.com/",
        "HTTPS GET",
        "HTML",
        known_limitations="Home-page session cookies are initialized before querying official public api.bseindia.com JSON endpoints.",
        historical_status="Not applicable (connectivity probe).",
    ),
    "bse_equity_master": SourceRecord(
        "BSE", "Securities Master",
        "BSE List of Scrip Data API",
        "https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w",
        "HTTPS GET JSON from official api.bseindia.com (with homepage session)",
        "JSON",
        known_limitations="Supports server-side Scripcode filter; name/symbol/ISIN search fetches active equity list live and filters in memory.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Current active equity master only (no historical snapshots).",
    ),
    "bse_bhavcopy": SourceRecord(
        "BSE", "Bhavcopy",
        "BSE Equity Bhavcopy",
        "https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_YYYYMMDD_F_0000.CSV",
        "HTTPS GET from official BSE download URL",
        "CSV or compatible ZIP",
        known_limitations="Requires a valid trading date; legacy EQDDMMYY_CSV.ZIP now returns HTML.",
        server_side_company_filter=False,
        server_side_date_filter=True,
        historical_status="Single trading-date file per request.",
    ),
    "bse_corporate_actions": SourceRecord(
        "BSE", "Corporate Actions",
        "BSE Corporate Actions API",
        "https://api.bseindia.com/BseIndiaAPI/api/DefaultData/w",
        "HTTPS GET JSON from official api.bseindia.com (with homepage session)",
        "JSON",
        known_limitations="Supports server-side scripcode and Fdate/TDate filtering.",
        server_side_company_filter=True,
        server_side_date_filter=True,
        historical_status="Historical coverage depends on the API response window.",
    ),
    "bse_announcements": SourceRecord(
        "BSE", "Company Announcements",
        "BSE Corporate Announcements API",
        "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w",
        "HTTPS GET JSON from official api.bseindia.com (with homepage session)",
        "JSON",
        known_limitations="Supports server-side strScrip, strPrevDate/strToDate (max 365-day window), strCat, and pageno pagination.",
        server_side_company_filter=True,
        server_side_date_filter=True,
        historical_status="Maximum 365-day window per request; multi-page retrieval capped at safety limit.",
    ),
    "bse_financial_results": SourceRecord(
        "BSE", "Financial Results",
        "BSE Financial Results Summary API",
        "https://api.bseindia.com/BseIndiaAPI/api/TabResults_PAR/w",
        "HTTPS GET JSON from official api.bseindia.com (with homepage session)",
        "JSON",
        known_limitations="Returns latest quarterly/FY summary metrics (Revenue, Net Profit, EPS, OPM, NPM) for the requested scripcode; full historical PDF filings are available via Announcements.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Summary data only; complete historical filing archive not provided.",
    ),
    "bse_board_meetings": SourceRecord(
        "BSE", "Board Meetings",
        "BSE Board Meetings API",
        "https://api.bseindia.com/BseIndiaAPI/api/BoardMeeting/w",
        "HTTPS GET JSON from official api.bseindia.com (with homepage session)",
        "JSON",
        known_limitations="Supports server-side scripcode filtering.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Coverage depends on API response window; publication timestamps unavailable.",
    ),
    "bse_shareholding": SourceRecord(
        "BSE", "Shareholding Pattern",
        "BSE Shareholding Pattern RSS",
        "https://www.bseindia.com/Data/XML/ShareholdingPattern_Feed.aspx",
        "HTTPS GET RSS/XML (recent-only public feed)",
        "RSS/XML",
        known_limitations="UNVERIFIED for company-specific historical access: official recent-only RSS feed is live, but no server-side company-filtered BSE shareholding API was accessible without bypassing restrictions.",
        server_side_company_filter=False,
        server_side_date_filter=False,
        historical_status="Recent RSS snapshot only; company-specific history unverified.",
    ),
    "bse_annual_reports": SourceRecord(
        "BSE", "Annual Reports",
        "BSE Annual Reports API",
        "https://api.bseindia.com/BseIndiaAPI/api/AnnualReport_New/w",
        "HTTPS GET JSON from official api.bseindia.com (with homepage session)",
        "JSON",
        known_limitations="Supports server-side scripcode filtering with direct PDFDownload links.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Company-specific API coverage; historical completeness depends on exchange response.",
    ),
    "bse_company_information": SourceRecord(
        "BSE", "Company Information",
        "BSE Company Header and Scrip Data API",
        "https://api.bseindia.com/BseIndiaAPI/api/ComHeadernew/w",
        "HTTPS GET JSON from official api.bseindia.com (with homepage session)",
        "JSON",
        known_limitations="Combines ComHeadernew, getScripHeaderData, and ListofScripData for the requested scripcode.",
        server_side_company_filter=True,
        server_side_date_filter=False,
        historical_status="Current company profile snapshot only.",
    ),
    "bse_bulk_deals": SourceRecord(
        "BSE", "Bulk Deals",
        "BSE Bulk Deals (Not Accessible)",
        "https://www.bseindia.com/markets/equity/EQReports/bulk_deals.aspx",
        "Unavailable (public API endpoints returned error page / HTTP 403)",
        "HTML/JSON",
        source_verification_status="Unavailable",
        known_limitations="NOT IMPLEMENTED: BSE bulk deals page is an Angular SPA shell and probed public API routes returned error_Bse.html or HTTP 403. Access restrictions are not bypassed.",
        server_side_company_filter=False,
        server_side_date_filter=False,
        connectivity_status="Unavailable",
        schema_status="Not applicable",
        data_status="Unavailable",
        historical_status="Unavailable (HTTP 403 / error page).",
    ),
    "bse_block_deals": SourceRecord(
        "BSE", "Block Deals",
        "BSE Block Deals (Not Accessible)",
        "https://www.bseindia.com/markets/equity/EQReports/block_deals.aspx",
        "Unavailable (public API endpoints returned error page / HTTP 403)",
        "HTML/JSON",
        source_verification_status="Unavailable",
        known_limitations="NOT IMPLEMENTED: BSE block deals page is an Angular SPA shell and probed public API routes returned error_Bse.html or HTTP 403. Access restrictions are not bypassed.",
        server_side_company_filter=False,
        server_side_date_filter=False,
        connectivity_status="Unavailable",
        schema_status="Not applicable",
        data_status="Unavailable",
        historical_status="Unavailable (HTTP 403 / error page).",
    ),
}

CATEGORIES = [
    "Corporate Actions",
    "Company Announcements",
    "Financial Results",
    "Board Meetings",
    "Shareholding Pattern",
    "Annual Reports",
    "Bulk Deals",
    "Block Deals",
    "Company Information",
    "Securities Master",
    "Bhavcopy",
]


def mark_success(source_key: str, status: int, available: bool = True) -> None:
    """Record HTTP endpoint reachability without asserting schema validity or completeness."""
    record = SOURCES[source_key]
    record.last_successful_retrieval = datetime.now(timezone.utc).isoformat()
    record.http_status = status
    record.data_available = False
    record.connectivity_status = "Reachable"
    if record.schema_status not in {"Schema validated", "Schema mismatch"}:
        record.schema_status = "Not assessed"
    record.data_status = "Pending validation" if available else "No data returned"
    record.source_verification_status = (
        "Reachable (unvalidated)" if available else "Reachable, no data"
    )


def mark_schema_result(
    source_key: str,
    status: Optional[int],
    frame_available: bool,
    schema_valid: bool,
    truncated: bool = False,
) -> None:
    record = SOURCES[source_key]
    record.http_status = status
    record.connectivity_status = "Reachable"
    if not schema_valid:
        record.schema_status = "Schema mismatch"
        record.data_status = "Unverified schema"
        record.data_available = False
        record.source_verification_status = "Schema mismatch"
        return
    record.schema_status = "Schema validated"
    record.data_available = frame_available
    if not frame_available:
        record.data_status = "No data returned"
        record.source_verification_status = "Verified, no data"
    elif truncated:
        record.data_status = "Partial data returned (capped)"
        record.source_verification_status = "Partial (pagination cap reached)"
    else:
        record.data_status = "Data returned"
        record.source_verification_status = "Verified"


def mark_failure(source_key: str, status: Optional[int] = None, message: str = "") -> None:
    record = SOURCES[source_key]
    record.http_status = status
    record.data_available = False
    record.connectivity_status = "Unavailable"
    record.schema_status = "Not assessed"
    record.data_status = "Unavailable"
    record.source_verification_status = "Unavailable"
    if message:
        record.known_limitations = message
