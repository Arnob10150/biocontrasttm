import numpy as np
import pandas as pd
import pymannkendall as mk
import scikit_posthocs as sp
from scipy.stats import entropy, kruskal


def venue(counts):
    x = np.sort(np.asarray(counts, dtype=float))
    p = x / x.sum()
    n = len(x)
    return np.sum(p * p), 2 * np.dot(np.arange(1, n + 1), p) / n - (n + 1) / n


def tiers(x, t=0.35):
    return np.select(
        [x.ge(t), x.le(-t), x.notna()],
        ["Pharma", "Natural", "Shared"],
        default="Unassigned",
    )


def longitudinal(d):
    shares = pd.crosstab(d.Year, d.topic, normalize="index").drop(
        columns=-1, errors="ignore"
    )
    rows = []
    for topic in shares:
        y = shares[topic]
        if len(y) >= 3:
            result = mk.original_test(
                y.reindex(range(y.index.min(), y.index.max() + 1)).values
            )
            rows.append({"topic": topic, "p": result.p, "slope": result.slope})
    return shares, pd.DataFrame(rows)


def report(df, folder, override=None):
    d = df[df.Split != "bridge"].copy()
    d["tier"] = tiers(d.ces)
    d["oa"] = (
        d.OA_Status.str.lower()
        .str.strip()
        .map(
            lambda s: (
                np.nan
                if s in ["", "unknown", "n/a", "na"]
                else int(s not in ["closed", "no", "non-oa", "non-open access"])
            )
        )
    )
    shares, trends = longitudinal(d)
    longitudinal(d[d.Year < 2026])[1].to_csv(
        folder / "trends_through_2025.csv", index=False
    )
    d.assign(
        linked=d.PMID.ne(""), disease=d.MeSH_Disease_C_Codes.map(len).gt(0)
    ).groupby(["Year", "Corpus_Label"])[["linked", "disease", "oa"]].agg(
        ["count", "mean"]
    ).to_csv(folder / "coverage.csv")
    pd.crosstab(d.Year, d.iCite_Provisional.astype("string").fillna("unknown")).to_csv(
        folder / "rcr_flags.csv"
    )
    shares.to_csv(folder / "shares.csv")
    trends.to_csv(folder / "trends.csv", index=False)
    rows = []
    for name, g in d.groupby("Corpus_Label"):
        hhi, gini = venue(g.Journal.value_counts())
        country = g.Affil_Country.replace("", np.nan).value_counts(normalize=True)
        rows.append(
            {
                "corpus": name,
                "hhi": hhi,
                "gini": gini,
                "funding": g.Has_Funding.mean(),
                "n_country": g.Affil_Country.ne("").sum(),
                "n_access": g.oa.count(),
                "n": len(g),
                "oa": g.oa.mean(),
                "country_entropy": entropy(country) if len(country) else np.nan,
            }
        )
    pd.DataFrame(rows).set_index("corpus").to_csv(folder / "venues.csv")
    pd.crosstab(
        d.Affil_Country.replace("", np.nan), d.Corpus_Label, normalize="columns"
    ).to_csv(folder / "countries.csv")
    cases = d.explode("MeSH_Disease_C_Codes")
    counts = pd.crosstab(cases.MeSH_Disease_C_Codes, cases.Corpus_Label)
    codes = (
        override
        or counts[counts.min(axis=1) > 0].sum(axis=1).nlargest(3).index.tolist()
    )
    cases = cases[cases.MeSH_Disease_C_Codes.isin(codes)]
    pd.crosstab(
        [cases.MeSH_Disease_C_Codes, cases.Corpus_Label], cases.topic, normalize="index"
    ).to_csv(folder / "cases.csv")
    d = d[d.tier != "Unassigned"].copy()
    rows = []
    for stage, cond in [
        ("final", d.iCite_Provisional.eq(False) & (d.Year < 2025)),
        ("provisional", d.iCite_Provisional.eq(True) & (d.Year >= 2025)),
        ("all", d.Year > 0),
    ]:
        for key in (
            ["iCite_RCR", "iCite_NIH_Percentile"]
            if stage != "all"
            else [
                "WoS_TC",
                "Scopus_CitedBy",
                "iCite_APT",
                "Is_Clinical_Trial",
                "iCite_Human",
                "iCite_Animal",
                "iCite_MolCell",
            ]
        ):
            x = d.loc[cond, ["tier", key]].dropna().copy()
            x[key] = x[key].astype(float)
            groups = x.groupby("tier")[key]
            p = np.nan
            if len(groups) == 3 and x[key].nunique() > 1:
                p = kruskal(*[g for _, g in groups]).pvalue
                sp.posthoc_dunn(
                    x, val_col=key, group_col="tier", p_adjust="holm"
                ).to_csv(folder / f"dunn_{stage}_{key}.csv")
            for t, g in groups:
                rows.append(
                    {
                        "tier": t,
                        "stage": stage,
                        "measure": key,
                        "n": len(g),
                        "mean": g.mean(),
                        "median": g.median(),
                        "p": p,
                    }
                )
    pd.DataFrame(rows).to_csv(folder / "impact.csv", index=False)
