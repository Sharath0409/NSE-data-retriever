from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import streamlit as st

from config.settings import APP_TITLE, SESSION_TIMEOUT_SECONDS
from config.source_registry import CATEGORIES, SOURCES
from exchanges.bse_client import BSEClient
from exchanges.nse_client import NSEClient
from services.live_retrieval import retrieve_live_data
from services.retrieval_metadata import (
    FRESHLY_RETRIEVED,
    NO_RECORDS,
    PUB_TIME_UNAVAILABLE,
    RETRIEVAL_FAILED,
    SOURCE_UNAVAILABLE,
    RetrievalResult,
)
from services.session_manager import SessionManager
from services.data_presenter import prepare_output_frame


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(
    """
    <style>
    :root {
        --brand-blue: #2563EB;
        --brand-navy: #172033;
        --brand-mint: #DCFCE7;
        --surface-border: #E3E8F1;
    }
    .stApp {
        background: linear-gradient(180deg, #F8FAFE 0%, #F3F6FB 100%);
    }
    .block-container {
        padding-top: 1.25rem;
        padding-bottom: 3rem;
        max-width: 1180px;
    }
    [data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid var(--surface-border);
    }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        border-radius: 10px;
        padding: 6px 8px;
        margin-bottom: 2px;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: #EFF6FF;
    }
    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid var(--surface-border);
        border-radius: 14px;
        padding: 16px;
        box-shadow: 0 6px 18px rgba(23, 32, 51, 0.055);
    }
    [data-testid="stMetricLabel"] {
        color: #64748B;
        font-weight: 600;
    }
    [data-testid="stMetricValue"] {
        color: var(--brand-navy);
    }
    .stButton > button {
        border-radius: 10px;
        border: 1px solid var(--surface-border);
        min-height: 42px;
        font-weight: 600;
        box-shadow: 0 2px 6px rgba(23, 32, 51, 0.04);
    }
    .stButton > button[kind="primary"] {
        border: none;
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
        color: #FFFFFF;
    }
    .stTextInput input,
    .stSelectbox div[data-baseweb="select"] > div,
    .stDateInput input {
        border-radius: 10px !important;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid var(--surface-border);
        border-radius: 12px;
        overflow: hidden;
        background: #FFFFFF;
    }
    [data-testid="stExpander"] {
        border: 1px solid var(--surface-border) !important;
        border-radius: 12px;
        background: #FFFFFF;
    }
    div[data-testid="stAlert"] {
        border-radius: 12px;
    }
    .market-hero {
        margin: 0 0 1.25rem 0;
        padding: 1.35rem 1.5rem;
        border: 1px solid #DDE7F8;
        border-radius: 18px;
        background:
            radial-gradient(circle at 92% 20%, rgba(37,99,235,.12), transparent 24%),
            linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);
        box-shadow: 0 10px 30px rgba(37,99,235,.07);
    }
    .market-hero h1 {
        margin: 0;
        color: var(--brand-navy);
        font-size: 2rem;
        line-height: 1.15;
        letter-spacing: -0.02em;
    }
    .market-hero p {
        margin: 0.55rem 0 0 0;
        color: #64748B;
        max-width: 760px;
    }
    .sidebar-brand {
        padding: 0.2rem 0.15rem 0.85rem 0.15rem;
        border-bottom: 1px solid var(--surface-border);
        margin-bottom: 0.65rem;
    }
    .sidebar-brand strong {
        color: var(--brand-navy);
        font-size: 1.05rem;
    }
    .sidebar-brand span {
        display: block;
        color: #64748B;
        font-size: 0.78rem;
        margin-top: 0.2rem;
    }
    .status-pill {
        display: inline-block;
        border-radius: 999px;
        padding: 0.28rem 0.65rem;
        background: var(--brand-mint);
        color: #166534;
        font-size: 0.78rem;
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "session_manager" not in st.session_state:
    st.session_state.session_manager = SessionManager(SESSION_TIMEOUT_SECONDS)
session = st.session_state.session_manager.get(st.session_state.session_id)

# Fresh per-request exchange clients inside isolated Streamlit session state.
nse = NSEClient()
bse = BSEClient()

IST = timezone(timedelta(hours=5, minutes=30))

SEARCH_MODE_OPTIONS = {
    "Auto (symbol / code / ISIN / name)": "auto",
    "Company name": "company",
    "Exchange symbol": "symbol",
    "BSE security code": "security_code",
    "ISIN": "isin",
}

ANNOUNCEMENT_TYPE_PRESETS = [
    "All",
    "Dividend",
    "Record Date",
    "Outcome of Board Meeting",
    "Press Release",
    "Investor Presentation",
    "Financial Results",
    "Appointment",
    "Change in Director",
    "General Updates",
    "Custom...",
]


def _format_ist(utc_iso: str) -> str:
    try:
        dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
        return dt.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    except ValueError:
        return utc_iso


def render_retrieval_result(result: RetrievalResult) -> None:
    badge_colors = {
        FRESHLY_RETRIEVED: "green",
        PUB_TIME_UNAVAILABLE: "orange",
        NO_RECORDS: "blue",
        SOURCE_UNAVAILABLE: "red",
        RETRIEVAL_FAILED: "red",
    }
    color = badge_colors.get(result.freshness_state, "gray")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Freshness", result.freshness_state)
    c2.metric("Records returned", result.record_count)
    c3.metric("HTTP status", str(result.http_status) if result.http_status is not None else "N/A")
    c4.metric("Exchange pub. time", result.publication_timestamp or "Unavailable")

    st.markdown(f"**Status:** :{color}[{result.freshness_state}] — {result.status_message}")

    with st.expander("Live retrieval metadata & source attribution", expanded=True):
        m1, m2 = st.columns(2)
        with m1:
            st.write(f"**Exchange:** {result.exchange}")
            st.write(f"**Company:** {result.company or '—'}")
            st.write(f"**Symbol / security code:** {result.identifier or '—'}")
            st.write(f"**Data category:** {result.category}")
            st.write(f"**Retrieval status:** {'Success' if result.ok else 'Failed'}")
        with m2:
            if result.source_url:
                st.write(f"**Original exchange source:** [{result.source_name}]({result.source_url})")
            else:
                st.write(f"**Original exchange source:** {result.source_name}")
            st.write(f"**Method:** {result.retrieval_method or '—'}")
            st.write(f"**Exchange publication timestamp:** {result.publication_timestamp or 'Unavailable'}")
            st.write(f"**Application retrieval timestamp:** {result.retrieval_timestamp} ({_format_ist(result.retrieval_timestamp)})")
            if result.request_url:
                st.write(f"**Request URL:** `{result.request_url}`")
        if result.filter_note:
            st.caption(f"Filter scope: {result.filter_note}")

    if not result.ok:
        if result.freshness_state == SOURCE_UNAVAILABLE:
            st.warning(result.status_message)
        else:
            st.error(result.status_message)
        return

    if result.data is None or result.data.empty:
        st.info("No records were returned by the official exchange for this request.")
        return

    displayed, column_config = prepare_output_frame(result.data)
    st.dataframe(displayed, width="stretch", column_config=column_config)


def execute_and_store(slot_key: str, **kwargs) -> RetrievalResult:
    # Discard any prior temporary result before making a brand-new exchange request.
    session.retrievals.pop(slot_key, None)
    with st.spinner("Sending live request to official exchange..."):
        result = retrieve_live_data(nse_client=nse, bse_client=bse, **kwargs)
    session.retrievals[slot_key] = result
    return result


def request_signature(parts: tuple) -> tuple:
    return tuple(str(p) for p in parts)


def render_category_page(category: str) -> None:
    st.markdown(f"### {category}")
    st.caption("Live official-exchange retrieval • No cached or static market datasets")

    with st.container(border=True):
        col_ex, col_mode, col_q = st.columns([1, 1.4, 2])
        exchange = col_ex.selectbox("Exchange", ["NSE", "BSE"], key=f"{category}_ex")
        search_label = col_mode.selectbox("Search by", list(SEARCH_MODE_OPTIONS.keys()), key=f"{category}_mode")
        search_mode = SEARCH_MODE_OPTIONS[search_label]
        placeholder = "Example: GAIL, RELIANCE, INFOSYS, INE129A01019" if exchange == "NSE" else "Example: 532155, GAIL, Reliance Industries, INE129A01019"
        query = col_q.text_input("Company / Symbol / Code / ISIN", placeholder=placeholder, key=f"{category}_q")

        from_date = None
        to_date = None
        trading_date = None
        announcement_type = ""
        financial_period = "Quarterly"
        financial_source = "integrated"

        if category in {"Corporate Actions", "Company Announcements", "Board Meetings"}:
            d1, d2 = st.columns(2)
            use_dates = d1.checkbox("Filter by date range", value=False, key=f"{category}_use_dates")
            if use_dates:
                default_from = date.today() - timedelta(days=90)
                from_date = d1.date_input("From date", value=default_from, key=f"{category}_from")
                to_date = d2.date_input("To date", value=date.today(), key=f"{category}_to")

        if category == "Company Announcements":
            sel_type = st.selectbox("Announcement type filter", ANNOUNCEMENT_TYPE_PRESETS, key=f"{category}_ann_type")
            if sel_type == "Custom...":
                announcement_type = st.text_input("Custom announcement type keyword", key=f"{category}_ann_custom")
            elif sel_type != "All":
                announcement_type = sel_type

        if category == "Financial Results" and exchange == "NSE":
            f1, f2 = st.columns(2)
            src_choice = f1.selectbox(
                "NSE filings source",
                ["Integrated Filings (Latest)", "Legacy Periodic Filings (pre-Feb 2025)"],
                key=f"{category}_fin_src",
            )
            financial_source = "integrated" if src_choice.startswith("Integrated") else "legacy"
            if financial_source == "legacy":
                financial_period = f2.selectbox("Period", ["Quarterly", "Annual", "Half-Yearly"], key=f"{category}_fin_period")

        if category == "Bhavcopy":
            trading_date = st.date_input("Trading date", value=date.today(), key=f"{category}_tdate")

        b1, b2, _ = st.columns([1.2, 1, 3])
        retrieve_clicked = b1.button("Retrieve live data", type="primary", width="stretch", key=f"{category}_go")
        refresh_clicked = b2.button("Refresh", width="stretch", key=f"{category}_refresh")

    slot_key = f"live_{category}"
    sig_key = f"sig_{category}"
    current_sig = request_signature((
        exchange, category, query.strip(), search_mode,
        from_date, to_date, announcement_type.strip(),
        financial_period, financial_source, trading_date,
    ))

    # Do not display a previous company/filter's result as belonging to new inputs.
    previous_sig = session.retrievals.get(sig_key)
    if previous_sig is not None and previous_sig != current_sig and not (retrieve_clicked or refresh_clicked):
        session.retrievals.pop(slot_key, None)
        session.retrievals.pop(sig_key, None)
        st.info("Search parameters changed. Click 'Retrieve live data' to fetch fresh exchange results for these inputs.")

    if retrieve_clicked or refresh_clicked:
        session.retrievals[sig_key] = current_sig
        result = execute_and_store(
            slot_key,
            exchange=exchange,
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
        render_retrieval_result(result)
    elif slot_key in session.retrievals:
        st.caption("Showing the temporary response from your most recent live request in this session. Click Refresh for a new exchange request.")
        render_retrieval_result(session.retrievals[slot_key])


st.markdown(
    f"""
    <section class="market-hero">
        <h1>{APP_TITLE}</h1>
        <p>
            Official public exchange resources <span class="status-pill">LIVE</span>
            <br>No broker access, API keys, cached market data, or permanent stock-data storage.
        </p>
    </section>
    """,
    unsafe_allow_html=True,
)

sections = [
    "Dashboard",
    "Company Search",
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
    "Data Source Status",
    "About",
]
st.sidebar.markdown(
    """
    <div class="sidebar-brand">
        <strong>Market Data Explorer</strong>
        <span>NSE &amp; BSE public sources</span>
    </div>
    """,
    unsafe_allow_html=True,
)
section = st.sidebar.radio("Navigation", sections)

if section == "Dashboard":
    st.markdown("### Live exchange connectivity")
    col1, col2 = st.columns(2, gap="large")
    with col1:
        with st.container(border=True):
            st.markdown("#### NSE")
            st.caption("National Stock Exchange of India")
            if st.button("Check NSE connectivity", width="stretch", key="dashboard_nse"):
                st.json(nse.check_connectivity())
    with col2:
        with st.container(border=True):
            st.markdown("#### BSE")
            st.caption("BSE Limited")
            if st.button("Check BSE connectivity", width="stretch", key="dashboard_bse"):
                st.json(bse.check_connectivity())

    st.markdown("### Supported data")
    category_preview = "  •  ".join(CATEGORIES)
    st.info(category_preview)

    st.markdown("### Registered official sources")
    registry_rows = [
        {
            "Exchange": r.exchange,
            "Category": r.category,
            "Source": r.official_source_name,
            "Server-side company filter": "Yes" if r.server_side_company_filter else "No",
            "Server-side date filter": "Yes" if r.server_side_date_filter else "No",
            "Registry status": r.source_verification_status,
        }
        for r in SOURCES.values()
    ]
    st.dataframe(pd.DataFrame(registry_rows), width="stretch")

elif section == "Company Search":
    st.markdown("### Live company and security search")
    st.caption("Fresh requests go directly to the exchange securities master.")
    with st.container(border=True):
        col1, col2, col3 = st.columns([1, 1.4, 2])
        exchange = col1.selectbox("Exchange", ["NSE", "BSE"], key="cs_ex")
        search_label = col2.selectbox("Search by", list(SEARCH_MODE_OPTIONS.keys()), key="cs_mode")
        query = col3.text_input("Search value", placeholder="Example: GAIL, RELIANCE, 532155, INE129A01019", key="cs_q")

        b1, b2, _ = st.columns([1.2, 1, 3])
        search_clicked = b1.button("Search live master", type="primary", width="stretch")
        refresh_clicked = b2.button("Refresh", width="stretch", key="cs_refresh")
    if search_clicked or refresh_clicked:
        result = execute_and_store(
            "company_search",
            exchange=exchange,
            category="Securities Master",
            query=query,
            search_mode=SEARCH_MODE_OPTIONS[search_label],
        )
        render_retrieval_result(result)
    elif "company_search" in session.retrievals:
        st.caption("Showing the temporary response from your most recent live request in this session. Click Refresh for a new exchange request.")
        render_retrieval_result(session.retrievals["company_search"])

elif section in CATEGORIES:
    render_category_page(section)

elif section == "Data Source Status":
    st.subheader("Official source registry")
    rows = [record.as_dict() for record in SOURCES.values()]
    st.dataframe(pd.DataFrame(rows), width="stretch")

else:
    st.subheader("About")
    st.markdown(
        """
        This application retrieves public NSE and BSE resources **live** whenever a user submits a request or clicks **Refresh**.
        Temporary responses exist only inside isolated in-memory session state and are cleared after inactivity or session cleanup.

        **Privacy, freshness, and retention**
        - No database, no permanent stock-data files, and no document archive.
        - No Streamlit cache decorators and no HTTP caching for exchange responses (`Cache-Control: no-cache, no-store`).
        - Exchange publication timestamps and application retrieval timestamps are displayed separately.
        - No API keys or broker credentials are required.
        - Browser-tab closure does not guarantee immediate server-side memory erasure; cleanup runs on session inactivity expiration.

        **Operational transparency**
        - Exchange access depends on host egress, availability, rate limits, and exchange policies.
        - Access restrictions (such as HTTP 403) are surfaced transparently and never bypassed.
        """
    )
