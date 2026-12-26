"""Build the Elsevier manuscript from NLP framing and verified study outputs."""

import re
import shutil
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
NLP = ROOT / "nlp"
RESULTS = ROOT / "outputs/public"


def fragment(text, start, stop):
    return text[text.index(start) : text.index(stop, text.index(start))]


def prepare():
    with ZipFile(ROOT.parent / "els-cas-templates (2).zip") as archive:
        for name in [
            "cas-sc.cls",
            "cas-common.sty",
            "thumbnails/cas-email.jpeg",
            "thumbnails/cas-url.jpeg",
            "thumbnails/cas-orcid.jpeg",
        ]:
            record = "els-cas-templates/" + name
            if record in archive.namelist():
                target = NLP / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(archive.read(record))
    for name in ["refs.bib", "public_related.bib", "public_review.bib"]:
        shutil.copyfile(PAPER / name, NLP / name)
    for name in ["figures", "tables"]:
        (NLP / name).mkdir(exist_ok=True)
        for file in (PAPER / name).glob("*.pdf" if name == "figures" else "*.tex"):
            shutil.copyfile(file, NLP / name / file.name)
    for name in ["public_workflow.drawio", "public_workflow_credits.json"]:
        shutil.copyfile(PAPER / "figures" / name, NLP / "figures" / name)

    source = (PAPER / "public_study.tex").read_text(encoding="utf8")
    methods = fragment(
        source,
        r"\section{Materials and methods}",
        r"\subsection{Scientometric profiles}",
    )
    methods = methods.replace(
        r"\section{Materials and methods}", r"\section{Data, model and evaluation}"
    )
    methods = methods.replace(
        r"\subsection{Retrieval, cohort construction and linkage}",
        r"\subsection{Biomedical testbed and split}",
    )
    heldout = r"""
The analyzed sample includes \StudyN{} articles, with \TrainingN{} training, \ValidationN{} validation, \TestN{} pure test and \BridgeN{} Bridge articles. Figure~\ref{fig:sample} gives the yearly counts. Supplementary Material A records the cohort flow and linkage. Model inputs and corpus linkage are shown in Fig.~\ref{fig:flow}.

"""
    link = r"\begin{figure}"
    methods = (
        methods[: methods.index("We matched OpenAlex")]
        + heldout
        + methods[methods.index(link) :]
    )
    methods = methods.replace(
        "used 30 topics, 20 epochs", "(CombinedTM) used 30 topics, 20 epochs"
    )
    bench = fragment(
        source,
        r"\subsection{Topic quality, granularity and robustness}",
        r"\subsection{Topic composition across years and diseases}",
    )
    bench = bench.replace(
        "The supplementary table reports all five-seed comparisons.",
        r"Table~\ref{tab:encoder} reports the five-seed comparisons.",
    )
    bench = bench.replace(
        "Supplementary thresholds", "Threshold counts in Supplementary Material A"
    )
    bench = bench.replace(
        "the same assignments move among the three tiers as the cut varies.",
        r"the same assignments move among the three tiers at absolute thresholds of $0.25$, $0.35$ and $0.50$.",
    )
    # Give the frozen PubMedBERT and disease-matching controls their own main tables.
    controls = r"""
\begin{table}[pos=htbp]
\caption{PubMedBERT sensitivity across the five seeds. Parentheses are standard deviations. LDA uses word counts.}
\label{tab:encoder}
\studytable{encoder}
\end{table}
\begin{table}[pos=htbp]
\caption{Lexical training ablation with matched batch sizes. Results are five-seed means.}
\label{tab:ablation}
\studytable{matching_ablation}
\end{table}
"""
    bench = bench.replace(
        r"\subsection{Bridge assignment", controls + r"\subsection{Bridge assignment"
    )
    bench = bench.replace(
        "Its small differences",
        r"Table~\ref{tab:ablation} summarizes the results. Its small differences",
    )
    time_figure = re.search(
        r"\\begin\{figure\}\[htbp\]\s*\\studyfig\{time\}.*?\\end\{figure\}",
        source,
        re.DOTALL,
    )[0]
    discussion = r"""
\section{Discussion and limitations}
The joint result is greater coverage and higher word coherence with a coarser topic map. At matched topic counts, the coherence gain shrank and exclusivity remained elevated. At fixed count the projected representation also reduced term diversity. Taken together, the results indicate that a projection can make search-defined corpora easier to distinguish while offering fewer topical distinctions for an analyst.

The label-only control recovers most of the coherence and exclusivity changes. Disease availability still defines eligible training participants for that control, and validation still uses disease-conditioned batches. The comparison therefore concerns exact matching within training batches. The Bridge result remains asymmetric and changes with the encoder. A retrieval intersection supplies useful held-out evidence about overlap handling, but articles that match both searches need not be equally close to both corpora. Likewise, lexical masking probes sensitivity to selected vocabulary while leaving other signals available.

The experiments share one relevance-ranked, English-language, open-access cohort and one document split. Seed variation measures fitting variation on that split. The limited number of matched validation batches constrains checkpoint selection. Topic coherence evaluates top-term statistics, and the document examples illustrate failure modes without expert adjudication. No cross-domain generalization or advantage over published contrastive topic models has been measured.

\section{Conclusion}
BioContrastTM combines disease-conditioned contrastive training with an evaluation of topic quality, coverage, granularity and held-out overlap. On this dataset, the projection increased coverage and coherence alongside a large reduction in topic count. Matched-count and corpus-label-only controls substantially reduced the apparent benefits of the new training design. The coverage decomposition and overlap protocol provide reusable checks for evaluating other cross-corpus text maps.
"""
    end = r"""
\section*{Data and code availability}
Supplementary Material B supplies queries, retrieval counts, analyzed PubMed identifiers, model assignments, derived metrics and analysis code. Source records and abstracts are retrievable from Europe PMC using the supplied identifiers, subject to source terms (\url{https://europepmc.org/RestfulWebService}). OpenAlex and NIH iCite are used for descriptive linkage. The supplemental archive is supplied with the submission.

\section*{CRediT authorship contribution statement}
\textbf{Arnob Aich Anurag:} Conceptualization, Methodology, Software, Investigation, Writing -- original draft.
\textbf{Faria Sultana:} Supervision, Project administration, Validation, Writing -- review and editing.
\textbf{Shohana Khondoker:} Investigation, Data curation, Visualization, Writing -- review and editing.

\section*{Funding}
This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.

\section*{Declaration of competing interest}
The authors declare no financial or non-financial competing interests.

\section*{Acknowledgements}
The authors thank American International University-Bangladesh for technical support.

\section*{Supplementary material}
Supplementary Material A reports retrieval and linkage counts, detailed robustness and application analyses, and validation-loss summaries. Supplementary Material B contains the data and analysis code.

\section*{Declaration of generative AI and AI-assisted technologies in the manuscript preparation process}
During preparation of this work the authors used OpenAI Codex to assist with analysis-code implementation, presentation of results and manuscript writing. The authors reviewed and edited the material as needed and take responsibility for the content.

\bibliographystyle{unsrtnat}
\bibliography{refs,public_related,public_review,nlp_refs}
\end{document}
"""
    document = (NLP / "framing.tex").read_text(encoding="utf8") + "\n" + methods
    document += "\n" + r"\section{Experimental results}" + "\n" + bench
    document += (
        "\n"
        + (NLP / "diagnostics.tex").read_text(encoding="utf8")
        + "\n"
        + time_figure
        + discussion
        + end
    )
    document = document.replace(r"\begin{figure}[htbp]", r"\begin{figure}[pos=htbp]")
    document = document.replace(r"\begin{table}[htbp]", r"\begin{table}[pos=htbp]")
    workflow_png = NLP / "figures/public_workflow.drawio.png"
    if not workflow_png.is_file():
        raise FileNotFoundError(f"Figure 2 image is missing: {workflow_png}")
    document = document.replace(
        r"figures/public_workflow.pdf",
        r"figures/public_workflow.drawio.png",
    )
    (NLP / "manuscript.tex").write_text(document, encoding="utf8")

    supplement = (PAPER / "public_supplement.tex").read_text(encoding="utf8")
    supplement = supplement.replace("Online Resource 1", "Supplementary Material A")
    extra = r"\clearpage" + "\n" + r"\section{Cohort and application metadata}" + "\n"
    extra += r"""
Bibliographic records are linked by exact PubMed identifier. OpenAlex supplies citation counts and country metadata. Europe PMC supplies its own citation counts and publication types, and the NIH iCite service supplies article-level indicators. Citation counts and finalized Relative Citation Ratios are reported for pre-2025 publications. Trial share is based on publication-type metadata. A research-support record is a grant entry or a research-support publication type. International affiliation is defined among records with at least one known institutional country and requires more than one country. Among pure-corpus papers, the annual topic share uses all records in the matched year as the denominator. Trend estimates use Mann--Kendall and Sen slopes, with Holm adjustment for full-period tests. These are exploratory descriptions of the analyzed sample.
"""
    for name, caption in [
        ("corpus", "Retrieval and analysis counts"),
        ("linkage", "Identifier linkage and country availability"),
        ("topics", "Largest seed-42 lexical projected topics"),
        ("impact", "Citation, trial, funding and affiliation profiles"),
    ]:
        extra += f"\\begin{{table}}[htbp]\\caption{{{caption}}}\\supp{{{name}}}\\end{{table}}\n"
    for name, caption in [
        ("spaces", "First two fitted coordinates in the lexical run"),
        ("diseases", "Assignment tiers across three disease subsets"),
        ("impact", "Citation and translation profiles with observed coverage"),
    ]:
        extra += f"\\begin{{figure}}[htbp]\\centering\\includegraphics[width=\\linewidth]{{figures/public_{name}.pdf}}\\caption{{{caption}}}\\end{{figure}}\n"
    extra += r"""
\clearpage
\section{Checkpoint selection}
The table summarizes minimum validation loss over epochs at each candidate temperature, averaged across five fits. It describes model selection. The held-out set was evaluated after checkpoint selection.
\begin{table}[htbp]
\caption{Mean minimum validation loss by temperature}
\supp{tau}
\end{table}
"""
    rows = []
    for run in ["lexical", "pubmedbert"]:
        for path in sorted((RESULTS / run).glob("*/BioContrastTM/curve.csv")):
            curve = pd.read_csv(path)
            rows.append(
                curve.groupby("tau").validation.min().reset_index().assign(Encoder=run)
            )
    summary = (
        pd.concat(rows)
        .groupby(["Encoder", "tau"])
        .validation.agg(["mean", "std"])
        .reset_index()
    )
    summary.to_latex(NLP / "tables/public_tau.tex", index=False, float_format="%.4f")
    (NLP / "supplement.tex").write_text(
        supplement.replace(r"\end{document}", extra + r"\end{document}"),
        encoding="utf8",
    )


if __name__ == "__main__":
    prepare()
