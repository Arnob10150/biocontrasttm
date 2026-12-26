# BioContrastTM runbook

The working directory is F:\Scientometrics\biocontrasttm. Use PowerShell there. The existing environment uses Python 3.13 and the installed CUDA build of PyTorch. GNU Make is optional.

## Verify locally

    Set-Location F:\Scientometrics\biocontrasttm
    $python = '..\.venv\Scripts\python.exe'
    & $python -m pytest -q -p no:cacheprovider
    & $python -m ruff check .
    & $python run.py --smoke-test --ctm

The last command creates outputs/runs/SYNTHETIC_* with fixture-only outputs. It uses hashing vectors, a single seed, short projection training, smaller clusters, LDA and optionally CombinedTM. It exercises the comparison code on identical text in the OA branch. It does not estimate real full-text agreement or test live services. The fixture is balanced and intentionally simple. Undefined metrics are missing values. The complete benchmarks require real inputs. The synthetic spreadsheets contain no human labels.

For a fresh checkout create a virtual environment, install the project with pip install ".[pdf]" and install contextualized-topic-models in a compatible environment. On this computer version 2.6.1 was installed using --no-deps against the existing scientific stack and passed a smoke run. Recheck compatibility on other systems. Install the PyTorch build appropriate for the local hardware. The code archive excludes raw fixture files. Run python tests/fixtures/build.py to regenerate them. Create data/interim, data/processed, data/raw/scopus, data/raw/wos, data/raw/discontinued, paper/tables, paper/figures and outputs/runs as needed. The manuscript is a separate archive.

## Resume after Gate 1

Follow DATA_EXPORT_CHECKLIST.md. Record search dates and verify that the two databases contain each search. Set NCBI_EMAIL and optionally NCBI_API_KEY as process environment variables. This program does not load .env automatically. Do not paste secrets into code. The NLM archive is public. Its retrieval script accepts both compressed and transparently decompressed responses.

    Set-Location F:\Scientometrics\biocontrasttm
    $python = '..\.venv\Scripts\python.exe'
    & $python scripts/mesh.py
    & $python run.py --ctm

With the environment active and GNU Make installed, make smoke and make all are the corresponding targets. The full run needs internet access for PubMed, NIH iCite, Hugging Face and Europe PMC. No subscription database credentials are needed by the scripts. There is no API substitute for the six licensed searches.

Run without --ctm to troubleshoot the four other models. The option --no-pmc omits the full-text sensitivity branch. Both options produce incomplete studies. To select the three planned disease examples append --codes C18.452.394.750.149 C04.588.180 C10.228.140.380.100 after checking the codes against the descriptor release.

## Review before writing results

1. Check metadata.json success, input coverage and the counts in corpus.csv. Reconcile exports and inspect duplicates, title collisions, conflicts moved to Bridge, exclusions and country parsing. Verify the discontinuation workbook fields against the dated official file. Blank OA metadata is unknown. Funding captures disclosure. Verify the RCR benchmark vintage against the snapshot. Do not combine finalized and provisional groups.
2. Check training curves, eligible disease cohorts, topic counts and coverage by split under each seed. The two embedding comparators reproduce BERTopic-style steps with shared term extraction. Inspect metrics.csv, paired.csv, sensitivity.csv and the separate Bridge, trend, venue, impact, coverage and case tables. A seed-42 illustration is descriptive. Five paired seeds cannot reach a two-sided exact p below 0.05. Inspect topic stability and unassigned records. For the PMC subset compare corresponding records and record section coverage. A missing or sparse subgroup requires investigation.
3. Commission two independent annotations using outputs/topic_labeling_sheet.csv locally. Blind readers to CES. Use a fixed categorical codebook. Run python scripts/compute_kappa.py outputs/topic_labeling_sheet.csv after both columns are complete. Never distribute the workbook.
4. Real figures and table snippets appear in paper/figures and paper/tables. Review previews, size wide tabulars to the text width, insert the selected evidence, replace the pending section, and update the abstract, discussion and conclusions. No automatic claims are written. Complete author names, affiliations, disclosures, data terms and actual archive details. A local ZIP does not imply a Zenodo deposit.
5. The whole real corpus has not been profiled. Encodings are chunked float16 memory maps. Data frames, vocabularies and clustering steps use RAM. The pipeline is unverified at institutional scale. Remote calls can take hours. Before production reconcile access restrictions, journal eligibility, extracted fields and sample sizes.

## Manuscript and audit

Run python src/lit_review/verify.py from the project root. Audit results are written to outputs/bib_audit.csv. Index checks determine journal article status, OA indicators and preprint or retraction flags. Verify final peer review and publication details with the publishers. The supplied guidelines request author–year citations. The numbered version uses the same source with the Numbered macro defined.

    Set-Location paper
    pdflatex -interaction=nonstopmode -halt-on-error main.tex
    bibtex main
    1..3 | ForEach-Object { pdflatex -interaction=nonstopmode -halt-on-error main.tex }
    Set-Location ..
    & $python scripts/check_pdf.py paper/main.pdf
    & $python scripts/07_build_release.py

Keep the public archive limited to reviewed code, configuration and instructions. At Gate 1 there are no genuine study IDs to include. Inspect the archive before any public upload.
