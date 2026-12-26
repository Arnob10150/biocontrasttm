"""Snapshot an explicitly relevance-ranked, year-stratified Europe PMC cohort."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from src.ingest.enrich import fetch

ROOT = Path("data/raw/public")
URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
YEARS = range(2015, 2027)
CAP = 180
EXCLUDE = ' NOT (PUB_TYPE:Editorial OR PUB_TYPE:Letter OR PUB_TYPE:Comment OR PUB_TYPE:Preprint OR PUB_TYPE:"Retracted Publication" OR PUB_TYPE:"Published Erratum")'


def fetch_stratum(job):
    label, year, base = job
    path = ROOT / f"{label}_{year}.json"
    query = base.replace("PUB_YEAR:[2015 TO 2026]", f"PUB_YEAR:{year}") + EXCLUDE
    if not path.exists():
        payload = json.loads(
            fetch(URL, query=query, format="json", resultType="core", pageSize=CAP)
        )
        result = payload["resultList"]["result"]
        path.write_text(
            json.dumps(
                {
                    "retrieved_utc": datetime.now(UTC).isoformat(),
                    "query": query,
                    "hit_count": payload["hitCount"],
                    "records": result,
                },
                ensure_ascii=False,
            ),
            encoding="utf8",
        )
    return path.name


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    queries = json.loads(Path("configs/queries.yaml").read_text())
    jobs = [
        (label, year, value["EuropePMC"])
        for year in YEARS
        for label, value in queries.items()
    ]
    with ThreadPoolExecutor(max_workers=5) as executor:
        for output in executor.map(fetch_stratum, jobs):
            print(output, flush=True)
