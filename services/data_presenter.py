from __future__ import annotations

import pandas as pd


COLUMN_LABELS = {
    "exchange": "Exchange",
    "company": "Company",
    "symbol": "Symbol",
    "isin": "ISIN",
    "series": "Series",
    "security_code": "Security Code",
    "action": "Corporate Action",
    "action_url": "Direct Action URL",
    "document_url": "Document",
    "source_url": "Source",
    "announcement_date": "Announcement Date",
    "publication_timestamp": "Publication Time",
    "ex_date": "Ex-Date",
    "record_date": "Record Date",
    "payment_date": "Payment Date",
    "bc_start_date": "Book Closure Start",
    "bc_end_date": "Book Closure End",
    "nd_start_date": "ND Start Date",
    "nd_end_date": "ND End Date",
    "meeting_date": "Meeting Date",
    "meeting_details": "Meeting Details",
    "purpose": "Purpose",
    "description": "Description",
    "status": "Status",
    "submission_date": "Submission Date",
    "reporting_period": "Reporting Period",
    "promoter_pct": "Promoter Holding (%)",
    "public_pct": "Public Holding (%)",
    "employee_trust_pct": "Employee Trust Holding (%)",
    "financial_year": "Financial Year",
    "submission_type": "Submission Type",
    "broadcast_date": "Broadcast Date",
    "file_size": "File Size",
    "trade_date": "Trade Date",
    "trade_type": "Trade Type",
    "deal_type": "Deal Type",
    "quantity": "Quantity",
    "trade_price": "Trade Price",
    "category": "Category",
    "message": "Message",
    "company_name": "Company",
    "industry": "Industry",
    "listing_date": "Listing Date",
    "website": "Website",
}


def prepare_output_frame(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    if frame is None or frame.empty:
        return pd.DataFrame(), {}

    displayed = frame.copy()
    column_config: dict[str, object] = {}
    for column in displayed.columns:
        label = COLUMN_LABELS.get(column)
        if label is None:
            label = str(column).replace("_", " ").strip().title()
        if column in {"action_url", "document_url", "source_url", "website"}:
            column_config[label] = None

    # Rename before configuring links so Streamlit receives display names.
    rename_map = {
        column: COLUMN_LABELS.get(column, str(column).replace("_", " ").strip().title())
        for column in displayed.columns
    }
    displayed = displayed.rename(columns=rename_map)

    link_columns = {}
    for column in ("action_url", "document_url", "source_url", "website"):
        label = rename_map.get(column)
        if label and label in displayed.columns:
            link_columns[label] = None

    import streamlit as st

    for label in link_columns:
        link_columns[label] = st.column_config.LinkColumn(
            label,
            help="Open the related official exchange resource",
            display_text="Open",
        )
    return displayed, link_columns
