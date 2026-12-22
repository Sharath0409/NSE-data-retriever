from modules.corporate_actions import unavailable, parse_corporate_actions_csv


def test_unavailable_does_not_fabricate():
    frame = unavailable()
    assert frame.iloc[0]["Status"] == "Unavailable"


def test_corporate_actions_csv_normalization():
    frame = parse_corporate_actions_csv(
        "Symbol,Action,Announcement Date,Ex Date,Record Date\n"
        "ABC,Dividend,22-12-2026,23-12-2026,24-12-2026"
    )
    assert frame.iloc[0]["symbol"] == "ABC"
    assert frame.iloc[0]["ex_date"] == "2026-12-23"
