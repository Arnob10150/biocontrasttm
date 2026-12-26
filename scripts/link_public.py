"""Link the biomedical sample by PMID to OpenAlex and NIH iCite."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd

from src.ingest.enrich import fetch, icite

OUT = Path("outputs/public")


def openalex(ids):
    payload = json.loads(
        fetch(
            "https://api.openalex.org/works",
            filter="pmid:" + "|".join(ids),
            select="id,ids,cited_by_count,authorships,is_retracted,type",
            **{"per-page": 100},
        )
    )
    if payload["meta"]["count"] > len(payload["results"]):
        raise ValueError("OpenAlex returned an incomplete batch")
    return [
        {
            "PMID": w["ids"]["pmid"].rsplit("/", 1)[-1],
            "OpenAlex_ID": w["id"],
            "OpenAlex_Citations": w["cited_by_count"],
            "OpenAlex_Retracted": w["is_retracted"],
            "OpenAlex_Type": w["type"],
            "OpenAlex_Countries": "|".join(
                sorted(
                    {country for a in w["authorships"] for country in a["countries"]}
                )
            ),
        }
        for w in payload["results"]
        if w["ids"].get("pmid")
    ]


def citation_metrics(ids):
    return list(
        icite(
            json.loads(
                fetch(
                    "https://icite.od.nih.gov/api/pubs",
                    pmids=",".join(ids),
                    legacy="false",
                )
            ),
            date.today().isoformat(),
        )
    )


if __name__ == "__main__":
    ids = pd.read_parquet(OUT / "sample.parquet", columns=["PMID"]).PMID.tolist()
    for name, lookup, size in [
        ("openalex", openalex, 80),
        ("icite", citation_metrics, 180),
    ]:
        rows = []
        with ThreadPoolExecutor(max_workers=3) as executor:
            for i, batch in enumerate(
                executor.map(
                    lookup, [ids[j : j + size] for j in range(0, len(ids), size)]
                ),
                1,
            ):
                rows.extend(batch)
                print(name, i, len(rows), flush=True)
        table = pd.DataFrame(rows)
        assert table.PMID.is_unique
        table.to_parquet(OUT / (name + ".parquet"), index=False)
