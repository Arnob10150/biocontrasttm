# Natural Language Processing Journal materials

The manuscript uses Elsevier CAS single-column LaTeX with line numbers and numbered citations. The packet contains the manuscript PDF and the editable source archive. Upload the highlights file separately. The supplemental PDF is Supplementary Material A. The data and code archive is Supplementary Material B. Figure 2 also has an editable draw.io source and credits in the LaTeX archive.

Supplementary Material A contains robustness, model selection, preservation and application results. Supplementary Material B contains the search specification, identifiers, linked metadata, held-out assignments, all preservation runs and reproducibility scripts (`scripts/check_preservation.py`, `scripts/check_tier_balance.py`, `scripts/render_preservation.py`).

## Cohort eligibility

Every analyzed article is a peer-reviewed journal article in the Europe PMC MED collection with free full text and a PDF in PMC, published in a journal covered by Scopus in its publication year (Scopus Source List, November 2026, including the Discontinued Titles sheet). As a second, independent check, 3,803 of 4,193 articles (90.7%) are in a MEDLINE-indexed or DOAJ-listed journal (`scripts/check_indexing.py`, article-level result in `data/indexing.csv`). Of the remaining 390, 153 are from Evidence-based Complementary and Alternative Medicine; they are retained under the prespecified Scopus rule and the manuscript says so.

## Before submission

- The journal's Option C policy requires a repository deposit and a link during submission. The data and code archive is deposited at Zenodo: https://doi.org/10.5281/zenodo.25651535 (published 2026-12-26, CC BY 4.0). The DOI is cited in the data availability statement. Enter the same DOI in the submission system's data-availability step. The analysis code is also on GitHub: https://github.com/Arnob10150/biocontrasttm
- The manuscript carries the full declarations in its own sections: competing interest (Elsevier's standard wording, naming each author), funding (none), AI assistance, and data availability. If the submission system asks for a separate declaration file, upload `declarations.txt`, or paste its text into the journal's online declaration tool and upload that tool's Word output instead.
- The article publishing charge waiver or discount for a Bangladesh-based author group is applied automatically by the publisher and does not need to be requested. It is a fee reduction, not research funding, so it is not declared as a funding source.
- All three authors (Arnob Aich Anurag, Faria Sultana, Md. Yash Rohan) must approve the final text and author order.

## Scope of the claims

BioContrastTM-NP trades coherence for retained neighbourhood structure in a controlled way; it does not dominate every baseline. Disease-matched batches showed no measurable benefit over corpus labels alone, the projection did not transfer to PubMedBERT embeddings, and density-based topic counts of projected maps are unstable under 1e-6 input perturbations. The manuscript reports all of these. Published contrastive topic models are discussed as related work; head-to-head comparison with them is not part of this study.

Guide for authors: https://www.sciencedirect.com/journal/natural-language-processing-journal/publish/guide-for-authors
