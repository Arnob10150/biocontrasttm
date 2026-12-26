"""Write the cited subset of verified candidates as a BibTeX database."""

import json
import re
import unicodedata
from pathlib import Path


def tex(text):
    text = " ".join(unicodedata.normalize("NFKC", str(text)).split())
    chars = {
        "&": r"\&",
        "%": r"\%",
        "_": r"\_",
        "#": r"\#",
        "‐": "-",
        "–": "--",
        "—": "---",
    }
    return re.sub(r"[&%_#‐–—]", lambda m: chars[m[0]], text)


if __name__ == "__main__":
    paper = Path("paper")
    reviews = json.loads(
        Path("outputs/public/review_candidates.json").read_text(encoding="utf8")
    )
    text = (paper / "public_study.tex").read_text(encoding="utf8")
    used = {
        key.strip()
        for group in re.findall(r"\\cite[tp]\{([^}]+)\}", text)
        for key in group.split(",")
    }
    rows = []
    for key in sorted(used & reviews.keys()):
        record = reviews[key]
        assert record["status"] == "eligible", (key, record["status"])
        title = tex(record["title"])
        title = re.sub(
            r"\b(OpenAlex|PubMed|BERTopic|MeSH|Crossref|DataCite|Scopus|Web of Science|UMAP|LDA|iCite|NIH|ERC|AURA|HDBSCAN)\b",
            r"{\1}",
            title,
        )
        fields = {
            "author": tex(record["authors"]),
            "title": title,
            "journal": tex(record["journal"]),
            "year": record["year"],
            "volume": tex(record["volume"]),
            "pages": tex(record["pages"]),
            "doi": record["doi"],
        }
        body = ",\n".join(
            f"{field}={{{value}}}" for field, value in fields.items() if value
        )
        rows.append("@article{" + key + ",\n" + body + "\n}\n")
    assert len(rows) >= 19
    (paper / "public_review.bib").write_text("\n".join(rows), encoding="utf8")
    print(len(rows), "new cited papers")
