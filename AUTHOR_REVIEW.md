# BioContrastTM author review

The title and methodological framing have been preserved. This is a completed computational research draft ready for author review. Submission preparation requires approval of the claims, source records, author details and declarations.

## Study status

The study analyzes 4,381 articles, including 238 held-out Bridge records, retrieved through Europe PMC MED and linked to OpenAlex and NIH iCite. The capped relevance-ranked collection is an open-access, year-matched sample. It supports statements about that selection frame. It cannot estimate the relative total output of the two research fields.

Five-seed fits are complete for the lexical and PubMedBERT representations. The controls include a frozen representation, LDA, CombinedTM, matched-topic-count clustering, lexical masking, corpus-label-only training, and Bridge comparisons within publication year. The paper cites 49 journal articles. The recorded audit passed for all 49 and dates 42 to 2024–2026.

The draft includes 9 figures, 18 tables across the main paper and supplement, and 11 displayed equations. The package contains identifiers, source queries, aggregate results and code.

## Contribution and novelty boundary

The research gap addressed is how to evaluate a contrastive topic map when corpus membership itself is defined by retrieval rules. A map can recover those rules, assign different fractions of the two corpora, and achieve high coherence by producing a few broad clusters. Each of those mechanisms can affect apparent corpus exclusivity.

BioContrastTM combines disease-conditioned pair construction with a fixed, held-out intersection of the two concept searches. It evaluates the intersection alongside pure-corpus test articles and uses a coverage decomposition to explain how unequal assignment can shift topic scores. The empirical controls test the roles of vocabulary, representation, topic count, and batch construction.

The defensible contribution is this evaluation design, its analytical explanation, and the reproducible pharmaceutical–natural-products case study. The literature search has not established a first-ever claim for the complete combination. Contrastive topic models already exist. DCTM (2024, DOI 10.1016/j.ipm.2024.103785) is a close methodological predecessor requiring explicit discussion and assessment before a strong claim of algorithmic novelty or state-of-the-art performance. It has not been benchmarked in this study.

The main empirical findings constrain the proposed method's claim. The density-based coherence increase accompanies fewer topics. At equal topic counts, coherence differences are about 0.00–0.01. Disease matching gives coherence 0.672 versus 0.667 with corpus-label-only training. The two Bridge centering contrasts are not jointly supported with either encoder. These results support an evaluation study of contrastive topic maps and provide limited evidence of incremental benefit from exact disease matching.

Further evidence for submission consideration includes expert interpretation of the topics, fuller retrieval sampling, and comparison with an existing contrastive topic model. The present study has no expert annotation or full-text validation.

## Details transferred for confirmation

The source is F:\Elsevier image and video\Submission_files\01_Manuscript\TriLift-3D.tex, with the matching Wiley manuscript consulted for consistency.

| Order | Author | Email | ORCID |
|---|---|---|---|
| 1, corresponding | Arnob Aich Anurag | 23-51390-1@student.aiub.edu | 0009-0005-9953-3484 |
| 2 | Faria Sultana | faria.sultana@aiub.edu | 0009-0006-5418-8696 |
| 3 | Shohana Khondoker | 26-94165-2@student.aiub.edu | 0009-0001-1657-3140 |

All authors share the supplied affiliation, Department of Computer Science, American International University-Bangladesh, Dhaka, Bangladesh. Please confirm its exact official wording and its applicability to this research.

## Proposed CRediT assignments

These roles were copied from the supplied paper as proposals for this project. Each author should confirm the activities they personally performed.

| Author | Proposed roles |
|---|---|
| Arnob Aich Anurag | Conceptualization, Methodology, Software, Investigation, Writing – original draft |
| Faria Sultana | Supervision, Project administration, Validation, Writing – review and editing |
| Shohana Khondoker | Investigation, Data curation, Visualization, Writing – review and editing |

## Declarations for confirmation

The supplied manuscript acknowledges technical support from American International University-Bangladesh. The same acknowledgement is proposed for this study. Institutional technical support alone does not establish a grant or funding award. The source supplies no confirmed funding or competing-interest statement, so both remain explicit confirmation items.

Please confirm funding sources, grant identifiers, and the funder's role, or approve a statement of absence of external funding if accurate. Each author should confirm financial and non-financial competing interests. Confirm any local ethics requirements for secondary bibliographic research.

The AI disclosure records Codex assistance with code, analysis, figures and drafting. It reflects the work performed on this project. All authors should review and approve the final account. The source paper contains inconsistent AI wording across versions, so the disclosure here is based on this project's actual workflow.

The identifier and code archives are local deliverables. A public repository accession has not been created. Authors should decide the repository and approve the data availability statement before submission.
