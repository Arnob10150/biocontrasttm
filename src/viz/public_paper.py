"""Produce manuscript tables, figures and reported values from a completed run."""

import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymannkendall as mk
from scipy.stats import kruskal, spearmanr
from sklearn.metrics import adjusted_rand_score
from statsmodels.stats.multitest import multipletests

ROOT = Path("outputs/public")
PAPER = Path("paper")
BLUE, ORANGE, GREEN = "#0072B2", "#D55E00", "#009E73"
COLORS = {"Pharma": BLUE, "Natural": ORANGE, "Bridge": GREEN}
plt.rcParams.update(
    {
        "pdf.fonttype": 42,
        "font.size": 8,
        "font.family": "Arial",
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def save(fig, name):
    from matplotlib.text import Text

    markers = ["o", "s", "^", "D"]
    for ax in fig.axes:
        for line, marker in zip(ax.lines, markers, strict=False):
            if line.get_marker() not in ("None", "none", "", " "):
                line.set_marker(marker)
        for i, container in enumerate(ax.containers):
            from matplotlib.container import BarContainer

            if isinstance(container, BarContainer):
                for patch in container.patches:
                    if patch.get_width() != 0 and patch.get_height() != 0:
                        patch.set_hatch(["", "//", "..", "xx"][i % 4])
                        patch.set_edgecolor("#333333")
                        patch.set_linewidth(0.35)
    for artist in fig.findobj(match=Text):
        artist.set_text(
            re.sub(
                r"^([A-C])  ", lambda m: "(" + m[1].lower() + ")  ", artist.get_text()
            )
        )
    for ext in ["pdf", "png"]:
        fig.savefig(
            PAPER / "figures" / f"public_{name}.{ext}", bbox_inches="tight", dpi=600
        )
    plt.close(fig)


def table(frame, name, index=True):
    frame = frame.rename_axis(index=None, columns=None)
    options = (
        {"column_format": r"@{}lrrrp{.43\linewidth}@{}"} if name == "topics" else {}
    )
    (PAPER / "tables" / f"public_{name}.tex").write_text(
        frame.to_latex(
            escape=True, na_rep="--", float_format="%.3f", index=index, **options
        ),
        encoding="utf8",
    )


def display(val, digits=3):
    return f"{val:.{digits}f}" if pd.notna(val) else r"\textemdash"


def build(run):
    metrics = pd.read_csv(run / "metrics.csv")
    b = pd.read_csv(run / "bridge.csv")
    assignments = pd.read_csv(run / "assignments.csv", dtype={"PMID": str})
    topic = pd.read_csv(run / "topics.csv")
    score = "BioContrastTM"
    seed = 42
    methods = ["LDA", "CTM", "Frozen", score]
    x = assignments.loc[assignments.seed.eq(seed) & assignments.method.eq(score)].copy()
    x["Assigned"] = x.topic.ge(0)
    ids = pd.read_parquet(ROOT / "sample.parquet").drop(
        columns=["Title", "Abstract", "Model_Text"]
    )
    oa = pd.read_parquet(ROOT / "openalex.parquet")
    icite_path = ROOT / "icite.parquet"
    x = x.merge(
        ids, on=["PMID", "Year", "Corpus_Label", "Split"], validate="one_to_one"
    )
    x = x.merge(oa, on="PMID", how="left", validate="one_to_one")
    x = x.merge(
        pd.read_parquet(icite_path), on="PMID", how="left", validate="one_to_one"
    )
    x["tier"] = np.select(
        [x.ces.ge(0.35), x.ces.le(-0.35), x.ces.notna()],
        ["Pharma", "Natural", "Shared"],
        default="Unassigned",
    )
    x["country_n"] = x.OpenAlex_Countries.fillna("").map(
        lambda s: len(s.split("|")) if s else 0
    )
    retrieval = pd.read_csv(ROOT / "retrieval.csv")
    shares = pd.crosstab(x.Year, x.Corpus_Label).reindex(columns=list(COLORS))
    flow = (
        retrieval.groupby("corpus")[["query_hits", "returned", "eligible"]]
        .sum()
        .rename(
            columns={
                "query_hits": "API hits",
                "returned": "Retrieved",
                "eligible": "Screened in",
            }
        )
    )
    split = pd.crosstab(x.Corpus_Label, x.Split)[["train", "val", "test", "bridge"]]
    table(flow.join(split), "corpus")

    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.45), layout="constrained")
    for label, color in COLORS.items():
        g = retrieval[retrieval.corpus.eq(label)]
        axes[0].plot(g.year, g.query_hits, marker="o", ms=2.8, color=color, label=label)
        axes[1].plot(shares.index, shares[label], marker="o", ms=2.8, color=color)
    axes[0].set(
        yscale="log", title="A  Europe PMC query hits", ylabel="Hits (log scale)"
    )
    axes[1].set(title="B  Year-matched analysis sample", ylabel="Articles")
    for ax in axes:
        ax.set(xticks=[2015, 2018, 2021, 2024, 2026], xlabel="Publication year")
    axes[0].legend(frameon=False, fontsize=7)
    save(fig, "sample")

    keep = ["topics", "c_v", "c_npmi", "diversity", "outliers", "abs_ces"]
    metrics = metrics.reindex(columns=list(dict.fromkeys([*metrics.columns, *keep])))
    grouped = metrics.groupby("method")[keep]
    avg, sd = grouped.mean(), grouped.std()
    labels = ["Topics", r"$C_v$", "NPMI", "Diversity", "Unassigned", "|CES|"]
    pretty = avg.copy().astype(object)
    for key in keep:
        pretty[key] = [
            f"{display(v, 2)} ({display(s, 2)})" if pd.notna(v) else "--"
            for v, s in zip(avg[key], sd[key], strict=True)
        ]
    pretty.columns = [s.replace(r"$", "") for s in labels]
    table(pretty.loc[methods], "benchmark")
    table(
        pretty.loc[["Masked", "K-means 30", "K-means 50", "K-means 75"]], "robustness"
    )
    fig, axes = plt.subplots(1, 3, figsize=(6.8, 2.45), layout="constrained")
    for ax, key, title in zip(
        axes,
        ["c_v", "outliers", "abs_ces"],
        ["A  Coherence", "B  Unassigned", "C  Absolute CES"],
        strict=True,
    ):
        for i, method in enumerate(methods):
            values = metrics.loc[metrics.method.eq(method), key].dropna()
            ax.scatter(
                np.full(len(values), i) + np.linspace(-0.11, 0.11, len(values)),
                values,
                s=15,
                color=BLUE,
                alpha=0.7,
            )
            if len(values):
                ax.plot(
                    [i - 0.2, i + 0.2], [values.mean()] * 2, color="#222222", lw=1.5
                )
        ax.set_xticks(
            range(4), ["LDA", "CTM", "Frozen", "BioContrast"], rotation=35, ha="right"
        )
        ax.set_title(title)
    save(fig, "benchmarks")

    held = assignments.query(
        "seed == @seed and method in ['Frozen', @score] and Split in ['test', 'bridge']"
    )
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.65), layout="constrained")
    for ax, method in zip(axes, ["Frozen", score], strict=True):
        for label, color in COLORS.items():
            g = held[(held.method == method) & (held.Corpus_Label == label)]
            ax.scatter(g.x, g.y, color=color, s=7, alpha=0.62, label=label)
        ax.set(title=method, xticks=[], yticks=[])
    axes[0].legend(frameon=False, fontsize=7)
    save(fig, "spaces")

    e = x[x.Split.isin(["test", "bridge"])]
    ec = e.groupby("Corpus_Label").Assigned.agg(
        total="size", assigned="sum", rate="mean"
    )
    b0 = b.query("seed == @seed and method == @score").set_index("group")
    if not b0.empty:
        b0["Holm p"] = multipletests(b0.p, method="holm")[1]
    table(b0[["bridge_mean", "pure_mean", "delta", "p", "Holm p"]], "bridge")
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.45), layout="constrained")
    for i, (label, color) in enumerate(COLORS.items()):
        a = np.sort(e.loc[e.Corpus_Label.eq(label), "ces"].dropna().abs())
        if len(a):
            axes[0].step(
                np.r_[0, a, 1],
                np.r_[0, np.arange(1, len(a) + 1) / len(a), 1],
                where="post",
                color=color,
                label=label,
            )
        axes[1].bar(i, ec.loc[label, "rate"], color=color)
    axes[0].set(
        xlim=(0, 1.01),
        ylim=(0, 1.03),
        xlabel="Absolute CES",
        ylabel="Cumulative share",
        title="A  Assigned articles",
    )
    axes[0].legend(frameon=False)
    axes[1].set(
        ylim=(0, 1.05), ylabel="Fraction assigned", title="B  Assignment coverage"
    )
    axes[1].set_xticks(range(3), list(COLORS))
    save(fig, "bridge")

    pure = x[x.Split.ne("bridge")]
    assignment_counts = pure.loc[pure.Assigned, "topic"].value_counts()
    top = assignment_counts.head(12).index.tolist()
    annual = pd.crosstab(pure.Year, pure.topic, normalize="index").reindex(
        columns=top, fill_value=0
    )
    fig, ax = plt.subplots(figsize=(6.15, 3.0), layout="constrained")
    im = ax.imshow(annual.T, cmap="cividis", aspect="auto")
    ax.set_xticks(range(len(annual)), annual.index, rotation=45)
    ax.set_yticks(range(len(top)), [f"T{k}" for k in top])
    ax.set(xlabel="Publication year", ylabel="Topic")
    fig.colorbar(im, label="Share of sampled articles")
    save(fig, "time")
    trends = []
    for k in top:
        y = annual[k]
        a = mk.original_test(y.to_numpy())
        b_2025 = mk.original_test(y.loc[y.index < 2026].to_numpy())
        trends.append([f"T{k}", a.slope, a.p, b_2025.slope, b_2025.p])
    trend_table = pd.DataFrame(
        trends, columns=["Topic", "Slope", "p", "Slope to 2025", "p to 2025"]
    )
    trend_table["Holm p"] = multipletests(trend_table.p, method="holm")[1]
    table(trend_table.drop(columns=["p"]), "trends", index=False)

    selected = (
        topic.query("seed == @seed and method == @score")
        .set_index("topic")
        .loc[top[:8]]
        .copy()
    )
    selected.index = [f"T{k}" for k in selected.index]
    selected["terms"] = selected.terms.map(lambda t: "; ".join(t.split(" / ")[:4]))
    table(selected[["pharma", "natural", "ces", "terms"]], "topics")
    coverage = x.groupby("Corpus_Label").agg(
        n=("PMID", "size"),
        linked=("OpenAlex_ID", "count"),
        icite=("icite_snapshot_date", "count"),
        countries=("country_n", lambda a: a.gt(0).sum()),
    )
    table(coverage, "linkage")
    concentration = []
    for label, g in pure.groupby("Corpus_Label"):
        probabilities = g.Journal.str.casefold().value_counts(normalize=True)
        concentration.append(
            [
                label,
                len(g),
                len(probabilities),
                (probabilities**2).sum(),
                probabilities.head(5).sum(),
            ]
        )
    table(
        pd.DataFrame(
            concentration,
            columns=["Corpus", "Articles", "Venues", "HHI", "Top five share"],
        ),
        "venues",
        index=False,
    )
    thresholds = []
    for h in [0.25, 0.35, 0.50]:
        for cohort, g in e.groupby("Corpus_Label"):
            values = g.ces.dropna()
            thresholds.append(
                [
                    h,
                    cohort,
                    len(values),
                    int(values.ge(h).sum()),
                    int(values.abs().lt(h).sum()),
                    int(values.le(-h).sum()),
                ]
            )
    table(
        pd.DataFrame(
            thresholds,
            columns=["Threshold", "Cohort", "Assigned", "Pharma", "Shared", "Natural"],
        ),
        "thresholds",
        index=False,
    )
    measures = [
        ("OpenAlex citations", "OpenAlex_Citations", pure.Year.lt(2025)),
        (
            "Final RCR",
            "iCite_RCR",
            pure.iCite_Provisional.eq(False) & pure.Year.lt(2025),
        ),
        ("Provisional RCR", "iCite_RCR", pure.iCite_Provisional.eq(True)),
        ("APT", "iCite_APT", pure.Year.gt(0)),
        ("Trial share", "Is_Clinical_Trial", pure.Year.gt(0)),
        ("Grant or support record", "Has_Funding", pure.Year.gt(0)),
        ("International share", "country_n", pure.country_n.gt(0)),
    ]
    result = []
    tests = []
    for title, col, flag in measures:
        g = pure.loc[flag & pure.Assigned, ["tier", col]].dropna().copy()
        g[col] = g[col].astype(float)
        if title == "International share":
            g[col] = g[col].gt(1).astype(float)
        groups = [g.loc[g.tier.eq(t), col] for t in ["Pharma", "Shared", "Natural"]]
        pooled = pd.concat(groups)
        tests.append(
            kruskal(*groups).pvalue
            if all(len(a) for a in groups) and pooled.nunique() > 1
            else np.nan
        )
        mean = title in {
            "Trial share",
            "Grant or support record",
            "International share",
        }
        result.append(
            [title]
            + [
                (
                    f"{100 * a.mean():.1f}% ({len(a)})"
                    if mean and len(a)
                    else f"{a.median():.2f} ({len(a)})"
                    if len(a)
                    else "-- (0)"
                )
                for a in groups
            ]
        )
    impact = pd.DataFrame(result, columns=["Measure", "Pharma", "Shared", "Natural"])
    corrected = np.full(len(tests), np.nan)
    valid = np.isfinite(tests)
    if valid.any():
        corrected[valid] = multipletests(np.array(tests)[valid], method="holm")[1]
    impact["Holm p"] = [display(p) if pd.notna(p) else "--" for p in corrected]
    table(impact, "impact", index=False)
    fig, axes = plt.subplots(1, 3, figsize=(6.6, 2.55), layout="constrained")
    for ax, i in zip(axes, [1, 3, 4], strict=True):
        title, col, flag = measures[i]
        for j, label in enumerate(["Pharma", "Shared", "Natural"]):
            g = pure.loc[flag & pure.tier.eq(label), col].dropna().astype(float)
            if len(g):
                med = g.mean() if i == 4 else g.median()
                ax.bar(
                    j,
                    med,
                    color={"Pharma": BLUE, "Shared": GREEN, "Natural": ORANGE}[label],
                )
                if i != 4:
                    ax.vlines(
                        j, g.quantile(0.25), g.quantile(0.75), color="#222222", lw=1
                    )
        ax.set(xticks=range(3), title=title)
        ax.set_xticklabels(["Pharma", "Shared", "Natural"], rotation=35, ha="right")
    save(fig, "impact")
    both = pure[["OpenAlex_Citations", "Europe_PMC_Citations"]].dropna()
    corr = spearmanr(both.iloc[:, 0], both.iloc[:, 1]).statistic
    flags = pd.crosstab(
        pure.Year, pure.iCite_Provisional.astype("string").fillna("missing")
    )
    flags.to_csv(ROOT / "rcr_flags.csv")
    table(flags, "rcr")
    disease = pure.explode("MeSH_Disease_C_Codes").dropna(
        subset=["MeSH_Disease_C_Codes"]
    )
    report_codes = ["C18.452.394.750.149", "C04.588.180", "C10.228.140.380.100"]
    disease = disease[disease.MeSH_Disease_C_Codes.isin(report_codes)]
    fig, axes = plt.subplots(
        1, 3, figsize=(6.5, 2.7), layout="constrained", sharex=True
    )
    drows = []
    for ax, code, name in zip(
        axes,
        report_codes,
        ["Type 2 diabetes", "Breast neoplasms", "Alzheimer disease"],
        strict=True,
    ):
        subset = disease[disease.MeSH_Disease_C_Codes.eq(code)]
        for i, label in enumerate(["Pharma", "Natural"]):
            g = subset[subset.Corpus_Label.eq(label)]
            shares_case = g.tier.value_counts(normalize=True).reindex(
                ["Pharma", "Shared", "Natural", "Unassigned"], fill_value=0
            )
            offset = 0
            for s, color in zip(
                shares_case, [BLUE, GREEN, ORANGE, "#9D9D9D"], strict=True
            ):
                ax.barh(i, s, left=offset, color=color)
                offset += s
            drows.append([name, label, len(g), *shares_case])
        ax.set(title=name, xlim=(0, 1), xlabel="Share")
        ax.set_yticks([0, 1], ["Pharma", "Natural"])
    from matplotlib.patches import Patch

    fig.legend(
        handles=[
            Patch(color=c, label=n)
            for c, n in zip(
                [BLUE, GREEN, ORANGE, "#9D9D9D"],
                ["Pharma tier", "Shared tier", "Natural tier", "Unassigned"],
                strict=True,
            )
        ],
        loc="outside lower center",
        ncol=4,
        frameon=False,
        fontsize=7,
    )
    save(fig, "diseases")
    table(
        pd.DataFrame(
            drows,
            columns=[
                "Disease",
                "Corpus",
                "n",
                "Pharma",
                "Shared",
                "Natural",
                "Unassigned",
            ],
        ),
        "disease",
        index=False,
    )

    def cmd(name, val):
        return "\\newcommand{\\" + name + "}{" + str(val) + "}"

    lines = [
        cmd("StudyN", len(x)),
        cmd("PureN", len(pure)),
        cmd("BridgeN", int(split.bridge.sum())),
        cmd("TestN", int(split.test.sum())),
        cmd("TrainingN", int(split.train.sum())),
        cmd("ValidationN", int(split.val.sum())),
        cmd("OpenAlexN", x.OpenAlex_ID.count()),
        cmd("ICiteN", x.icite_snapshot_date.count()),
        cmd("ReportTopics", len(assignment_counts)),
        cmd("CitationAgreement", display(corr)),
        cmd("CitationPairs", len(both)),
        cmd("FrozenCoverage", display(1 - avg.loc["Frozen", "outliers"])),
        cmd("ContrastCoverage", display(1 - avg.loc[score, "outliers"])),
        cmd("FrozenCV", display(avg.loc["Frozen", "c_v"])),
        cmd("ContrastCV", display(avg.loc[score, "c_v"])),
        cmd("FrozenCES", display(avg.loc["Frozen", "abs_ces"])),
        cmd("ContrastCES", display(avg.loc[score, "abs_ces"])),
        cmd("MaskedCES", display(avg.loc["Masked", "abs_ces"])),
        cmd("MaskedCV", display(avg.loc["Masked", "c_v"])),
        cmd("BridgeCoverage", display(ec.loc["Bridge", "rate"])),
        cmd("PharmaCoverage", display(ec.loc["Pharma", "rate"])),
        cmd("NaturalCoverage", display(ec.loc["Natural", "rate"])),
        cmd(
            "BridgeCES", display(e.loc[e.Corpus_Label.eq("Bridge"), "ces"].abs().mean())
        ),
        cmd(
            "PharmaCES", display(e.loc[e.Corpus_Label.eq("Pharma"), "ces"].abs().mean())
        ),
        cmd(
            "NaturalCES",
            display(e.loc[e.Corpus_Label.eq("Natural"), "ces"].abs().mean()),
        ),
        cmd("APIMin", retrieval.retrieved_utc.min()[:10]),
        cmd("APIMax", retrieval.retrieved_utc.max()[:10]),
    ]
    (PAPER / "tables" / "public_values.tex").write_text(
        "\n".join(lines) + "\n", encoding="ascii"
    )
    x[["PMID", "OpenAlex_ID", "Year", "Corpus_Label", "Split", "topic", "ces"]].to_csv(
        ROOT / "study_ids.csv", index=False
    )
    run_info = json.loads((run / "run.json").read_text())
    encoder = run_info["encoder"]
    if "TF-IDF" in encoder:
        description = (
            "The base representation uses sublinear TF--IDF, a vocabulary restricted to terms present in at least "
            "three training documents, and 128-dimensional truncated singular value decomposition. "
            "The vocabulary and projection were fitted on the pure training documents and vectors were normalized."
        )
        implication = (
            "This experiment tests a disease-conditioned head on a lexical representation. A separate "
            "experiment would be needed to establish transfer of these effects to a pretrained biomedical encoder."
        )
    else:
        description = (
            "The base representation uses frozen NeuML PubMedBERT sentence embeddings, "
            "with model-defined mean pooling and L2 normalization. "
            "The revision was b79526d6ef3645e0df4530322e266f24c829f5ef."
        )
        implication = (
            "This experiment uses one frozen biomedical encoder. Encoder and tokenizer choices "
            "could change the granularity and coverage of the resulting topic map."
        )
    frozen_k, trained_k = avg.loc["Frozen", "topics"], avg.loc[score, "topics"]
    center = (
        "Both adjusted rank tests supported lower absolute CES for Bridge papers."
        if len(b0) == 2 and b0["Holm p"].lt(0.05).all()
        else "The two adjusted rank comparisons did not jointly support Bridge centering."
    )
    interpretation = (
        "The projection produced a coarser map on average. Increased coherence, where present, "
        "must be read in the context of a reduction in the number of available topics."
        if trained_k < frozen_k
        else "The projection produced at least as many topics on average as the unprojected representation. "
        "Differences in coherence and coverage still need separate interpretation."
    )
    shared = int(pure.tier.eq("Shared").sum())
    impact_note = (
        f"The seed-42 map placed {shared} pure-corpus articles in the shared tier."
        if shared
        else "The seed-42 map produced no shared-tier pure-corpus articles, which precluded three-tier tests."
    )
    extra = [
        cmd("EncoderDescription", description),
        cmd("EncoderLimitation", implication),
        cmd("ValidationBatches", run_info["val_pairs"]),
        cmd(
            "ProminentTopics",
            (
                "The largest two clusters were dominated by drug discovery and herbal or traditional medicine terms. "
                "The smaller topics centered on silver nanoparticle and chloroplast genome terminology."
                if "TF-IDF" in encoder
                else "The top terms provide evidence of lexical composition and serve as descriptors of the fitted topics."
            ),
        ),
        cmd("CenteringOutcome", center),
        cmd("GranularityOutcome", interpretation),
        cmd("ImpactOutcome", impact_note),
        cmd("FrozenTopics", display(frozen_k, 1)),
        cmd("ContrastTopics", display(trained_k, 1)),
        cmd("MaskTopics", display(avg.loc["Masked", "topics"], 1)),
        cmd("MapAssigned", int(pure.Assigned.sum())),
        cmd(
            "FinalRCRCount",
            int(
                (
                    pure.iCite_Provisional.eq(False)
                    & pure.Year.lt(2025)
                    & pure.iCite_RCR.notna()
                ).sum()
            ),
        ),
    ]
    with (PAPER / "tables" / "public_values.tex").open("a", encoding="ascii") as f:
        f.write("\n".join(extra) + "\n")
    from itertools import combinations

    stability = []
    for method in methods:
        g = assignments.loc[
            assignments.method.eq(method) & assignments.Split.eq("test")
        ]
        pred = g.pivot(index="PMID", columns="seed", values="topic")
        ari = [
            adjusted_rand_score(pred[a], pred[b])
            for a, b in combinations(pred.columns, 2)
        ]
        stability.append([method, len(ari), np.mean(ari), np.min(ari), np.max(ari)])
    table(
        pd.DataFrame(
            stability, columns=["Model", "Pairs", "Mean ARI", "Minimum", "Maximum"]
        ),
        "stability",
        index=False,
    )
    if not (PAPER / "figures/public_workflow.drawio").exists():
        workflow()


def workflow():
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")

    def box(x, y, w, label, detail, color):
        from matplotlib.patches import Rectangle

        ax.add_patch(
            Rectangle((x, y), w, 0.18, facecolor=color + "17", edgecolor=color, lw=0.8)
        )
        ax.text(x + 0.018, y + 0.115, label, weight="bold", fontsize=8.5)
        ax.text(x + 0.018, y + 0.049, detail, fontsize=7.5)

    def arrow(x, y, xx, yy):
        ax.annotate(
            "",
            (xx, yy),
            (x, y),
            arrowprops={"arrowstyle": "->", "lw": 0.9, "color": "#456070"},
        )

    box(
        0.00,
        0.80,
        0.67,
        "Europe PMC MED collection",
        "English open-access articles with title and abstract",
        BLUE,
    )
    box(0.72, 0.80, 0.28, "Bridge records", "Both search blocks", GREEN)
    box(
        0.00,
        0.54,
        0.67,
        "Year-matched pure corpora",
        "Fit and validate on separate groups of articles",
        BLUE,
    )
    box(0.72, 0.54, 0.28, "Held-out inference", "Use the fitted map", GREEN)
    box(
        0.00,
        0.28,
        0.67,
        "Disease-conditioned contrastive projection",
        "MeSH codes form training pairs",
        ORANGE,
    )
    box(
        0.00,
        0.02,
        0.67,
        "Topic extraction and validation",
        "UMAP, HDBSCAN, ranked terms and corpus exclusivity",
        BLUE,
    )
    box(0.72, 0.02, 0.28, "Metadata linkage", "OpenAlex and iCite", GREEN)
    for x, y, xx, yy in [
        (0.3, 0.80, 0.3, 0.72),
        (0.3, 0.54, 0.3, 0.46),
        (0.3, 0.28, 0.3, 0.20),
        (0.86, 0.80, 0.86, 0.72),
        (0.86, 0.54, 0.86, 0.20),
        (0.67, 0.11, 0.72, 0.11),
    ]:
        arrow(x, y, xx, yy)
    save(fig, "workflow")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
