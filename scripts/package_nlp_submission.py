"""Verify the compiled NLP files and package the handoff."""

import re
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import fitz
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NLP = ROOT / "nlp"
OUT = ROOT / "outputs/public"
DELIVERY = OUT / "nlp_submission"


def package():
    tex = (NLP / "manuscript.tex").read_text(encoding="utf8")
    sup = (NLP / "supplement.tex").read_text(encoding="utf8")
    aux = (NLP / "manuscript.aux").read_text(encoding="utf8")
    labels = re.findall(r"\\bibcite\{([^}]+)\}\{\{(\d+)\}\{(\d{4})", aux)
    order = dict.fromkeys(
        key
        for entry in re.findall(r"\\citation\{([^}]+)\}", aux)
        for key in entry.split(",")
    )
    assert list(order) == [key for key, _, _ in labels]
    assert len(labels) >= 35 and len(labels) == len({key for key, _, _ in labels})
    recent = sum(2023 <= int(year) <= 2026 for _, _, year in labels)
    abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.DOTALL)[
        1
    ]
    assert len(abstract.split()) <= 250
    highlights = (NLP / "highlights.txt").read_text().splitlines()
    assert 3 <= len(highlights) <= 5 and all(
        len(line.removeprefix("- ")) <= 85 for line in highlights
    )
    for filename in ["manuscript", "supplement"]:
        log = (NLP / f"{filename}.log").read_text(errors="replace")
        assert not re.search(
            r"undefined references|Citation .* undefined|Reference .* undefined|Label\(s\) may",
            log,
        )
    # Every cell of the inline diagnostic table must match the seed-42 assignments.
    lex = pd.read_csv(OUT / "lexical/assignments.csv", dtype={"PMID": str})
    lex = lex.loc[lex.seed.eq(42)].pivot(index="PMID", columns="method", values="ces")
    np_ = pd.read_csv(OUT / "preservation/assignments.csv", dtype={"PMID": str})
    np_ = np_.loc[np_.encoder.eq("lexical") & np_.method.eq("lambda=1")].set_index("PMID").ces
    rows = re.findall(r"\{(\d{8})\} & [PNB] & .*? & (.*?) & (.*?) & (.*?) & (.*?)\\\\", tex)
    assert len(rows) == 6, rows
    for identifier, *cells in rows:
        expected = [lex.loc[identifier, m] for m in ["Frozen", "BioContrastTM", "Masked"]]
        for cell, value in zip(cells, expected + [np_[identifier]]):
            cell = cell.strip("$ ")
            assert (cell == "--") if pd.isna(value) else float(cell) == round(value, 3), (identifier, cell, value)
    figure_names = {
        f"public_{name}" for name in re.findall(r"\\studyfig\{([^}]+)\}", tex + sup)
    }
    figure_names.update(re.findall(r"\{figures/([a-z0-9_]+)\.pdf\}", tex + sup))
    assert r"figures/public_workflow.drawio.png" in tex
    tables = {
        f"public_{name}"
        for name in re.findall(r"\\(?:studytable|supp)\{([^}]+)\}", tex + sup)
    }
    tables.update(re.findall(r"\\input\{tables/(public_[a-z_]+)\.tex\}", tex))
    tables.update(["public_values", "public_encoder_values"])
    items = [
        NLP / name
        for name in [
            "manuscript.tex",
            "supplement.tex",
            "manuscript.bbl",
            "cas-sc.cls",
            "cas-common.sty",
            "refs.bib",
            "public_related.bib",
            "public_review.bib",
            "nlp_refs.bib",
            "highlights.txt",
            "SUBMISSION.md",
            "declarations.txt",
        ]
    ]
    items += sorted((NLP / "thumbnails").glob("*.jpeg"))
    items += [NLP / "tables" / f"{name}.tex" for name in sorted(tables)]
    items += [NLP / "figures" / f"{name}.pdf" for name in sorted(figure_names)]
    items += [
        NLP / "figures" / name
        for name in [
            "public_workflow.drawio",
            "public_workflow.drawio.png",
            "public_workflow_credits.json",
            "cap_framework.drawio",
            "cap_framework.drawio.png",
        ]
    ]
    DELIVERY.mkdir(exist_ok=True)
    source_zip = DELIVERY / "Elsevier-NLP-source.zip"
    with ZipFile(source_zip, "w", ZIP_DEFLATED) as archive:
        for path in items:
            archive.write(path, path.relative_to(NLP))
    for name in ["manuscript.pdf", "supplement.pdf", "highlights.txt", "SUBMISSION.md", "declarations.txt"]:
        shutil.copyfile(NLP / name, DELIVERY / name)
    shutil.copyfile(
        OUT / "BioContrastTM-study-data-code.zip",
        DELIVERY / "Supplementary-B-data-code.zip",
    )
    packet = OUT / "BioContrastTM-Elsevier-NLP.zip"
    with ZipFile(packet, "w", ZIP_DEFLATED) as archive:
        for file in sorted(DELIVERY.iterdir()):
            if file.is_file():
                archive.write(file, file.name)
    for path in [packet, source_zip, DELIVERY / "Supplementary-B-data-code.zip"]:
        with ZipFile(path) as archive:
            assert archive.testzip() is None
    print(f"{len(labels)} references, {recent} dated 2023–2026")
    print(f"{len(abstract.split())} abstract words and {len(highlights)} highlights")
    print([len(fitz.open(NLP / name)) for name in ["manuscript.pdf", "supplement.pdf"]])
    print(packet)


if __name__ == "__main__":
    package()
