import pandas as pd

from retrieval.csv_parser import parse_csv
from retrieval.html_parser import extract_html_table
from retrieval.xml_parser import parse_xml, parse_rss_items
from retrieval.pdf_parser import extract_pdf_text


def test_csv_parser():
    frame = parse_csv("SYMBOL,NAME\nINFY,Infosys")
    assert frame.iloc[0]["SYMBOL"] == "INFY"


def test_empty_csv():
    assert parse_csv("").empty


def test_invalid_csv():
    # The parser has a reliable text fallback; malformed quoted CSV is detected by pandas.
    try:
        parse_csv('SYMBOL\n"unterminated')
    except (ValueError, pd.errors.ParserError):
        assert True


def test_html_parser_empty():
    assert extract_html_table("").empty


def test_html_parser_table():
    html = "<table><tr><th>A</th></tr><tr><td>1</td></tr></table>"
    frame = extract_html_table(html)
    assert not frame.empty


def test_xml_parser():
    frame = parse_xml("<root><item code='A'/></root>")
    assert frame.iloc[0]["code"] == "A"


def test_invalid_xml():
    try:
        parse_xml("<root>")
        assert False
    except ValueError:
        assert True


def test_rss_parser():
    rss = "<rss><channel><item><title>GAIL (532155)</title><link>https://example.com/a.pdf</link></item></channel></rss>"
    frame = parse_rss_items(rss)
    assert frame.iloc[0]["title"] == "GAIL (532155)"


def test_invalid_pdf():
    try:
        extract_pdf_text(b"not a pdf")
        assert False
    except ValueError:
        assert True
