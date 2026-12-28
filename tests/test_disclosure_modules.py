import pandas as pd

from modules.announcements import normalize_nse_announcements, normalize_bse_announcements
from modules.annual_reports import normalize_nse_annual_reports, normalize_bse_annual_reports
from modules.board_meetings import normalize_nse_board_meetings, normalize_bse_board_meetings
from modules.bulk_block_deals import normalize_nse_block_deals
from modules.company_information import normalize_nse_company_information
from modules.corporate_actions import normalize_nse_corporate_actions, normalize_bse_corporate_actions
from modules.financial_results import normalize_nse_financial_results, normalize_bse_financial_results
from modules.shareholding import normalize_nse_shareholding, normalize_bse_shareholding


def test_nse_corporate_actions():
    frame = normalize_nse_corporate_actions([{
        "comp": "GAIL (India) Limited", "symbol": "GAIL", "isin": "INE129A01019",
        "series": "EQ", "subject": "Interim Dividend - Rs 5 Per Share",
        "exDate": "22-Dec-2026", "recDate": "22-Dec-2026",
    }])
    assert frame.iloc[0]["symbol"] == "GAIL"
    assert frame.iloc[0]["ex_date"] == "2026-12-22"
    assert frame.iloc[0]["action_url"].endswith("?symbol=GAIL")


def test_nse_announcements():
    frame = normalize_nse_announcements([{
        "sm_name": "GAIL (India) Limited", "symbol": "GAIL", "sm_isin": "INE129A01019",
        "an_dt": "16-Dec-2026", "desc": "Record Date",
        "attchmntText": "Record date for Dividend.", "attchmntFile": "https://nsearchives.nseindia.com/a.pdf",
    }])
    assert frame.iloc[0]["company"] == "GAIL (India) Limited"
    assert frame.iloc[0]["document_url"].endswith(".pdf")


def test_nse_financial_results_preserves_basis():
    frame = normalize_nse_financial_results([{
        "companyName": "GAIL (India) Limited", "isin": "INE129A01019",
        "period": "Quarterly", "consolidated": "Consolidated", "audited": "Un-Audited",
    }])
    assert frame.iloc[0]["consolidated"] == "Consolidated"


def test_nse_board_meetings():
    frame = normalize_nse_board_meetings([{
        "sm_name": "GAIL (India) Limited", "bm_symbol": "GAIL",
        "bm_date": "16-Dec-2026", "bm_purpose": "Dividend",
    }])
    assert frame.iloc[0]["meeting_date"] == "2026-12-16"


def test_nse_shareholding():
    frame = normalize_nse_shareholding([{
        "companyName": "GAIL (India) Limited", "symbol": "GAIL",
        "reportingDate": "31-MAR-2025", "status": "Original",
    }])
    assert frame.iloc[0]["reporting_period"] == "2025-03-31"


def test_nse_annual_reports():
    frame = normalize_nse_annual_reports([{
        "companyName": "GAIL (India) Limited", "fromYr": "2025", "toYr": "2026",
        "fileName": "https://example.com/annual.pdf",
    }])
    assert frame.iloc[0]["financial_year"] == "2025-2026"


def test_nse_company_information():
    frame = normalize_nse_company_information({
        "companyName": "GAIL (India) Limited", "symbol": "GAIL",
        "isin": "INE129A01019", "listingDate": "1997-04-02",
        "industry": "Gas", "activeSeries": ["EQ"],
    }, [])
    assert frame.iloc[0]["isin"] == "INE129A01019"


def test_nse_block_deals_empty_window():
    frame = normalize_nse_block_deals({"data": [], "timestamp": None})
    assert frame.empty


def test_bse_rss_normalizers():
    rss = pd.DataFrame([{
        "title": "Gail (India) Ltd (532155)",
        "link": "https://www.bseindia.com/example.pdf",
        "description": "Interim Dividend",
        "pubDate": "22-Dec-2026",
    }])
    assert normalize_bse_corporate_actions(rss).iloc[0]["security_code"] == "532155"
    assert normalize_bse_announcements(rss).iloc[0]["exchange"] == "BSE"
    assert normalize_bse_financial_results(rss).iloc[0]["exchange"] == "BSE"
    assert normalize_bse_board_meetings(rss).iloc[0]["exchange"] == "BSE"
    assert normalize_bse_shareholding(rss).iloc[0]["exchange"] == "BSE"
    assert normalize_bse_annual_reports(rss).iloc[0]["exchange"] == "BSE"
