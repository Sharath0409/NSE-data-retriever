from bs4 import BeautifulSoup
import pandas as pd


def extract_html_table(html: str, table_index: int = 0) -> pd.DataFrame:
    if not html or not html.strip():
        return pd.DataFrame()
    soup = BeautifulSoup(html, "html.parser")
    tables = soup.find_all("table")
    if table_index >= len(tables):
        return pd.DataFrame()
    table = tables[table_index]
    rows = table.find_all("tr")
    if not rows:
        return pd.DataFrame()
    parsed = []
    for row in rows:
        parsed.append([cell.get_text(" ", strip=True) for cell in row.find_all(["th", "td"])])
    if not parsed:
        return pd.DataFrame()
    header = parsed[0]
    if header and all(cell for cell in header):
        data = parsed[1:]
    else:
        header = [f"Column {index + 1}" for index in range(max(len(row) for row in parsed))]
        data = parsed
    width = len(header)
    data = [row[:width] + [""] * (width - len(row)) for row in data]
    return pd.DataFrame(data, columns=header)

