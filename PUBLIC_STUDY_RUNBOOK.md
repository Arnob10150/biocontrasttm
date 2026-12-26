# BioContrastTM empirical study

The empirical manuscript is paper/public_study.tex. Europe PMC supplies the MED article frame. OpenAlex supplies linked bibliographic metadata and citation counts. NIH iCite supplies normalized influence and clinical translation indicators. The original protocol remains in paper/main.tex.

The study package includes query text and retrieval counts, matched identifiers, and aggregate tables. Europe PMC abstracts and raw JSON caches are kept locally. The revised study uses no article-level Scopus or Web of Science records.

## Reproduce from the project root

Activate the project's Python environment and install the project dependencies. The CTM baseline was run with contextualized-topic-models 2.6.1. The public service responses are live. Results can change if the commands are rerun, particularly because the sample is capped by API relevance rank. The accompanying identifier file records analyzed membership and split.

~~~powershell
$env:PYTHONPATH = (Get-Location).Path
python scripts/mesh.py
python scripts/fetch_public.py
python -m src.ingest.public
python scripts/link_public.py
python run_public.py --name lexical
python -m src.viz.public_paper outputs/public/lexical
python scripts/check_granularity.py
python scripts/check_bridge_year.py
python scripts/check_disease_matching.py
python scripts/check_indexing.py
python scripts/check_preservation.py
python scripts/check_preservation.py --extra
python scripts/check_tier_balance.py
python scripts/render_preservation.py
~~~

The lexical configuration uses training-only TF–IDF and truncated SVD. To evaluate the frozen biomedical encoder, download the model configuration and tokenizer from the pinned revision and run the alternate experiment. The byte-range downloader verifies the checksum of that revision's weights.

~~~powershell
python -c "from huggingface_hub import snapshot_download; snapshot_download('NeuML/pubmedbert-base-embeddings', revision='b79526d6ef3645e0df4530322e266f24c829f5ef', local_dir='data/interim/pubmedbert', allow_patterns=['*.json','*.txt','1_Pooling/*'])"
python scripts/download_encoder.py
python run_public.py --model data/interim/pubmedbert --name pubmedbert
python scripts/summarize_encoder.py
~~~

All fits use five seeds on a common article split. Run outputs include model configuration, validation losses, held-out metrics, topic terms, paired comparisons, Bridge contrasts and assignments. The build script updates figures, tables, numerical results and the encoder description for the selected run.

## Compile and verify

~~~powershell
Set-Location paper
pdflatex -halt-on-error -interaction=nonstopmode public_study.tex
bibtex public_study
1..3 | ForEach-Object { pdflatex -halt-on-error -interaction=nonstopmode public_study.tex }
pdflatex -halt-on-error -interaction=nonstopmode public_supplement.tex
pdflatex -halt-on-error -interaction=nonstopmode public_supplement.tex
Set-Location ..
python scripts/check_pdf.py paper/public_study.pdf
~~~

The matched-topic-count analysis loads the five saved lexical checkpoints. It compares the frozen and projected vectors with the same cluster counts and test articles. Its full seed-level results are included in the archive.

The reviewed bibliography is split across refs.bib, public_related.bib and public_review.bib. The candidate collector and writer document how the third file was constructed. The supplied BibTeX files can compile directly. Run scripts/verify_public_refs.py after a full BibTeX build to audit the citations actually printed in the manuscript.

Before submission, complete author names and affiliations, funding, conflicts and contribution statements.
