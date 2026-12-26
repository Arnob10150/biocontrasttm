from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

plt.rcParams.update(
    {
        "pdf.fonttype": 42,
        "font.size": 8,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.titleweight": "bold",
    }
)
blue, red, green = "#0072B2", "#D55E00", "#009E73"
ink = "#172D40"


def save(fig, folder, name, smoke=False):
    if smoke:
        fig.suptitle("SYNTHETIC SOFTWARE CHECK", fontsize=9)
    for ext in ["pdf", "png"]:
        fig.savefig(
            folder / (name + "." + ext), dpi=300, bbox_inches="tight", pad_inches=0.04
        )
    plt.close(fig)


def diagram(folder):
    fig, ax = plt.subplots(figsize=(6.2, 4.35))
    ax.set(xlim=(0, 100), ylim=(0, 100))
    ax.axis("off")

    def box(x, y, w, title, detail, color):
        ax.add_patch(Rectangle((x, y), w, 17, fc=color + "10", ec="none"))
        ax.add_patch(Rectangle((x, y), 0.7, 17, fc=color, ec="none"))
        ax.text(x + 2, y + 11, title, weight="bold", color=ink, fontsize=9)
        ax.text(x + 2, y + 4, detail, color=ink, fontsize=8)

    def arrow(x, y, u, v, c=ink):
        ax.annotate(
            "",
            xy=(u, v),
            xytext=(x, y),
            arrowprops={"arrowstyle": "->", "color": c, "lw": 1},
        )

    box(
        0,
        82,
        65,
        "Scopus and Web of Science",
        "Deduplicate articles and match years",
        blue,
    )
    box(69, 82, 31, "Bridge set", "Both concepts", green)
    box(0, 55, 42, "Frozen encoder", "Title and abstract only", blue)
    box(46, 55, 54, "Disease matching", "Same code across corpora", red)
    box(
        0,
        28,
        65,
        "Contrastive projection",
        "Train on pure corpora and tune on validation data",
        blue,
    )
    box(69, 28, 31, "Holdout", "Project after fit", green)
    box(0, 1, 47, "Topic extraction", "UMAP, HDBSCAN and terms", blue)
    box(52, 1, 48, "Exclusivity and outcomes", "Compare shares and coverage", green)
    for x in [21, 56]:
        arrow(x, 82, x, 72)
        arrow(x, 55, x, 45)
    arrow(84, 82, 84, 45, green)
    arrow(21, 28, 21, 18)
    arrow(47, 9, 52, 9)
    arrow(84, 28, 84, 18, green)
    save(fig, folder, "fig1_pipeline_architecture")


def render(out, smoke):
    folder = out / "figures" if smoke else Path("paper/figures")
    tables = out / "tables" if smoke else Path("paper/tables")
    for path in [folder, tables]:
        path.mkdir(exist_ok=True)
    diagram(folder)
    f = out / "42_union"
    labels = pd.read_csv(out / "labels.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3), layout="constrained")
    for ax, name in zip(axes, ["Domain", "BioContrastTM"], strict=True):
        z = np.load(f / (name + ".npy"))
        for label, color in zip(
            ["Pharma", "Natural", "Bridge"], [blue, red, green], strict=True
        ):
            points = z[labels.Corpus_Label == label]
            ax.scatter(*points.T, s=3, c=color, alpha=0.65, label=label)
        ax.set(title=name, xticks=[], yticks=[])
    axes[0].legend(fontsize=7)
    save(fig, folder, "fig2_umap_contrastive_comparison", smoke)
    shares = pd.read_csv(f / "shares.csv", index_col=0)
    trend = pd.read_csv(f / "trends.csv").set_index("topic")
    data = shares[shares.mean().nlargest(20).index].T
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    im = ax.imshow(data, cmap="cividis", aspect="auto")
    ax.set_xticks(range(len(shares)), shares.index, rotation=45)
    ax.set_yticks(
        range(len(data)),
        [t + ("*" if trend.loc[int(t), "p"] < 0.05 else "") for t in data.index],
    )
    ax.set_ylabel("Topic")
    fig.colorbar(im, label="Annual share")
    save(fig, folder, "fig3_longitudinal_heatmap", smoke)
    impact = pd.read_csv(f / "impact.csv")
    fig, axes = plt.subplots(1, 3, figsize=(6.4, 2.6), layout="constrained")
    for ax, key, title in zip(
        axes,
        ["iCite_RCR", "iCite_APT", "Is_Clinical_Trial"],
        ["Final RCR", "Mean APT", "Trial share"],
        strict=True,
    ):
        s = (
            impact[(impact.measure == key) & (impact.stage != "provisional")]
            .set_index("tier")["mean"]
            .reindex(["Pharma", "Shared", "Natural"])
        )
        ax.bar(s.index, s, color=[blue, green, red])
        ax.tick_params(axis="x", rotation=40)
        ax.set_title(title)
    save(fig, folder, "fig4_impact_translation_gap", smoke)
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3), layout="constrained")
    for ax, file in zip(axes, ["venues", "countries"], strict=True):
        x = pd.read_csv(f / (file + ".csv"), index_col=0)
        x = (
            x[["hhi", "gini", "funding", "oa"]].T
            if file == "venues"
            else x.loc[x.sum(axis=1).nlargest(5).index]
        )
        if len(x):
            x.plot.barh(ax=ax, color=[red, blue], legend=False)
        else:
            ax.text(
                0.5, 0.5, "No usable country data", ha="center", transform=ax.transAxes
            )
        ax.set_xlabel("Share or index" if file == "venues" else "Share by country")
    axes[0].legend()
    save(fig, folder, "fig5_funding_geography_hhi", smoke)
    cases = pd.read_csv(f / "cases.csv", index_col=[0, 1])
    fig, axes = plt.subplots(1, 3, figsize=(7, 3), layout="constrained")
    for ax, (code, g) in zip(axes, cases.groupby(level=0), strict=False):
        x = g.droplevel(0).T
        x.loc[x.sum(axis=1).nlargest(6).index].plot.barh(
            ax=ax, color=[red, blue], legend=False
        )
        ax.set_title(code, fontsize=7)
    axes[0].legend()
    save(fig, folder, "fig6_disease_case_studies", smoke)
    m = pd.read_csv(out / "metrics.csv")
    m = m.reindex(
        columns=list(
            dict.fromkeys(
                [
                    *m.columns,
                    "c_v",
                    "c_npmi",
                    "diversity",
                    "outliers",
                    "silhouette",
                    "db",
                ]
            )
        )
    )
    stats = m.groupby("method")[
        ["c_v", "c_npmi", "diversity", "outliers", "silhouette", "db"]
    ].agg(
        lambda x: (
            f"{x.mean():.2f} ({x.std():.2f})" if x.count() > 1 else f"{x.mean():.2f}"
        )
    )
    tests = pd.read_csv(out / "paired.csv")
    stats["Holm p"] = tests[tests.metric == "c_v"].set_index("method").holm
    sens = (
        pd.read_csv(out / "sensitivity.csv")
        .groupby("variant")[["abs_ces", "c_v", "ari", "jaccard"]]
        .mean()
    )
    b = pd.read_csv(f / "bridge.csv")
    sens["delta"] = np.nan
    sens["p"] = np.nan
    for r in b.itertuples():
        sens.loc["Bridge " + r.group, ["delta", "p"]] = [r.delta, r.p]
    for i, x in enumerate(
        [pd.read_csv(out / "corpus.csv", index_col=0), stats, sens], 1
    ):
        x.index.name = None
        x.columns.name = None
        (tables / f"table{i}.tex").write_text(
            x.replace("nan", "--").to_latex(
                escape=True, float_format="%.3f", na_rep="--"
            )
        )


if __name__ == "__main__":
    diagram(Path("paper/figures"))
