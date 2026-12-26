# BioContrastTM

Neighbourhood-preserving contrastive topic modeling of pharmaceutical and natural-products
literature, with the Coverage-Attribution Protocol (CAP) for auditing apparent corpus separation.

Code and analysis for the manuscript submitted to Elsevier's *Natural Language Processing Journal*.

## What this is

Two biomedical literatures — pharmaceutical research and natural-products research — overlap in
subject matter but are retrieved by different searches. A contrastive projection can make them
trivially easy to tell apart, and the resulting topic map then looks impressive while having
erased the topical structure an analyst actually needs.

This repository contains:

- **BioContrastTM-NP**, a disease-conditioned contrastive projection with an in-batch
  neighbourhood-preservation term whose weight λ trades corpus separation against retained local
  structure. λ = 0 recovers the plain contrastive model.
- **CAP**, a six-step protocol that attributes an observed separation to representation,
  granularity or assignment coverage, using matched-granularity clustering, a label-only control,
  a clustering-free structure/separation plane and a held-out overlap set.
- The full study pipeline over 4,193 open-access, Scopus-indexed Europe PMC articles
  (1,981 Pharma, 1,980 Natural, 232 Bridge), including every table and figure in the manuscript.

Honest summary of the findings: NP is a controllable trade-off rather than a uniform win.
Disease-matched batches add nothing measurable over corpus labels alone, the projection does not
transfer to PubMedBERT embeddings, and density-based topic counts of projected maps are unstable
under 1e-6 input perturbations. All of this is reported in the manuscript.

## Layout

| Path | Contents |
| --- | --- |
| `src/` | Ingest, preprocessing, modeling, evaluation and figure code |
| `scripts/` | Pipeline steps, audits and packaging |
| `nlp/` | Elsevier CAS manuscript, supplement, tables and figures |
| `paper/` | Earlier Springer-format version of the study |
| `tests/` | Unit tests and fixtures |
| `configs/` | Queries, model settings, lexical mask |

Raw caches, model weights and generated outputs are not tracked; see `.gitignore`.

## Reproducing

Python 3.13. Install the project, then run from the project root with `PYTHONPATH` set to it.
See [PUBLIC_STUDY_RUNBOOK.md](PUBLIC_STUDY_RUNBOOK.md) for the full ordered command list,
including the PubMedBERT variant and the NP sweep.

```powershell
pip install -e .
$env:PYTHONPATH = (Get-Location).Path
python scripts/mesh.py           # MeSH descriptor tree
python scripts/fetch_public.py   # Europe PMC retrieval
python -m src.ingest.public      # eligibility filter, matching, split
python scripts/link_public.py    # OpenAlex + NIH iCite linkage
python run_public.py --name lexical
python scripts/check_preservation.py   # NP lambda sweep and controls
python scripts/render_preservation.py  # manuscript tables and figure
```

Tests:

```powershell
python -m pytest -q tests
```

Retrieval hits live services, so counts can shift if the pipeline is rerun. The analyzed
identifiers and splits are released with the study package so results stay checkable.

## Eligibility

Every analyzed article is a peer-reviewed Europe PMC MED journal article with free full text and
a PDF in PubMed Central, published in a journal covered by Scopus in its publication year
(Scopus Source List, November 2026). As a second check, 3,803 of 4,193 (90.7%) are in a
MEDLINE-indexed or DOAJ-listed journal (`scripts/check_indexing.py`).

## Data sources

Europe PMC, OpenAlex and NIH iCite, used under their own terms. The Scopus Source List and the
DOAJ journal list are publicly downloadable and are not redistributed here.

## Authors

Arnob Aich Anurag, Faria Sultana and Md. Yash Rohan — Department of Computer Science,
American International University-Bangladesh, Dhaka.

## License

Code is released under the MIT License (see [LICENSE](LICENSE)). Figure icons are by Freepik via
Flaticon under the Flaticon Free License with attribution; see
`nlp/figures/public_workflow_credits.json`.
