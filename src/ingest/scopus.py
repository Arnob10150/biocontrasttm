"""Journal-level Scopus coverage from the official Elsevier Scopus Source List."""

import re
from pathlib import Path

import openpyxl

SOURCE_LIST = Path("data/raw/discontinued/ext_list_Nov_2026.xlsx")


def issn(value):
    text = re.sub(r"[^0-9X]", "", str(value or "").upper())
    return text.zfill(8) if text else None


def years(coverage):
    out = set()
    for part in str(coverage or "").split(";"):
        found = [int(y) for y in re.findall(r"\d{4}", part)]
        if len(found) == 2:
            out |= set(range(found[0], found[1] + 1))
        elif len(found) == 1:
            out.add(found[0])
    return out


def load(path=SOURCE_LIST):
    book = openpyxl.load_workbook(path, read_only=True)
    covered, discontinued = {}, {}
    for row in book["Scopus Sources Nov. 2026"].iter_rows(min_row=2, values_only=True):
        if row[12] != "Journal":
            continue
        for key in {issn(row[2]), issn(row[3])} - {None}:
            covered.setdefault(key, set()).update(years(row[5]))
    for row in book["Discontinued Titles Nov. 2026"].iter_rows(min_row=3, values_only=True):
        if str(row[5]).startswith("Discontinu") and isinstance(row[6], int):
            for key in {issn(row[2]), issn(row[3])} - {None}:
                discontinued[key] = min(row[6], discontinued.get(key, row[6]))
    return covered, discontinued


def indexed(index, year, *codes):
    """True if a Scopus journal with one of these ISSNs covers the publication year."""
    covered, discontinued = index
    keys = {issn(c) for c in codes} - {None}
    if any(year > discontinued[k] for k in keys if k in discontinued):
        return False
    return any(year in covered.get(k, ()) for k in keys)
