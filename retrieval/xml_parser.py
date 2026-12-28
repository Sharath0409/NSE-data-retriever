from __future__ import annotations

from xml.etree import ElementTree

import pandas as pd


def parse_xml(content: str | bytes) -> pd.DataFrame:
    if not content:
        return pd.DataFrame()
    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid XML response.") from exc
    rows = []
    for child in list(root):
        row = dict(child.attrib)
        row.update({item.tag.rsplit("}", 1)[-1]: item.text for item in child})
        rows.append(row)
    return pd.DataFrame(rows)


def parse_rss_items(content: str | bytes) -> pd.DataFrame:
    if not content:
        return pd.DataFrame()
    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid RSS/XML response.") from exc
    rows = []
    for item in root.findall(".//item"):
        row = {
            child.tag.rsplit("}", 1)[-1]: (child.text or "").strip()
            for child in item
        }
        if row:
            rows.append(row)
    return pd.DataFrame(rows)
