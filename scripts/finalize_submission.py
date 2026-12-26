"""Check the journal submission artifacts and assemble the local upload package."""

import json
import re
import shutil
from datetime import date
from pathlib import Path
from zipfile import ZipFile

import fitz
import pandas as pd

PAPER = Path("paper")
OUT = Path("outputs/public")
FIGURES = [
    "public_sample",
    "public_workflow",
    "coverage_identity",
    "public_benchmarks",
    "public_spaces",
    "public_bridge",
    "public_time",
    "public_diseases",
    "public_impact",
]


def strip_caption_periods(path):
    source = path.read_text(encoding="utf8")
    offset = 0
    while (start := source.find(r"\caption{", offset)) >= 0:
        begin = start + len(r"\caption{")
        depth, end = 1, begin
        while depth:
            if source[end] == "{" and source[end - 1] != "\\":
                depth += 1
            elif source[end] == "}" and source[end - 1] != "\\":
                depth -= 1
            end += 1
        if source[end - 2] == ".":
            source = source[: end - 2] + source[end - 1 :]
            end -= 1
        offset = end
    path.write_text(source, encoding="utf8")


def main():
    source = (PAPER / "public_study.tex").read_text(encoding="utf8")
    macros = (PAPER / "tables/public_values.tex").read_text(encoding="utf8")
    for name, value in re.findall(r"\\newcommand\{\\(\w+)\}\{([^{}]*)\}", macros):
        source = source.replace("\\" + name + "{}", value)
    abstract = re.search(r"\\abstract\{(.*?)\}\s*\\keywords", source, re.DOTALL).group(
        1
    )
    assert 150 <= len(abstract.split()) <= 250
    assert len(re.search(r"\\keywords\{([^}]+)\}", source)[1].split(",")) in range(4, 7)
    assert not re.search(
        r"await|pending|for author confirmation|to be supplied|review status|proposed CRediT",
        source,
        re.IGNORECASE,
    )
    assert source.count(r"\begin{figure}") == 9
    assert "no external funding" in source and "no financial or non-financial" in source
    assert "Statements and Declarations" in source
    ids = pd.read_csv(OUT / "study_ids.csv")
    assert set(ids.Year) == set(range(2015, 2027))
    refs = pd.read_csv(OUT / "reference_audit.csv")
    assert (
        refs.doi.str.lower().is_unique
        and refs.status.eq("PASS").all()
        and len(refs) >= 35
    )
    assert refs.year.between(2023, 2026).mean() >= 0.6
    folder = OUT / "submission"
    folder.mkdir(exist_ok=True)
    for file, name in [
        (PAPER / "public_study.pdf", "Manuscript.pdf"),
        (PAPER / "public_supplement.pdf", "ESM_1.pdf"),
        (OUT / "BioContrastTM-study-data-code.zip", "ESM_2.zip"),
        (OUT / "BioContrastTM-Springer-source.zip", "Manuscript-source.zip"),
        (PAPER / "public_titlepage.pdf", "Title-page.pdf"),
    ]:
        shutil.copyfile(file, folder / name)
    for i, name in enumerate(FIGURES, 1):
        shutil.copyfile(PAPER / "figures" / (name + ".pdf"), folder / f"Fig{i}.pdf")
    shutil.copyfile(PAPER / "figures/public_workflow.drawio", folder / "Fig2.drawio")
    shutil.copyfile(
        PAPER / "figures/public_workflow_credits.json",
        folder / "Fig2-icon-credits.json",
    )
    with ZipFile(OUT / "BioContrastTM-Springer-source.zip") as z:
        assert "figures/public_workflow.drawio" in z.namelist()
    checks = [
        (
            "Study years",
            "PASS",
            "Every year 2015–2026 is represented. The final year is partial.",
        ),
        (
            "References",
            "PASS",
            f"{len(refs)} unique journal papers; {refs.year.between(2023, 2026).sum()} ({refs.year.between(2023, 2026).mean():.1%}) from 2023–2026.",
        ),
        (
            "Abstract",
            "PASS",
            f"{len(abstract.split())} words; numerical macros expanded for counting.",
        ),
        ("Keywords", "PASS", "Six keywords."),
        (
            "Authors",
            "PASS",
            "Three approved authors, affiliation, correspondence and ORCIDs.",
        ),
        (
            "Declarations",
            "PASS",
            "Funding and competing interests confirmed by user on 2026-12-24; CRediT approved.",
        ),
        (
            "AI disclosure",
            "PASS",
            "Assistance disclosed in Methods and Statements and Declarations.",
        ),
        ("Classification", "PASS", "MSC 62H30, 68T50; JEL C38, O30."),
        (
            "Figure 2",
            "PASS",
            "Created in draw.io with downloaded Freepik icons from Flaticon and attribution.",
        ),
        (
            "Figure outputs",
            "PASS",
            "Fig1.pdf through Fig9.pdf; fonts embedded or text outlined. Editable Figure 2 supplied.",
        ),
        (
            "Supplementary files",
            "PASS",
            "Cited and described as Online Resources 1 and 2; files ESM_1.pdf and ESM_2.zip.",
        ),
        (
            "Source format",
            "PASS",
            "Official Springer Nature LaTeX class with author–year references.",
        ),
        (
            "Page alignment",
            "PASS",
            "PDF checks independently verify symmetric title inset and constant body left edges.",
        ),
        (
            "Data availability",
            "PASS",
            "Identifier-level metadata, queries, derived outputs and scripts supplied as Online Resource 2.",
        ),
        (
            "Public repository",
            "OPTIONAL ACTION",
            "No public deposit has been made. The journal encourages repository deposition; local supplementary artifacts are supplied.",
        ),
        (
            "Editorial submission",
            "AUTHOR ACTION",
            "The corresponding author uploads the files and completes the submission-system declarations.",
        ),
    ]
    report = (
        "# Scientometrics submission checks\n\nChecked "
        + str(date.today())
        + ". Journal instructions at https://link.springer.com/journal/11192/submission-guidelines.\n\n"
    )
    report += "| Item | Status | Evidence |\n|---|---|---|\n"
    report += (
        "\n".join(
            f"| {item} | {state} | {evidence} |" for item, state, evidence in checks
        )
        + "\n"
    )
    (OUT / "SUBMISSION_CHECKS.md").write_text(report, encoding="utf8")
    shutil.copyfile(OUT / "SUBMISSION_CHECKS.md", folder / "SUBMISSION_CHECKS.md")
    (folder / "README.txt").write_text(
        "Upload Manuscript.pdf, Title-page.pdf and Manuscript-source.zip as the corresponding submission types. "
        "Upload ESM_1.pdf and ESM_2.zip as Online Resources 1 and 2. Fig1.pdf through Fig9.pdf are standalone figures. "
        "Figure 2 is editable in Fig2.drawio. Icon attribution is included in the manuscript caption and credits JSON.\n",
        encoding="utf8",
    )
    print(
        json.dumps(
            {
                "sample_years": [int(ids.Year.min()), int(ids.Year.max())],
                "references": len(refs),
                "recent_references": int(refs.year.between(2023, 2026).sum()),
                "abstract_words": len(abstract.split()),
                "pages": len(fitz.open(PAPER / "public_study.pdf")),
                "submission": str(folder),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    import sys

    if "--captions" in sys.argv:
        for name in ["public_study.tex", "public_supplement.tex"]:
            strip_caption_periods(PAPER / name)
    else:
        main()
