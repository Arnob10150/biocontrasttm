from pathlib import Path

import pandas as pd

from src.ingest.load import load
from src.preprocess.discontinued_audit import audit
from src.preprocess.prepare import prepare, split


def test_audit():
    for issn, sid, v, i in [
        ("1478-6427", "24819", 40, 8),
        ("2616-0692", "21100933230", 10, 9),
    ]:
        x = pd.DataFrame(
            [
                {"ISSN": issn, "Year": 2026, "Volume": v, "Issue": i},
                {"SourceID": sid, "Year": 2026, "Volume": v, "Issue": i + 1},
            ]
        )
        assert audit(
            x, Path("tests/fixtures/cuts.csv")
        ).Scopus_Active_Status.tolist() == [
            "Discontinued_PreCutoff",
            "Discontinued_PostCutoff",
        ]


def test_elsevier_workbook(tmp_path):
    path = tmp_path / "source_list.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame({"Title": ["Unrelated source sheet"]}).to_excel(
            writer, sheet_name="Scopus Sources Nov. 2026", index=False
        )
        pd.DataFrame(
            {
                "Sourcerecord ID": ["24819", "123"],
                "Indexation Change": ["Discontinuation", "Journal change policy"],
                "Year": [2026, 2026],
                "Volume": [40, 40],
                "Issue": [8, 8],
            }
        ).to_excel(
            writer, sheet_name="Discontinued Titles Nov. 2026", index=False, startrow=1
        )
    records = pd.DataFrame(
        {
            "SourceID": ["24819", "24819", "123"],
            "Year": [2026, 2026, 2026],
            "Volume": [40, 40, 40],
            "Issue": [8, 9, 9],
        }
    )
    assert audit(records, path).Scopus_Active_Status.tolist() == [
        "Discontinued_PreCutoff",
        "Discontinued_PostCutoff",
        "Not_In_List",
    ]


def test_ingest():
    x = prepare(load(Path("tests/fixtures")))
    assert len(x) == 105 and set(x.Source_DB) == {"Both"}
    assert not x.Model_Text.str.contains("SECRET|BACKGROUND:").any()
    y = split(x)
    assert (y.Split == "bridge").equals(y.Corpus_Label == "Bridge")
    assert y.Split.value_counts()["train"] == 72 and y.record_id.is_unique
