import json
from pathlib import Path

from src.ingest.enrich import icite, pub, sections


def test_link():
    p = Path("tests/fixtures")
    a = next(pub((p / "pub.xml").read_bytes(), {"TEST": ["C01"]}))
    assert (
        a["Is_Clinical_Trial"]
        and a["MeSH_Disease_C_Codes"] == ["C01"]
        and not a["exclude"]
    )
    assert (
        next(icite(json.loads((p / "icite.json").read_text()), "fixture"))[
            "iCite_Provisional"
        ]
        is False
    )
    assert (
        sections(
            "<article><body><sec><title>Methods</title><p>keep</p></sec><sec><title>Other</title><p>omit</p></sec></body></article>"
        )
        == "keep"
    )
