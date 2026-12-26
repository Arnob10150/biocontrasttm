"""Check each cited article against Crossref and OpenAlex."""

import csv
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.lit_review.verify import get

# The publisher lists a December 2025 online date and a 2026 volume and
# version-of-record citation for this DOI.
PUBLISHER_ISSUE_YEARS = {"10.1007/s11063-025-11820-3": 2026}


def verify(entry):
    key, doi, year = entry
    crossref = get(f"https://api.crossref.org/works/{doi}")["message"]
    alex = get(f"https://api.openalex.org/works/https://doi.org/{doi}")
    years = {
        crossref[field]["date-parts"][0][0]
        for field in ["published", "published-print", "published-online", "issued"]
        if field in crossref
    }
    accepted = (
        crossref["type"] == "journal-article"
        and crossref["DOI"].lower() == doi.lower()
        and int(year)
        in years | {alex["publication_year"], PUBLISHER_ISSUE_YEARS.get(doi)}
        and alex["type"] == "article"
        and alex["primary_location"]["source"]["type"] == "journal"
        and alex["open_access"]["is_oa"]
        and not alex["is_retracted"]
    )
    return (key, doi, year, "PASS" if accepted else "FAIL", crossref["title"][0])


if __name__ == "__main__":
    paper = Path("paper")
    cited = set(
        re.findall(
            r"\\bibcite\{([^}]+)",
            (paper / "public_study.aux").read_text(encoding="utf8"),
        )
    )
    entries = []
    for file in [
        paper / "refs.bib",
        paper / "public_related.bib",
        paper / "public_review.bib",
    ]:
        content = file.read_text(encoding="utf8")
        for record in content.split("@article{")[1:]:
            key = record.split(",", 1)[0]
            if key in cited:
                doi = re.search(r"doi\s*=\s*\{([^}]+)", record).group(1)
                year = re.search(r"year\s*=\s*\{(\d+)", record).group(1)
                entries.append((key, doi, year))
    if not entries or {t[0] for t in entries} != cited:
        sys.exit("Citation set does not match bibliography")
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(verify, entries))
    with Path("outputs/public/reference_audit.csv").open(
        "w", encoding="utf8", newline=""
    ) as f:
        csv.writer(f).writerows([("key", "doi", "year", "status", "title"), *results])
    if any(r[3] != "PASS" for r in results):
        sys.exit("At least one reference needs review")
    recent = sum(2024 <= int(row[2]) <= 2026 for row in results)
    assert (
        len({row[1].lower() for row in results}) == len(results) and len(results) >= 35
    )
    assert recent / len(results) >= 0.7
    print(f"{len(results)} verified references. {recent} from 2024–2026.")
