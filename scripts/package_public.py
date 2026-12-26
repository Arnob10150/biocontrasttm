"""Package the completed study with source and identifier-level provenance."""

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

out = Path("outputs/public")
run = out / (sys.argv[1] if len(sys.argv) > 1 else "lexical")
assert (run / "run.json").exists()
paper = Path("paper")
data = pd.read_csv(out / "study_ids.csv", dtype={"PMID": str}).drop(
    columns=["topic", "ces"]
)
oa = pd.read_parquet(out / "openalex.parquet").drop(columns="OpenAlex_ID")
icite = pd.read_parquet(out / "icite.parquet")[
    ["PMID", "icite_snapshot_date", "iCite_RCR", "iCite_Provisional", "iCite_APT"]
]
local = pd.read_parquet(
    out / "sample.parquet",
    columns=[
        "PMID",
        "Journal",
        "Has_Funding",
        "Is_Clinical_Trial",
        "Europe_PMC_Citations",
        "MeSH_Disease_C_Codes",
    ],
)
data.merge(local, on="PMID", validate="one_to_one").merge(
    oa, on="PMID", how="left", validate="one_to_one"
).merge(icite, on="PMID", how="left", validate="one_to_one").to_csv(
    out / "study_metadata.csv", index=False
)

sources = [
    paper / name
    for name in [
        "public_study.tex",
        "public_supplement.tex",
        "public_titlepage.tex",
        "refs.bib",
        "public_related.bib",
        "public_review.bib",
        "sn-jnl.cls",
        "sn-mathphys-ay.bst",
        "sn-mathphys-num.bst",
    ]
]
sources.extend(sorted((paper / "figures").glob("public_*.pdf")))
sources.append(paper / "figures/public_workflow.drawio")
sources.append(paper / "figures/public_workflow_credits.json")
sources.append(paper / "figures/coverage_identity.pdf")
sources.extend(sorted((paper / "tables").glob("public_*.tex")))
with ZipFile(out / "BioContrastTM-Springer-source.zip", "w", ZIP_DEFLATED) as archive:
    for source in sources:
        archive.write(source, source.relative_to(paper))

paths = [
    Path(name)
    for name in ["run_public.py", "PUBLIC_STUDY_RUNBOOK.md", "pyproject.toml"]
]
paths.extend(sorted(Path("src").rglob("*.py")))
paths.extend(
    Path("scripts") / name
    for name in [
        "fetch_public.py",
        "check_granularity.py",
        "check_bridge_year.py",
        "check_disease_matching.py",
        "collect_review_refs.py",
        "write_review_bib.py",
        "summarize_encoder.py",
        "link_public.py",
        "mesh.py",
        "download_encoder.py",
        "check_pdf.py",
        "verify_public_refs.py",
        "package_public.py",
        "build_drawio_workflow.py",
        "finalize_submission.py",
        "check_indexing.py",
        "check_preservation.py",
        "check_tier_balance.py",
        "render_preservation.py",
        "package_nlp_submission.py",
    ]
)
paths.extend(
    Path("configs") / name
    for name in [
        "queries.yaml",
        "model.yaml",
        "lexical_mask.yaml",
        "review_candidates.txt",
    ]
)
with ZipFile(out / "BioContrastTM-study-data-code.zip", "w", ZIP_DEFLATED) as archive:
    for path in paths:
        archive.write(path, path)
    for name in [
        "retrieval.csv",
        "study_ids.csv",
        "study_metadata.csv",
        "rcr_flags.csv",
        "reference_audit.csv",
        "indexing.csv",
    ]:
        archive.write(out / name, "data/" + name)
    for name in [
        "run.json",
        "metrics.csv",
        "paired.csv",
        "bridge.csv",
        "topics.csv",
        "assignments.csv",
        "matched_granularity.csv",
        "bridge_year.csv",
        "matching_ablation.csv",
        "matching_ablation_bridge.csv",
    ]:
        archive.write(run / name, "results/" + name)
    for curve in sorted(run.glob("*/*/curve.csv")):
        archive.write(curve, "results/training/" + curve.relative_to(run).as_posix())
    semantic = out / "pubmedbert"
    for name in [
        "run.json",
        "metrics.csv",
        "paired.csv",
        "bridge.csv",
        "topics.csv",
        "assignments.csv",
    ]:
        archive.write(semantic / name, "results/pubmedbert/" + name)
    for curve in sorted(semantic.glob("*/*/curve.csv")):
        archive.write(
            curve,
            "results/pubmedbert/training/" + curve.relative_to(semantic).as_posix(),
        )

    for path in sorted((out / "preservation").glob("*.csv")):
        archive.write(path, "results/preservation/" + path.name)
    for curve in sorted((out / "preservation").glob("*/*/*/curve.csv")):
        archive.write(curve, "results/preservation/training/" + curve.relative_to(out / "preservation").as_posix())

for name in ["BioContrastTM-Springer-source.zip", "BioContrastTM-study-data-code.zip"]:
    with ZipFile(out / name) as archive:
        assert archive.testzip() is None
        assert all(
            not path.startswith(("data/raw/", "data/interim/"))
            for path in archive.namelist()
        )
        print(name, len(archive.namelist()), "files")
