from __future__ import annotations

from datetime import date
from typing import Any, Optional

import pandas as pd

from config.source_registry import SOURCES, mark_schema_result
from exchanges.bse_client import BSEClient
from exchanges.nse_client import NSEClient
from modules.announcements import (
    normalize_bse_announcements_api,
    normalize_nse_announcements,
)
from modules.annual_reports import (
    normalize_bse_annual_reports_api,
    normalize_nse_annual_reports,
)
from modules.board_meetings import (
    normalize_bse_board_meetings_api,
    normalize_nse_board_meetings,
)
from modules.bulk_block_deals import (
    normalize_nse_block_deals_snapshot,
    normalize_nse_bulk_deals_snapshot,
)
from modules.company_information import (
    normalize_bse_company_information,
    normalize_nse_company_information,
)
from modules.corporate_actions import (
    normalize_bse_corporate_actions_api,
    normalize_nse_corporate_actions,
)
from modules.financial_results import (
    normalize_bse_financial_results_api,
    normalize_nse_financial_results,
    normalize_nse_integrated_results,
)
from modules.securities_information import (
    parse_bse_equity_master,
    parse_nse_equity_master,
)
from modules.shareholding import (
    normalize_bse_shareholding,
    normalize_nse_shareholding,
)
from retrieval.csv_parser import parse_csv
from retrieval.http_client import RetrievalError
from retrieval.xml_parser import parse_rss_items
from services.company_search import search_companies
from services.data_normalizer import normalize_isin, normalize_symbol
from services.data_validator import is_valid_symbol, validate_dataframe
from services.retrieval_metadata import (
    FRESHLY_RETRIEVED,
    NO_RECORDS,
    PUB_TIME_UNAVAILABLE,
    RETRIEVAL_FAILED,
    SOURCE_UNAVAILABLE,
    RetrievalResult,
    compute_freshness_state,
    extract_latest_publication_timestamp,
    utc_now_iso,
)


def _extract_pub_ts(frame: pd.DataFrame) -> Optional[str]:
    if frame is None or frame.empty:
        return None
    for col in ("publication_timestamp", "broadcast_date", "announcement_date", "submission_date", "trade_date"):
        if col in frame.columns:
            found = extract_latest_publication_timestamp(frame[col].tolist())
            if found:
                return found
    return None


def _extract_company_name(frame: pd.DataFrame, fallback: str = "") -> str:
    if frame is not None and not frame.empty:
        for col in ("company", "NAME OF COMPANY", "companyName"):
            if col in frame.columns:
                vals = [str(v).strip() for v in frame[col].tolist() if str(v).strip() not in ("", "None", "nan")]
                if vals:
                    return vals[0]
    return fallback


BSE_ANNOUNCEMENTS_PAGE_SIZE = 50
BSE_ANNOUNCEMENTS_MAX_PAGES = 20

REQUIRED_SCHEMA_COLUMNS: dict[tuple[str, str], tuple[str, ...]] = {
    ("NSE", "Corporate Actions"): ("symbol", "action"),
    ("BSE", "Corporate Actions"): ("security_code", "action"),
    ("NSE", "Company Announcements"): ("symbol", "subject"),
    ("BSE", "Company Announcements"): ("security_code", "subject"),
    ("NSE", "Financial Results"): ("symbol", "company"),
    ("BSE", "Financial Results"): ("security_code", "metric"),
    ("NSE", "Board Meetings"): ("symbol", "meeting_date"),
    ("BSE", "Board Meetings"): ("security_code", "meeting_date"),
    ("NSE", "Shareholding Pattern"): ("symbol", "reporting_period"),
    ("BSE", "Shareholding Pattern"): ("security_code", "details"),
    ("NSE", "Annual Reports"): ("company", "financial_year"),
    ("BSE", "Annual Reports"): ("security_code", "financial_year"),
    ("NSE", "Company Information"): ("symbol", "isin"),
    ("BSE", "Company Information"): ("security_code", "isin"),
    ("NSE", "Bulk Deals"): ("symbol", "deal_type"),
    ("NSE", "Block Deals"): ("symbol", "deal_type"),
    ("NSE", "Securities Master"): ("SYMBOL",),
    ("BSE", "Securities Master"): ("SECURITY_CODE", "SYMBOL"),
}


def _extract_bse_rowcnt(payload: Any) -> Optional[int]:
    if not isinstance(payload, dict):
        return None
    table1 = payload.get("Table1")
    if isinstance(table1, list) and table1 and isinstance(table1[0], dict):
        raw = table1[0].get("ROWCNT")
        try:
            return int(raw) if raw is not None else None
        except (TypeError, ValueError):
            return None
    return None


def _bse_announcement_pages(
    client: BSEClient,
    scrip_code: str,
    from_date: Optional[date],
    to_date: Optional[date],
    max_pages: int = BSE_ANNOUNCEMENTS_MAX_PAGES,
) -> tuple[Any, dict[str, Any]]:
    """Fetch BSE announcement pages using Table1.ROWCNT with a bounded page cap."""
    merged_payload: Any = None
    merged_rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    reported_total: Optional[int] = None
    pages_fetched = 0
    truncated = False

    for page in range(1, max_pages + 1):
        payload = client.get_announcements(
            scrip_code=scrip_code,
            from_date=from_date,
            to_date=to_date,
            page=page,
        )
        pages_fetched = page

        if isinstance(payload, dict):
            if "Table" not in payload or not isinstance(payload.get("Table"), list):
                return payload, {
                    "pages_fetched": pages_fetched,
                    "reported_total": reported_total,
                    "fetched_count": 0,
                    "is_complete": False,
                    "truncated": False,
                    "valid_shape": False,
                }
            table = payload["Table"]
            if merged_payload is None:
                merged_payload = dict(payload)
            if reported_total is None:
                reported_total = _extract_bse_rowcnt(payload)
        elif isinstance(payload, list):
            table = payload
            if merged_payload is None:
                merged_payload = []
        else:
            return payload, {
                "pages_fetched": pages_fetched,
                "reported_total": reported_total,
                "fetched_count": 0,
                "is_complete": False,
                "truncated": False,
                "valid_shape": False,
            }

        added = 0
        for row in table:
            if not isinstance(row, dict):
                continue
            news_id = str(row.get("NEWSID") or "").strip()
            if news_id:
                if news_id in seen_ids:
                    continue
                seen_ids.add(news_id)
            merged_rows.append(row)
            added += 1

        if not table or added == 0:
            break
        if reported_total is not None and len(merged_rows) >= reported_total:
            break
        if reported_total is None and len(table) < BSE_ANNOUNCEMENTS_PAGE_SIZE:
            break
        if page == max_pages:
            truncated = True

    if isinstance(merged_payload, dict):
        merged_payload["Table"] = merged_rows
        result_payload: Any = merged_payload
    elif isinstance(merged_payload, list):
        result_payload = merged_rows
    else:
        result_payload = {"Table": []}

    return result_payload, {
        "pages_fetched": pages_fetched,
        "reported_total": reported_total,
        "fetched_count": len(merged_rows),
        "is_complete": not truncated,
        "truncated": truncated,
        "valid_shape": True,
    }


def _has_non_empty_value(series: pd.Series) -> bool:
    for val in series.tolist():
        if val is not None and str(val).strip() not in ("", "None", "nan", "NaT"):
            return True
    return False


def _validate_result_schema(
    exchange: str,
    category: str,
    frame: Optional[pd.DataFrame],
    raw_valid_shape: bool = True,
) -> bool:
    if not raw_valid_shape or frame is None:
        return False
    if frame.empty:
        return True
    required = REQUIRED_SCHEMA_COLUMNS.get((exchange, category))
    if not required:
        return len(frame.columns) > 0
    for col in required:
        if col not in frame.columns or not _has_non_empty_value(frame[col]):
            return False
    return True


def _failure_result(
    exchange: str,
    category: str,
    source_key: str,
    identifier: str,
    company: str,
    exc: Exception,
    request_url: str = "",
    http_status: Optional[int] = None,
    filter_note: str = "",
) -> RetrievalResult:
    source = SOURCES.get(source_key)
    status = http_status if http_status is not None else getattr(exc, "status", None)
    freshness = compute_freshness_state(
        http_status=status,
        record_count=0,
        publication_timestamp=None,
        error=str(exc),
    )
    return RetrievalResult(
        exchange=exchange,
        company=company,
        identifier=identifier,
        category=category,
        source_name=source.official_source_name if source else category,
        source_url=source.official_source_url if source else "",
        request_url=request_url or (source.official_source_url if source else ""),
        retrieval_method=source.retrieval_method if source else "HTTPS GET",
        publication_timestamp=None,
        retrieval_timestamp=utc_now_iso(),
        http_status=status,
        record_count=0,
        freshness_state=freshness,
        status_message=str(exc),
        filter_note=filter_note,
        data=pd.DataFrame(),
        ok=False,
    )


def _success_result(
    exchange: str,
    category: str,
    source_key: str,
    identifier: str,
    company: str,
    frame: pd.DataFrame,
    request_url: str,
    http_status: Optional[int],
    publication_timestamp: Optional[str] = None,
    filter_note: str = "",
    status_message: str = "",
    raw_valid_shape: bool = True,
    truncated: bool = False,
) -> RetrievalResult:
    source = SOURCES[source_key]
    pub_ts = publication_timestamp or _extract_pub_ts(frame)
    count = len(frame) if frame is not None else 0
    schema_valid = _validate_result_schema(exchange, category, frame, raw_valid_shape=raw_valid_shape)
    mark_schema_result(
        source_key,
        http_status,
        frame_available=count > 0,
        schema_valid=schema_valid,
        truncated=truncated,
    )
    freshness = compute_freshness_state(
        http_status=http_status,
        record_count=count,
        publication_timestamp=pub_ts,
    )
    if not status_message:
        if not schema_valid:
            status_message = "Exchange returned HTTP 200, but response schema did not match expected fields."
            freshness = RETRIEVAL_FAILED
        elif freshness == NO_RECORDS:
            status_message = "Live exchange request succeeded, but no matching records were returned."
        elif truncated:
            status_message = f"Partially retrieved {count} record(s) (pagination cap reached); narrow date range for complete results."
        elif freshness == PUB_TIME_UNAVAILABLE:
            status_message = f"Freshly retrieved {count} record(s); exchange did not provide a publication timestamp."
        else:
            status_message = f"Freshly retrieved {count} record(s) from official exchange source."
    return RetrievalResult(
        exchange=exchange,
        company=_extract_company_name(frame, company),
        identifier=identifier,
        category=category,
        source_name=source.official_source_name,
        source_url=source.official_source_url,
        request_url=request_url,
        retrieval_method=source.retrieval_method,
        publication_timestamp=pub_ts,
        retrieval_timestamp=utc_now_iso(),
        http_status=http_status,
        record_count=count,
        freshness_state=freshness,
        status_message=status_message,
        filter_note=filter_note,
        data=frame if frame is not None else pd.DataFrame(),
        ok=schema_valid,
    )


def _looks_like_isin(value: str) -> bool:
    clean = normalize_isin(value)
    return len(clean) == 12 and clean.startswith("IN")


def _resolve_nse_identifier(
    client: NSEClient,
    query: str,
    search_mode: str = "auto",
) -> tuple[str, str]:
    """Return (symbol, company_name) using live lookup only when needed."""
    clean = (query or "").strip()
    if not clean:
        return "", ""
    if search_mode == "symbol" or (search_mode == "auto" and is_valid_symbol(clean) and " " not in clean and not _looks_like_isin(clean)):
        return normalize_symbol(clean), ""
    hits = client.resolve_company(clean)
    if not hits:
        raise ValueError(f"No listed NSE company matched '{clean}'.")
    return hits[0]["symbol"], hits[0]["company"]


def _resolve_bse_identifier(
    client: BSEClient,
    query: str,
    search_mode: str = "auto",
) -> tuple[str, str, str]:
    """Return (security_code, symbol, company_name) using live lookup when needed."""
    clean = (query or "").strip()
    if not clean:
        return "", "", ""
    if search_mode == "security_code" or (search_mode == "auto" and clean.isdigit() and 5 <= len(clean) <= 6):
        return clean, "", ""
    hits = client.resolve_company(clean)
    if not hits:
        raise ValueError(f"No active BSE equity matched '{clean}'.")
    return hits[0]["security_code"], hits[0]["symbol"], hits[0]["company"]


def _filter_by_announcement_type(frame: pd.DataFrame, ann_type: str) -> tuple[pd.DataFrame, bool]:
    clean = (ann_type or "").strip()
    if not clean or clean.lower() == "all" or frame.empty:
        return frame, False
    mask = pd.Series(False, index=frame.index)
    for col in ("category", "subcategory", "subject", "description"):
        if col in frame.columns:
            mask |= frame[col].astype("string").fillna("").str.contains(clean, case=False, regex=False)
    return frame.loc[mask].copy(), True


def retrieve_live_data(
    exchange: str,
    category: str,
    query: str = "",
    search_mode: str = "auto",
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    announcement_type: str = "",
    financial_period: str = "Quarterly",
    financial_source: str = "integrated",
    trading_date: Optional[date] = None,
    nse_client: Optional[NSEClient] = None,
    bse_client: Optional[BSEClient] = None,
) -> RetrievalResult:
    """Execute a fresh, uncached live retrieval for the requested exchange and category."""
    exch = exchange.strip().upper()
    if from_date and to_date and from_date > to_date:
        return RetrievalResult(
            exchange=exch,
            company="",
            identifier=query.strip(),
            category=category,
            source_name="Validation",
            source_url="",
            request_url="",
            retrieval_method="",
            publication_timestamp=None,
            retrieval_timestamp=utc_now_iso(),
            http_status=None,
            record_count=0,
            freshness_state=RETRIEVAL_FAILED,
            status_message="From date must be on or before To date.",
            data=pd.DataFrame(),
            ok=False,
        )

    if exch == "NSE":
        client = nse_client or NSEClient()
        return _retrieve_nse(
            client=client,
            category=category,
            query=query,
            search_mode=search_mode,
            from_date=from_date,
            to_date=to_date,
            announcement_type=announcement_type,
            financial_period=financial_period,
            financial_source=financial_source,
            trading_date=trading_date,
        )
    if exch == "BSE":
        client = bse_client or BSEClient()
        return _retrieve_bse(
            client=client,
            category=category,
            query=query,
            search_mode=search_mode,
            from_date=from_date,
            to_date=to_date,
            announcement_type=announcement_type,
            trading_date=trading_date,
        )
    raise ValueError(f"Unsupported exchange: {exchange}")


def _retrieve_nse(
    client: NSEClient,
    category: str,
    query: str,
    search_mode: str,
    from_date: Optional[date],
    to_date: Optional[date],
    announcement_type: str,
    financial_period: str,
    financial_source: str,
    trading_date: Optional[date],
) -> RetrievalResult:
    source_key_map = {
        "Corporate Actions": "nse_corporate_actions",
        "Company Announcements": "nse_announcements",
        "Financial Results": "nse_financial_results" if financial_source == "integrated" else "nse_financial_results_legacy",
        "Board Meetings": "nse_board_meetings",
        "Shareholding Pattern": "nse_shareholding",
        "Annual Reports": "nse_annual_reports",
        "Bulk Deals": "nse_bulk_deals",
        "Block Deals": "nse_block_deals",
        "Company Information": "nse_company_information",
        "Securities Master": "nse_equity_master",
        "Bhavcopy": "nse_bhavcopy",
    }
    source_key = source_key_map.get(category, "nse_connectivity")
    symbol = ""
    company = ""

    try:
        if category == "Securities Master":
            raw = client.get_equity_master()
            frame = parse_nse_equity_master(raw)
            note = "Full listed NSE equity master retrieved live."
            if query.strip():
                field_map = {
                    "auto": "all",
                    "company": "company",
                    "symbol": "symbol",
                    "isin": "isin",
                    "security_code": "all",
                }
                frame = search_companies(frame, query.strip(), field_map.get(search_mode, "all"))
                note = "NSE archive provides full EQUITY_L.csv only; search filter applied in memory to freshly retrieved CSV."
            return _success_result(
                "NSE", category, source_key, query.strip() or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Bhavcopy":
            if trading_date is None:
                raise ValueError("Please select a trading date for Bhavcopy retrieval.")
            raw = client.get_bhavcopy(trading_date)
            frame = validate_dataframe(parse_csv(raw))
            note = f"Official NSE bhavcopy file for {trading_date.isoformat()}."
            if query.strip():
                frame = search_companies(frame, query.strip(), "all")
                note += " Company/symbol filter applied in memory to freshly retrieved daily file."
            return _success_result(
                "NSE", category, source_key, query.strip() or trading_date.isoformat(), company, frame,
                client.last_request_url, client.last_http_status,
                publication_timestamp=trading_date.isoformat(),
                filter_note=note,
            )

        if category == "Bulk Deals":
            payload = client.get_bulk_deals()
            frame = normalize_nse_bulk_deals_snapshot(payload)
            as_on = str(payload.get("as_on_date") or "").strip() if isinstance(payload, dict) else ""
            note = "Exchange snapshot returns latest trading session only (no server-side symbol/date parameters)."
            if query.strip() and not frame.empty:
                symbol, company = _resolve_nse_identifier(client, query, search_mode)
                frame = search_companies(frame, symbol, "symbol")
                note += f" Filtered client-side for {symbol}."
            return _success_result(
                "NSE", category, source_key, symbol or query.strip() or "MARKET", company, frame,
                client.last_request_url, client.last_http_status,
                publication_timestamp=as_on or None, filter_note=note,
            )

        if category == "Block Deals":
            payload = client.get_block_deals()
            frame = normalize_nse_block_deals_snapshot(payload)
            as_on = str(payload.get("as_on_date") or "").strip() if isinstance(payload, dict) else ""
            note = "Exchange snapshot returns latest trading session only (no server-side symbol/date parameters)."
            if query.strip() and not frame.empty:
                symbol, company = _resolve_nse_identifier(client, query, search_mode)
                frame = search_companies(frame, symbol, "symbol")
                note += f" Filtered client-side for {symbol}."
            return _success_result(
                "NSE", category, source_key, symbol or query.strip() or "MARKET", company, frame,
                client.last_request_url, client.last_http_status,
                publication_timestamp=as_on or None, filter_note=note,
            )

        if query.strip():
            symbol, company = _resolve_nse_identifier(client, query, search_mode)

        if category == "Corporate Actions":
            payload = client.get_corporate_actions(symbol, from_date=from_date, to_date=to_date)
            frame = normalize_nse_corporate_actions(payload)
            note = "Symbol and date range passed directly to NSE Corporate Actions API."
            return _success_result(
                "NSE", category, source_key, symbol or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Company Announcements":
            payload = client.get_announcements(symbol, from_date=from_date, to_date=to_date)
            frame = normalize_nse_announcements(payload)
            frame, type_filtered = _filter_by_announcement_type(frame, announcement_type)
            note = "Symbol and date range passed directly to NSE Announcements API."
            if type_filtered:
                note += f" Announcement type '{announcement_type}' filtered client-side (NSE API ignores desc parameter)."
            return _success_result(
                "NSE", category, source_key, symbol or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Financial Results":
            if financial_source == "integrated":
                payload = client.get_integrated_financial_results(symbol)
                frame = normalize_nse_integrated_results(payload)
                note = "Symbol passed directly to NSE Integrated Filing - Financials API (latest regime)."
            else:
                payload = client.get_financial_results(symbol, period=financial_period)
                frame = normalize_nse_financial_results(payload)
                note = f"Symbol and period='{financial_period}' passed directly to legacy NSE Financial Results API."
            return _success_result(
                "NSE", category, source_key, symbol or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Board Meetings":
            payload = client.get_board_meetings(symbol, from_date=from_date, to_date=to_date)
            frame = normalize_nse_board_meetings(payload)
            note = "Symbol and date range passed directly to NSE Board Meetings API."
            return _success_result(
                "NSE", category, source_key, symbol or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Shareholding Pattern":
            payload = client.get_shareholding(symbol)
            frame = normalize_nse_shareholding(payload)
            note = "Symbol passed directly to NSE Shareholding Patterns Master API."
            return _success_result(
                "NSE", category, source_key, symbol or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Annual Reports":
            if not symbol:
                raise ValueError("Please enter a company name, symbol, or ISIN for NSE Annual Reports.")
            payload = client.get_annual_reports(symbol)
            frame = normalize_nse_annual_reports(payload)
            note = "Symbol passed directly to NSE Annual Reports API."
            return _success_result(
                "NSE", category, source_key, symbol, company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Company Information":
            if not symbol:
                raise ValueError("Please enter a company name, symbol, or ISIN for Company Information.")
            meta = client.get_equity_metainfo(symbol)
            meta_url = client.last_request_url
            meta_status = client.last_http_status
            try:
                directory = client.get_company_directory(symbol)
            except RetrievalError:
                directory = []
            frame = normalize_nse_company_information(meta, directory)
            note = "Symbol passed directly to NSE equity-metainfo and company-directory APIs."
            return _success_result(
                "NSE", category, source_key, symbol, meta.get("companyName", company) if isinstance(meta, dict) else company,
                frame, meta_url, meta_status, filter_note=note,
            )

        raise ValueError(f"Unsupported NSE category: {category}")
    except (RetrievalError, ValueError) as exc:
        return _failure_result(
            "NSE", category, source_key, symbol or query.strip(), company,
            exc, request_url=client.last_request_url, http_status=getattr(exc, "status", client.last_http_status),
        )


def _retrieve_bse(
    client: BSEClient,
    category: str,
    query: str,
    search_mode: str,
    from_date: Optional[date],
    to_date: Optional[date],
    announcement_type: str,
    trading_date: Optional[date],
) -> RetrievalResult:
    source_key_map = {
        "Corporate Actions": "bse_corporate_actions",
        "Company Announcements": "bse_announcements",
        "Financial Results": "bse_financial_results",
        "Board Meetings": "bse_board_meetings",
        "Shareholding Pattern": "bse_shareholding",
        "Annual Reports": "bse_annual_reports",
        "Bulk Deals": "bse_bulk_deals",
        "Block Deals": "bse_block_deals",
        "Company Information": "bse_company_information",
        "Securities Master": "bse_equity_master",
        "Bhavcopy": "bse_bhavcopy",
    }
    source_key = source_key_map.get(category, "bse_connectivity")
    scrip_code = ""
    symbol = ""
    company = ""

    try:
        if category in {"Bulk Deals", "Block Deals"}:
            raise RetrievalError(
                f"BSE {category.lower()} API is currently unavailable (official public routes returned error page / HTTP 403). Access restrictions are not bypassed.",
                status=403,
            )

        if category == "Securities Master":
            if query.strip() and query.strip().isdigit() and 5 <= len(query.strip()) <= 6:
                rows = client.get_equity_master(scrip_code=query.strip())
                frame = parse_bse_equity_master(rows)
                note = "BSE security code passed directly to ListofScripData API."
            else:
                rows = client.get_equity_master()
                frame = parse_bse_equity_master(rows)
                note = "Full active BSE equity master retrieved live."
                if query.strip():
                    field_map = {
                        "auto": "all",
                        "company": "company",
                        "symbol": "symbol",
                        "security_code": "security_code",
                        "isin": "isin",
                    }
                    frame = search_companies(frame, query.strip(), field_map.get(search_mode, "all"))
                    note = "BSE ListofScripData filters server-side by Scripcode only; name/symbol/ISIN filter applied in memory to freshly retrieved list."
            return _success_result(
                "BSE", category, source_key, query.strip() or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Bhavcopy":
            if trading_date is None:
                raise ValueError("Please select a trading date for Bhavcopy retrieval.")
            raw = client.get_bhavcopy(trading_date)
            frame = validate_dataframe(parse_csv(raw))
            note = f"Official BSE bhavcopy file for {trading_date.isoformat()}."
            if query.strip():
                frame = search_companies(frame, query.strip(), "all")
                note += " Company/symbol/code filter applied in memory to freshly retrieved daily file."
            return _success_result(
                "BSE", category, source_key, query.strip() or trading_date.isoformat(), company, frame,
                client.last_request_url, client.last_http_status,
                publication_timestamp=trading_date.isoformat(), filter_note=note,
            )

        if category == "Shareholding Pattern":
            content = client.get_disclosure_feed("Shareholding Pattern")
            rss = parse_rss_items(content)
            frame = normalize_bse_shareholding(rss)
            note = "Official BSE recent-only RSS feed (no server-side company/date filtering available without restricted interfaces)."
            if query.strip() and not frame.empty:
                frame = search_companies(frame, query.strip(), "all")
                note += f" Filtered client-side for '{query.strip()}'."
            return _success_result(
                "BSE", category, source_key, query.strip() or "RECENT", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if query.strip():
            scrip_code, symbol, company = _resolve_bse_identifier(client, query, search_mode)

        if category == "Corporate Actions":
            payload = client.get_corporate_actions(scrip_code=scrip_code, from_date=from_date, to_date=to_date)
            frame = normalize_bse_corporate_actions_api(payload)
            note = "BSE security code and date range passed directly to DefaultData API."
            return _success_result(
                "BSE", category, source_key, scrip_code or "ALL", company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Company Announcements":
            payload, page_meta = _bse_announcement_pages(client, scrip_code, from_date, to_date)
            frame = normalize_bse_announcements_api(payload)
            frame, type_filtered = _filter_by_announcement_type(frame, announcement_type)
            total_desc = (
                f" of {page_meta['reported_total']} reported"
                if page_meta["reported_total"] is not None
                else ""
            )
            note = (
                "BSE security code and date range passed directly to AnnSubCategoryGetData API "
                "(defaults to trailing 365 days when dates omitted; API max is 365 days). "
                f"Fetched {page_meta['pages_fetched']} page(s) "
                f"({page_meta['fetched_count']}{total_desc} record(s))."
            )
            if page_meta["truncated"]:
                note += (
                    f" Truncated at {BSE_ANNOUNCEMENTS_MAX_PAGES}-page safety cap; "
                    "narrow the date range for complete results."
                )
            if type_filtered:
                note += f" Announcement type '{announcement_type}' filtered client-side across all fetched pages."
            return _success_result(
                "BSE", category, source_key, scrip_code or "ALL", company, frame,
                client.last_request_url, client.last_http_status,
                filter_note=note,
                raw_valid_shape=page_meta["valid_shape"],
                truncated=page_meta["truncated"],
            )

        if category == "Financial Results":
            if not scrip_code:
                raise ValueError("Please enter a company name, symbol, ISIN, or BSE security code for BSE Financial Results.")
            payload = client.get_financial_results(scrip_code)
            frame = normalize_bse_financial_results_api(payload, security_code=scrip_code, company=company, symbol=symbol)
            note = "BSE security code passed directly to TabResults_PAR API (latest summary table)."
            return _success_result(
                "BSE", category, source_key, scrip_code, company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Board Meetings":
            if not scrip_code:
                raise ValueError("Please enter a company name, symbol, ISIN, or BSE security code for BSE Board Meetings.")
            payload = client.get_board_meetings(scrip_code)
            frame = normalize_bse_board_meetings_api(payload)
            note = "BSE security code passed directly to BoardMeeting API."
            return _success_result(
                "BSE", category, source_key, scrip_code, company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Annual Reports":
            if not scrip_code:
                raise ValueError("Please enter a company name, symbol, ISIN, or BSE security code for BSE Annual Reports.")
            payload = client.get_annual_reports(scrip_code)
            frame = normalize_bse_annual_reports_api(payload)
            note = "BSE security code passed directly to AnnualReport_New API."
            return _success_result(
                "BSE", category, source_key, scrip_code, company, frame,
                client.last_request_url, client.last_http_status, filter_note=note,
            )

        if category == "Company Information":
            if not scrip_code:
                raise ValueError("Please enter a company name, symbol, ISIN, or BSE security code for BSE Company Information.")
            header = client.get_company_header(scrip_code)
            hdr_url = client.last_request_url
            hdr_status = client.last_http_status
            try:
                quote_header = client.get_scrip_header_data(scrip_code)
            except RetrievalError:
                quote_header = {}
            try:
                scrip_rows = client.get_equity_master(scrip_code=scrip_code)
            except RetrievalError:
                scrip_rows = []
            frame = normalize_bse_company_information(header, quote_header, scrip_rows)
            note = "BSE security code passed directly to ComHeadernew, getScripHeaderData, and ListofScripData APIs."
            return _success_result(
                "BSE", category, source_key, scrip_code, company, frame,
                hdr_url, hdr_status, filter_note=note,
            )

        raise ValueError(f"Unsupported BSE category: {category}")
    except (RetrievalError, ValueError) as exc:
        return _failure_result(
            "BSE", category, source_key, scrip_code or query.strip(), company,
            exc, request_url=client.last_request_url, http_status=getattr(exc, "status", client.last_http_status),
        )
