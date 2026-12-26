"""Synthetic records solely for software tests. No real article IDs."""

import csv
import hashlib
from pathlib import Path

for db in ["scopus", "wos"]:
    folder = Path(__file__).parent / db
    folder.mkdir(exist_ok=True)
    for j, label in enumerate(["Pharma", "Natural", "Bridge"]):
        with (
            folder / (label + "_fixture." + ("csv" if db == "scopus" else "txt"))
        ).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter="," if db == "scopus" else "\t")
            w.writerow(
                (
                    "Title|Abstract|Year|Document Type|Language of Original Document|Source title|Author Keywords|Cited by|Funding Details|Open Access|Country"
                    if db == "scopus"
                    else "TI|AB|PY|DT|LA|SO|DE|TC|FU|OA|Country"
                ).split("|")
            )
            for i in range(15 if j == 2 else 45):
                text = (
                    [
                        "drug compound binding receptor small molecule",
                        "herbal extract leaf root fraction plant",
                        "compound fraction receptor leaf molecule root",
                    ][j]
                    + " "
                    + [
                        "renal kidney tissue enzyme",
                        "heart cardiac vessel pulse",
                        "neuron nerve brain cortex",
                    ][i % 3]
                    + " "
                )
                w.writerow(
                    [
                        "SYNTHETIC "
                        + hashlib.sha1((label + str(i)).encode()).hexdigest()[:12],
                        "BACKGROUND: " + text * 6,
                        2024 + i % 3,
                        "Article",
                        "English",
                        "Fixture " + str(i % 4),
                        "SECRET",
                        i,
                        "grant" if i % 2 else "",
                        "Gold" if i % 3 else "",
                        ["X", "Y"][i % 2],
                    ]
                )
            for title in ["Preprint", "short"]:
                w.writerow(
                    [
                        title,
                        text * 6 if title == "Preprint" else "tiny",
                        2024,
                        "Article",
                        "English",
                        "Fixture",
                    ]
                )

(Path(__file__).parent / "cuts.csv").write_bytes(
    b"ISSN,EISSN,SourceID,FinalYear,FinalVolume,FinalIssue\n1478-6427,1478-6419,24819,2026,40,8\n2616-0684,2616-0692,21100933230,2026,10,9\n"
)

(Path(__file__).parent / "icite.json").write_bytes(
    b'{"data":[{"pmid":0,"authors":[{"name":"Fixture"}],"rcrIsProvisional":false,"rcr":1.0}]}\n'
)

(Path(__file__).parent / "pub.xml").write_bytes(
    b'<PubmedArticleSet><PubmedArticle><PMID>0</PMID><PublicationType>Journal Article</PublicationType><PublicationType>Randomized Controlled Trial</PublicationType><MeshHeading><DescriptorName UI="TEST">Fixture</DescriptorName></MeshHeading></PubmedArticle></PubmedArticleSet>\n'
)
