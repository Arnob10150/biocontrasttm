"""Resolve screened literature candidates to verified journal citation metadata."""

import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from src.lit_review.verify import get


def resolve(row):
    key, identifier = row.split()
    try:
        if identifier.startswith(("pmid:", "pmcid:")):
            field, value = identifier.split(":")
            query = (
                f"EXT_ID:{value} AND SRC:MED"
                if field == "pmid"
                else f"PMCID:{value} AND SRC:MED"
            )
            hit = get(
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                query=query,
                format="json",
                resultType="core",
            )["resultList"]["result"][0]
            doi = hit["doi"]
        else:
            hit = {}
            doi = identifier
        cr = get("https://api.crossref.org/works/" + doi)["message"]
        oa = get("https://api.openalex.org/works/https://doi.org/" + doi)
        is_oa = oa["open_access"]["is_oa"]
        if not (
            cr["type"] == "journal-article"
            and oa["type"] == "article"
            and oa["primary_location"]["source"]["type"] == "journal"
            and is_oa
            and not oa["is_retracted"]
        ):
            return key, {"status": "screened out", "doi": doi, "title": cr["title"][0]}
        title = html.unescape(re.sub("<[^>]+>", "", cr["title"][0]))
        ref = {
            "status": "eligible",
            "doi": doi,
            "title": title,
            "authors": " and ".join(
                a["family"] + ", " + a.get("given", "") for a in cr["author"]
            ),
            "author": cr["author"][0]["family"],
            "year": cr.get("published-print", cr["published"])["date-parts"][0][0],
            "journal": cr["container-title"][0],
            "volume": cr.get("volume", ""),
            "pages": cr.get("page", cr.get("article-number", "")),
            "abstract": hit.get("abstractText") or cr.get("abstract") or "",
        }
        return key, ref
    except (LookupError, TypeError, ValueError, requests.RequestException) as err:
        return key, {"status": "failed", "detail": str(err)}


if __name__ == "__main__":
    rows = Path("configs/review_candidates.txt").read_text().splitlines()
    out = Path("outputs/public/review_candidates.json")
    results = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for key, metadata in pool.map(resolve, rows):
            results[key] = metadata
            out.write_text(
                json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8"
            )
            print(
                key,
                metadata.get("year", ""),
                metadata["status"],
                metadata.get("title", ""),
                flush=True,
            )
