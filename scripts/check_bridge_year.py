"""Compare assigned overlap articles within year and summarize across model seeds."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = Path("outputs/public/lexical")


def compare(g, label):
    differences = []
    deltas = []
    for _, year in g.groupby("Year"):
        a = year.loc[year.Corpus_Label.eq("Bridge"), "ces"].dropna().abs()
        b = year.loc[year.Corpus_Label.eq(label), "ces"].dropna().abs()
        if len(a) and len(b):
            differences.append(a.mean() - b.mean())
            deltas.append(2 * mannwhitneyu(a, b).statistic / (len(a) * len(b)) - 1)
    if not differences:
        return 0, np.nan, np.nan
    return len(differences), np.mean(differences), np.mean(deltas)


if __name__ == "__main__":
    d = pd.read_csv(ROOT / "assignments.csv")
    d = d[d.Split.isin(["test", "bridge"]) & d.method.isin(["Frozen", "BioContrastTM"])]
    rows = []
    for (method, seed), g in d.groupby(["method", "seed"]):
        for label in ["Pharma", "Natural"]:
            years, delta_mean, delta_rank = compare(g, label)
            rows.append(
                {
                    "model": method,
                    "seed": seed,
                    "comparison": label,
                    "years": years,
                    "mean_difference": delta_mean,
                    "delta": delta_rank,
                }
            )
    result = pd.DataFrame(rows)
    result.to_csv(ROOT / "bridge_year.csv", index=False)
    summary = (
        result.groupby(["model", "comparison"])
        .agg(
            years=("years", "min"),
            difference=("mean_difference", "mean"),
            delta=("delta", "mean"),
            delta_min=("delta", "min"),
            delta_max=("delta", "max"),
        )
        .reset_index()
        .set_axis(
            [
                "Model",
                "Pure group",
                "Years",
                "Mean diff.",
                "Cliff delta",
                "Min.",
                "Max.",
            ],
            axis=1,
        )
    )
    (Path("paper/tables") / "public_bridge_year.tex").write_text(
        summary.to_latex(index=False, escape=True, float_format="%.3f"), encoding="utf8"
    )
    print(summary.to_string(index=False))
