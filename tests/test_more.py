import re
from pathlib import Path

import numpy as np

from src.ingest.load import first_country, load, records
from src.modeling.biocontrasttm import ces


def test_first_country():
    assert (
        first_country(
            "[Example A; Example B] Institute, Dhaka, Bangladesh; Institute, USA"
        )
        == "Bangladesh"
    )
    assert first_country("Institute, Unrecognized") == ""


from src.modeling.contrastive_head import batches
from src.preprocess.prepare import prepare, split


def test_conflict():
    a = next(load(Path("tests/fixtures")))
    b = a.copy()
    a["DOI"] = " https://doi.org/TEST-ONLY "
    b.update(
        DOI="test-only",
        Corpus_Label="Pharma" if a["Corpus_Label"] != "Pharma" else "Natural",
    )
    x = prepare([a, b])
    assert len(x) == 1 and x.Corpus_Label.iloc[0] == "Bridge"


def test_plain(tmp_path):
    p = tmp_path / "example.txt"
    p.write_text("FN Source\nVR 1.0\nPT J\nTI first\n   second\nER\nEF\n")
    assert next(records(p))["TI"] == "first second"


def test_sampling():
    d = split(prepare(load(Path("tests/fixtures"))))
    d["MeSH_Disease_C_Codes"] = [["TEST"]] * len(d)
    examples = batches(d, "train", 42)
    assert examples and examples == batches(d, "train", 42)
    for idx, n in examples:
        assert set(d.loc[idx, "Split"]) == {"train"}
        assert d.loc[idx[:n], "Corpus_Label"].nunique() == 1
        assert d.loc[idx, "Corpus_Label"].nunique() == 2


def test_coverage_shift():
    labels = ["Pharma"] * 4 + ["Natural"] * 4
    y = np.array([0, 0, 1, 1, 0, 1, -1, -1])
    assert all(np.isclose(v, 1 / 3) for v in ces(y, labels).values())
    assert set(ces(y[y >= 0], np.array(labels)[y >= 0]).values()) == {0}


def test_references():
    bib = Path("paper/refs.bib")
    if bib.exists():
        content = bib.read_text(encoding="utf8")
        years = re.findall(r"year=\{(\d+)\}", content)
        assert len(years) == content.count("@article") and sum(
            2024 <= int(y) <= 2026 for y in years
        ) >= 0.7 * len(years)
        assert not re.search(
            "arxiv|biorxiv|medrxiv|preprint|ssrn|research square|authorea",
            content,
            re.IGNORECASE,
        )
    else:
        assert Path("configs/references.txt").is_file()


def test_scopus_coverage():
    from src.ingest.scopus import indexed, issn, years

    assert years("2026; 2019-2021") == {2019, 2020, 2021, 2026}
    assert issn("2168-8184") == "21688184" and issn("1234-567x") == "1234567X"
    index = ({"11111111": {2019, 2020}, "22222222": set(range(2010, 2027))}, {"22222222": 2018})
    assert indexed(index, 2020, "1111-1111", None)
    assert not indexed(index, 2018, "1111-1111", None)
    assert indexed(index, 2020, None, "11111111")
    assert indexed(index, 2018, "22222222", None) and not indexed(index, 2019, "22222222", None)
    assert not indexed(index, 2020, None, None)
