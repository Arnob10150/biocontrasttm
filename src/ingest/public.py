"""Construct the public study sample from archived Europe PMC responses."""

import html
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from src.ingest import scopus
from src.preprocess.prepare import prepare, split

ROOT = Path("data/raw/public")
OUT = Path("outputs/public")
TAGS = re.compile(r"</?[A-Za-z][^>]*>")
EXCLUDED = {
    "editorial",
    "letter",
    "comment",
    "news",
    "preprint",
    "published erratum",
    "retracted publication",
    "retraction of publication",
}


def plain(text):
    return " ".join(html.unescape(TAGS.sub(" ", text)).split())


def descriptor_codes(path):
    codes = {}
    for _, record in ET.iterparse(path):
        if record.tag == "DescriptorRecord":
            codes[record.findtext("DescriptorName/String", "").casefold()] = tuple(
                tree.text
                for tree in record.findall("TreeNumberList/TreeNumber")
                if tree.text.startswith("C")
            )
            record.clear()
    return codes


def records():
    codes = descriptor_codes(Path("data/raw/desc2026.xml"))
    index = scopus.load()
    strata = []
    rows = []
    for year in range(2015, 2027):
        for label in ["Pharma", "Natural", "Bridge"]:
            batch = json.loads(
                (ROOT / f"{label}_{year}.json").read_text(encoding="utf8")
            )
            eligible = no_fulltext = not_scopus = 0
            for rank, r in enumerate(batch["records"], 1):
                types = {t.lower() for t in r.get("pubTypeList", {}).get("pubType", [])}
                title = plain(r.get("title") or "")
                abstract = plain(r.get("abstractText") or "")
                if (
                    not r.get("pmid")
                    or r.get("source") != "MED"
                    or r.get("language") != "eng"
                    or r.get("isOpenAccess") != "Y"
                    or "journal article" not in types
                    or types & EXCLUDED
                    or str(r.get("pubYear")) != str(year)
                    or not title
                    or len(abstract.split()) < 50
                ):
                    continue
                info = r.get("journalInfo") or {}
                journal = info.get("journal") or {}
                if not journal.get("title"):
                    continue
                # Free full text and PDF on Europe PMC/PMC, in a journal Scopus covered that year.
                if not (r.get("inEPMC") == "Y" and r.get("inPMC") == "Y" and r.get("hasPDF") == "Y"):
                    no_fulltext += 1
                    continue
                if not scopus.indexed(index, year, journal.get("issn"), journal.get("essn")):
                    not_scopus += 1
                    continue
                mesh = [
                    m["descriptorName"]
                    for m in r.get("meshHeadingList", {}).get("meshHeading", [])
                ]
                citation_count = r.get("citedByCount")
                eligible += 1
                rows.append(
                    {
                        "Title": title,
                        "Abstract": abstract,
                        "Year": year,
                        "DOI": r.get("doi") or "",
                        "PMID": str(r["pmid"]),
                        "PMCID": r.get("pmcid") or "",
                        "Journal": journal["title"],
                        "ISSN": journal.get("issn") or "",
                        "EISSN": journal.get("essn") or "",
                        "License": r.get("license") or "",
                        "Source_DB": "Europe_PMC_MED",
                        "Corpus_Label": label,
                        "MeSH_Disease_C_Codes": "|".join(
                            sorted(
                                {c for m in mesh for c in codes.get(m.casefold(), ())}
                            )
                        ),
                        "Is_Clinical_Trial": bool(
                            types & {"clinical trial", "randomized controlled trial"}
                        ),
                        "Funding_Info": "Recorded"
                        if r.get("grantsList", {}).get("grant")
                        or any(t.startswith("research support") for t in types)
                        else "",
                        "FX": "",
                        "Europe_PMC_Citations": citation_count,
                        "rank": rank,
                    }
                )
            strata.append(
                {
                    "year": year,
                    "corpus": label,
                    "query_hits": batch["hit_count"],
                    "returned": len(batch["records"]),
                    "no_free_fulltext": no_fulltext,
                    "not_scopus_indexed": not_scopus,
                    "eligible": eligible,
                    "retrieved_utc": batch["retrieved_utc"],
                    "query": batch["query"],
                }
            )
    # Keep the best eligible rank if the same MED record appeared twice, and use
    # the existing DOI / title checks for duplicated publications.
    rows.sort(key=lambda row: row["rank"])
    d = prepare(rows)
    d["MeSH_Disease_C_Codes"] = d.MeSH_Disease_C_Codes.map(
        lambda s: s.split("|") if s else []
    )
    data = split(d)
    assert data.PMID.is_unique and data.record_id.is_unique
    assert (data.Split.eq("bridge") == data.Corpus_Label.eq("Bridge")).all()
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(strata).to_csv(OUT / "retrieval.csv", index=False)
    data.to_parquet(OUT / "sample.parquet", index=False)
    data.drop(columns=["Title", "Abstract", "Model_Text", "FX"]).to_csv(
        OUT / "identifiers.csv", index=False
    )
    print(pd.crosstab(data.Corpus_Label, data.Split), flush=True)
    return data


if __name__ == "__main__":
    records()
