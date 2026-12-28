from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from config.settings import APP_TITLE, SESSION_TIMEOUT_SECONDS
from config.source_registry import CATEGORIES, SOURCES
from exchanges.bse_client import BSEClient
from exchanges.nse_client import NSEClient
from modules.securities_information import parse_nse_equity_master
from modules.corporate_actions import normalize_nse_corporate_actions, normalize_bse_corporate_actions
from modules.announcements import normalize_nse_announcements, normalize_bse_announcements
from modules.financial_results import normalize_nse_financial_results, normalize_bse_financial_results
from modules.board_meetings import normalize_nse_board_meetings, normalize_bse_board_meetings
from modules.shareholding import normalize_nse_shareholding, normalize_bse_shareholding
from modules.annual_reports import normalize_nse_annual_reports, normalize_bse_annual_reports
from modules.company_information import normalize_nse_company_information
from modules.bulk_block_deals import normalize_nse_block_deals
from retrieval.csv_parser import parse_csv
from retrieval.xml_parser import parse_rss_items
from retrieval.http_client import RetrievalError
from services.company_search import search_companies
from services.session_manager import SessionManager


st.set_page_config(page_title=APP_TITLE, page_icon="📈", layout="wide")
st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {border: 1px solid rgba(128,128,128,.25); border-radius: 8px; padding: 10px;}
    </style>
    """,
    unsafe_allow_html=True,
)

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "session_manager" not in st.session_state:
    st.session_state.session_manager = SessionManager(SESSION_TIMEOUT_SECONDS)
session = st.session_state.session_manager.get(st.session_state.session_id)

nse = NSEClient()
bse = BSEClient()


def clear_if_parameters_changed(session, key: str, signature: tuple) -> bool:
    signature_key = f"{key}_signature"
    changed = session.retrievals.get(signature_key) != signature
    if changed:
        session.retrievals.pop(f"{key}_frame", None)
        session.retrievals.pop(f"{key}_retrieved_at", None)
        session.retrievals[signature_key] = signature
    return changed


def display_retrieval(frame: pd.DataFrame, result_key: str, session) -> None:
    retrieved_at = session.retrievals.get(f"{result_key}_retrieved_at")
    if retrieved_at:
        st.caption(f"Freshness: retrieved from the official exchange {retrieved_at}")
    if frame.empty:
        st.info("The official source returned no matching records.")
        return
    st.success(f"Retrieved {len(frame)} records.")
    column_config = None
    if "document_url" in frame.columns:
        column_config = {
            "document_url": st.column_config.LinkColumn(
                "Document",
                help="Official exchange document link",
                display_text="Open document",
            )
        }
    st.dataframe(
        frame,
        use_container_width=True,
        height=min(600, 45 * (len(frame) + 1)),
        column_config=column_config,
    )


def unavailable(category: str) -> pd.DataFrame:
    return pd.DataFrame([{
        "Status": "Unavailable",
        "Category": category,
        "Reason": "No verified public retrieval adapter is available for this category.",
    }])


def show_source(source_key: str) -> None:
    source = SOURCES[source_key]
    with st.expander("Source attribution"):
        st.write(f"**Exchange:** {source.exchange}")
        st.write(f"**Official source:** [{source.official_source_name}]({source.official_source_url})")
        st.write(f"**Method:** {source.retrieval_method}")
        st.write(f"**Format:** {source.expected_format}")
        st.write(f"**Status:** {source.source_verification_status}")
        if source.last_successful_retrieval:
            st.write(f"**Last successful retrieval:** {source.last_successful_retrieval}")
        st.write(f"**Limitation:** {source.known_limitations}")


st.title(APP_TITLE)
st.caption("Official public exchange resources only. No broker access, API keys, or persistent stock-data storage.")

sections = [
    "Dashboard", "Company Search", "Corporate Actions", "Announcements",
    "Financial Results", "Board Meetings", "Shareholding Pattern",
    "Annual Reports", "Bulk & Block Deals", "Securities Information",
    "Market Information", "Data Source Status", "About",
]
section = st.sidebar.radio("Navigation", sections)

if section == "Dashboard":
    st.subheader("Exchange health")
    col1, col2 = st.columns(2)
    if col1.button("Check NSE connectivity", use_container_width=True):
        col1.json(nse.check_connectivity())
    if col2.button("Check BSE connectivity", use_container_width=True):
        col2.json(bse.check_connectivity())

    st.subheader("Available data categories")
    st.write(", ".join(CATEGORIES))
    st.warning(
        "Market and security downloads are implemented only where a stable public official file "
        "is verified. Other categories remain transparent limitations until an official retrieval "
        "mechanism is confirmed."
    )
    st.subheader("Latest source activity")
    for record in SOURCES.values():
        st.text(
            f"{record.exchange} | {record.category}: "
            f"{record.last_successful_retrieval or 'No successful retrieval'} "
            f"({record.source_verification_status})"
        )

elif section == "Company Search":
    st.subheader("Company and security search")
    exchange = st.selectbox("Exchange", ["NSE", "BSE"], key="company_search_exchange")
    search_field = st.selectbox(
        "Search by",
        ["All fields", "Company name", "Symbol", "ISIN"],
        key="company_search_field",
    )
    query = st.text_input("Search value", placeholder="Example: RELIANCE", key="company_search_query")
    if exchange == "NSE" and st.button("Load NSE security master", type="primary"):
        with st.spinner("Retrieving official NSE equity master..."):
            try:
                content = nse.get_equity_master()
                frame = parse_nse_equity_master(content)
                session.retrievals["nse_security_master"] = frame
                st.success(f"Retrieved {len(frame)} rows.")
            except (RetrievalError, ValueError) as exc:
                st.error(str(exc))
    elif exchange == "BSE":
        st.info("BSE company-master retrieval is not advertised until a verified official public file is available.")

    frame = session.retrievals.get("nse_security_master", pd.DataFrame())
    if query and not frame.empty:
        field_map = {"All fields": "all", "Company name": "company", "Symbol": "symbol", "ISIN": "isin"}
        matches = search_companies(frame, query, field_map[search_field])
        if matches.empty:
            st.warning("No exact or partial match was found. Verify the company name, NSE symbol or ISIN.")
        elif len(matches) > 1:
            st.warning("Multiple securities matched. Review the exact symbol and ISIN before selecting.")
            st.dataframe(matches, use_container_width=True)
        else:
            st.success("One identified NSE security matched.")
            st.dataframe(matches, use_container_width=True)
    elif query:
        st.caption("Load the NSE security master before searching.")

elif section in {"Corporate Actions", "Announcements", "Financial Results", "Board Meetings",
                 "Shareholding Pattern", "Annual Reports", "Bulk & Block Deals",
                 "Company Information"}:
    st.subheader(section)
    control_key = section.lower().replace(" ", "_").replace("&", "and")
    exchange = st.selectbox("Exchange", ["NSE", "BSE"], key=f"{control_key}_exchange")
    symbol = st.text_input(
        "Symbol or company identifier",
        placeholder="Example: GAIL",
        key=f"{control_key}_symbol",
    )
    period = "Quarterly"
    if section == "Financial Results":
        period = st.selectbox(
            "Period",
            ["Quarterly", "Annual", "Half-Yearly"],
            key=f"{control_key}_period",
        )
    signature = (exchange, symbol.strip().upper(), period)
    result_key = f"{control_key}_result"
    clear_if_parameters_changed(session, result_key, signature)
    if st.button("Retrieve / Refresh official data", type="primary", key=f"{control_key}_refresh"):
        with st.spinner("Retrieving official exchange disclosure data..."):
            try:
                session.retrievals.pop(f"{result_key}_frame", None)
                frame = pd.DataFrame()
                if exchange == "NSE":
                    if section == "Corporate Actions":
                        frame = normalize_nse_corporate_actions(nse.get_corporate_actions(symbol))
                        show_source("nse_corporate_actions")
                    elif section == "Announcements":
                        frame = normalize_nse_announcements(nse.get_announcements(symbol))
                        show_source("nse_announcements")
                    elif section == "Financial Results":
                        frame = normalize_nse_financial_results(nse.get_financial_results(symbol, period))
                        show_source("nse_financial_results")
                    elif section == "Board Meetings":
                        frame = normalize_nse_board_meetings(nse.get_board_meetings(symbol))
                        show_source("nse_board_meetings")
                    elif section == "Shareholding Pattern":
                        frame = normalize_nse_shareholding(nse.get_shareholding(symbol))
                        show_source("nse_shareholding")
                    elif section == "Annual Reports":
                        frame = normalize_nse_annual_reports(nse.get_annual_reports(symbol))
                        show_source("nse_annual_reports")
                    elif section == "Bulk & Block Deals":
                        frame = normalize_nse_block_deals(nse.get_block_deals())
                        show_source("nse_block_deals")
                    elif section == "Company Information":
                        meta = nse.get_equity_metainfo(symbol)
                        directory = nse.get_company_directory(symbol)
                        frame = normalize_nse_company_information(meta, directory)
                        show_source("nse_company_information")
                else:
                    if section == "Bulk & Block Deals":
                        st.warning("BSE bulk/block deals API was HTTP 403 in live verification and is unavailable.")
                        frame = unavailable(section)
                    elif section == "Company Information":
                        st.warning("No verified public BSE company-master retrieval is available.")
                        frame = unavailable(section)
                    else:
                        category_map = {
                            "Corporate Actions": "Corporate Actions",
                            "Announcements": "Company Announcements",
                            "Financial Results": "Financial Results",
                            "Board Meetings": "Board Meetings",
                            "Shareholding Pattern": "Shareholding Pattern",
                            "Annual Reports": "Annual Reports",
                        }
                        category = category_map[section]
                        rss = parse_rss_items(bse.get_disclosure_feed(category))
                        if category == "Corporate Actions":
                            frame = normalize_bse_corporate_actions(rss)
                            show_source("bse_corporate_actions")
                        elif category == "Company Announcements":
                            frame = normalize_bse_announcements(rss)
                            show_source("bse_announcements")
                        elif category == "Financial Results":
                            frame = normalize_bse_financial_results(rss)
                            show_source("bse_financial_results")
                        elif category == "Board Meetings":
                            frame = normalize_bse_board_meetings(rss)
                            show_source("bse_board_meetings")
                        elif category == "Shareholding Pattern":
                            frame = normalize_bse_shareholding(rss)
                            show_source("bse_shareholding")
                        elif category == "Annual Reports":
                            frame = normalize_bse_annual_reports(rss)
                            show_source("bse_annual_reports")
                        if symbol:
                            text_columns = [column for column in frame.columns if frame[column].dtype == "object"]
                            matches = pd.Series(False, index=frame.index)
                            for column in text_columns:
                                matches |= frame[column].astype("string").fillna("").str.contains(symbol, case=False, regex=False)
                            frame = frame.loc[matches]
                session.retrievals[f"{result_key}_frame"] = frame
                session.retrievals[f"{result_key}_retrieved_at"] = datetime.now(timezone.utc).isoformat()
            except (RetrievalError, ValueError) as exc:
                st.error(str(exc))
    stored_frame = session.retrievals.get(f"{result_key}_frame")
    if stored_frame is not None:
        display_retrieval(stored_frame, result_key, session)

elif section == "Securities Information":
    st.subheader("Listed securities")
    exchange = st.selectbox("Exchange", ["NSE", "BSE"])
    if exchange == "NSE":
        if st.button("Retrieve NSE equity master", type="primary"):
            with st.spinner("Downloading official NSE CSV in memory..."):
                try:
                    frame = parse_nse_equity_master(nse.get_equity_master())
                    session.retrievals["nse_security_master"] = frame
                    st.dataframe(frame, use_container_width=True)
                    show_source("nse_equity_master")
                except (RetrievalError, ValueError) as exc:
                    st.error(str(exc))
    else:
        st.info("A verified public BSE securities-master download is not currently configured.")
        show_source("bse_connectivity")

elif section == "Market Information":
    st.subheader("Daily market files")
    exchange = st.selectbox("Exchange", ["NSE", "BSE"])
    trading_date = st.date_input("Trading date")
    if st.button("Retrieve bhavcopy", type="primary"):
        with st.spinner("Retrieving official exchange bhavcopy..."):
            try:
                if exchange == "NSE":
                    content = nse.get_bhavcopy(trading_date)
                    frame = parse_csv(content)
                    show_source("nse_bhavcopy")
                else:
                    content = bse.get_bhavcopy(trading_date)
                    frame = parse_csv(content)
                    show_source("bse_bhavcopy")
                session.retrievals[f"{exchange.lower()}_bhavcopy"] = frame
                if frame.empty:
                    st.info("The official file was valid but contained no rows.")
                else:
                    st.success(f"Retrieved {len(frame)} market rows.")
                    st.dataframe(frame, use_container_width=True)
            except (RetrievalError, ValueError) as exc:
                st.error(str(exc))

elif section == "Data Source Status":
    st.subheader("Source registry")
    rows = [record.as_dict() for record in SOURCES.values()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

else:
    st.subheader("About")
    st.markdown(
        """
        This application retrieves public NSE and BSE resources only when a user requests an operation.
        Retrieved records remain in Streamlit session memory and are removed after inactivity or session cleanup.

        **Privacy and retention**
        - No database or downloaded stock-data archive is created.
        - No Streamlit cache decorator is used for exchange data.
        - No API keys or broker credentials are required.
        - Server memory cannot be guaranteed immediately erased when a browser closes.

        **Operational limitations**
        - Exchange hosts can change, block cloud IP ranges, or require normal browser interactions.
        - Cloud connectivity must be verified after deployment.
        - Official non-static category files may require browser-accessible workflows not represented here.
        """
    )
