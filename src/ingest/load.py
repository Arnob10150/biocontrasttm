import csv
import re
from pathlib import Path

import pandas as pd
from babel import Locale

COUNTRIES = {
    name.casefold(): name
    for code, name in Locale("en").territories.items()
    if len(code) == 2
}
COUNTRIES.update(
    {
        "usa": "United States",
        "us": "United States",
        "uk": "United Kingdom",
        "england": "United Kingdom",
        "wales": "United Kingdom",
        "scotland": "United Kingdom",
        "northern ireland": "United Kingdom",
        "peoples r china": "China",
        "people's republic of china": "China",
        "south korea": "South Korea",
        "republic of korea": "South Korea",
    }
)


def first_country(address):
    first = re.sub(r"\[[^\]]*\]", "", address).split(";")[0].strip(" .")
    key = first.rsplit(",", 1)[-1].strip().casefold().replace(".", "")
    if key.endswith(" usa"):
        return "United States"
    return COUNTRIES.get(key, "")


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        if path.suffix.lower() == ".csv" or "\t" in f.readline():
            f.seek(0)
            yield from csv.DictReader(
                f, delimiter="," if path.suffix.lower() == ".csv" else "\t"
            )
        else:
            row = {}
            for s in f:
                key = s[:2]
                if key == "ER":
                    yield row
                    row = {}
                elif key.strip():
                    last = key
                    row[key] = s[3:].strip()
                elif row:
                    row[last] += " " + s.strip()


def load(root=Path("data/raw")):
    for db in ["Scopus", "WoS"]:
        for path in sorted((root / db.lower()).glob("*")):
            if path.suffix.lower() not in (".txt", ".csv", ".tsv"):
                continue
            label = path.stem.split("_")[0]
            if label not in ["Pharma", "Natural", "Bridge"]:
                raise ValueError(path)
            for r in records(path):

                def g(*fields, r=r):
                    return next((r[k].strip() for k in fields if r.get(k)), "")

                if (
                    g("DT", "Document Type").lower() != "article"
                    or g("LA", "Language of Original Document").lower() != "english"
                ):
                    continue
                if g("Source type", "Source Type").lower() not in ("", "journal"):
                    continue
                if re.search(
                    r"arxiv|biorxiv|medrxiv|ssrn|research square|authorea|preprint|retracted|SRC:PPR",
                    g("SO", "Source title")
                    + " "
                    + g("WE", "Index")
                    + " "
                    + g("TI", "Title"),
                    re.IGNORECASE,
                ):
                    continue
                if not g("PY", "Year").isdigit():
                    continue
                y = int(g("PY", "Year"))
                if not 2015 <= y <= 2026:
                    continue
                yield {
                    "Title": g("TI", "Title"),
                    "Abstract": g("AB", "Abstract"),
                    "Year": y,
                    "Journal": g("SO", "Source title"),
                    "DOI": g("DI", "DOI"),
                    "PMID": g("PubMed ID", "PM"),
                    "UT": g("UT"),
                    "ISSN": g("SN", "ISSN"),
                    "EISSN": g("EI", "EISSN"),
                    "SourceID": g("Source ID"),
                    "Volume": g("VL", "Volume"),
                    "Issue": g("IS", "Issue"),
                    "Funding_Info": g("FU", "Funding Details", "Funding Texts"),
                    "FX": g("FX"),
                    "C1": g("C1", "Affiliations"),
                    "RP": g("RP"),
                    "Affil_Country": g("Country")
                    or first_country(g("C1", "Affiliations")),
                    "OA_Status": g("OA", "Open Access"),
                    "WoS_TC": pd.to_numeric(g("TC"), errors="coerce"),
                    "Scopus_CitedBy": pd.to_numeric(g("Cited by"), errors="coerce"),
                    "Source_DB": db + "_Only",
                    "Corpus_Label": label,
                }
