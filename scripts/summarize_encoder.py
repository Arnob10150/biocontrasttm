"""Summarize the completed frozen PubMedBERT sensitivity without changing the primary run."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path("outputs/public/pubmedbert")
TABLES = Path("paper/tables")


if __name__ == "__main__":
    config = json.loads((ROOT / "run.json").read_text())
    metrics = pd.read_csv(ROOT / "metrics.csv")
    assert "pubmedbert" in config["encoder"].lower()
    assert metrics.seed.nunique() == 5 and len(metrics) == 40
    methods = ["Frozen", "LDA", "CTM", "BioContrastTM", "Masked"]
    fields = ["topics", "c_v", "c_npmi", "diversity", "outliers", "abs_ces"]
    metrics = metrics[metrics.method.isin(methods)]
    grouped = metrics.groupby("method")[fields]
    means, sds = grouped.mean().loc[methods], grouped.std().loc[methods]
    formatted = means.copy().astype(object)
    for field in fields:
        formatted[field] = [
            f"{mean:.2f} ({sd:.2f})" if pd.notna(mean) else "--"
            for mean, sd in zip(means[field], sds[field], strict=True)
        ]
    formatted.columns = ["Topics", "C_v", "NPMI", "Diversity", "Unassigned", "|CES|"]
    formatted.index.name = None
    (TABLES / "public_encoder.tex").write_text(
        formatted.to_latex(escape=True), encoding="utf8"
    )
    frozen, projected = means.loc["Frozen"], means.loc["BioContrastTM"]
    contrasts = pd.read_csv(ROOT / "bridge.csv")
    contrast42 = contrasts[
        (contrasts.seed == 42) & (contrasts.method == "BioContrastTM")
    ].set_index("group")
    from statsmodels.stats.multitest import multipletests

    supported = (
        len(contrast42) == 2
        and (multipletests(contrast42.p, method="holm")[1] < 0.05).all()
    )
    result = {
        "SemanticFrozenCV": frozen.c_v,
        "SemanticProjectedCV": projected.c_v,
        "SemanticFrozenCES": frozen.abs_ces,
        "SemanticProjectedCES": projected.abs_ces,
        "SemanticFrozenTopics": frozen.topics,
        "SemanticProjectedTopics": projected.topics,
        "SemanticFrozenCoverage": 1 - frozen.outliers,
        "SemanticProjectedCoverage": 1 - projected.outliers,
        "SemanticBridgePharma": contrast42.delta.get("Pharma", float("nan")),
        "SemanticBridgeNatural": contrast42.delta.get("Natural", float("nan")),
    }
    commands = [
        f"\\newcommand{{\\{key}}}{{{value:.3f}}}"
        if pd.notna(value)
        else f"\\newcommand{{\\{key}}}{{\\textemdash}}"
        for key, value in result.items()
    ]
    statement = (
        "The two adjusted contrasts support lower absolute CES for assigned Bridge articles."
        if supported
        else "The two adjusted contrasts do not jointly support lower absolute CES for assigned Bridge articles."
    )
    commands.append(r"\newcommand{\SemanticCentering}{" + statement + "}")
    (TABLES / "public_encoder_values.tex").write_text(
        "\n".join(commands) + "\n", encoding="utf8"
    )
    print(means.round(3).to_string(), flush=True)
    print(contrast42.round(4).to_string(), flush=True)
