"""Render preservation tables, figure and reported values into the NLP manuscript folder."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

ROOT = Path("outputs/public")
OUT = ROOT / "preservation"
PAPER = Path("nlp")
BLUE, ORANGE, GREEN, GREY = "#0072B2", "#D55E00", "#009E73", "#666666"
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 8, "font.family": "Arial",
                     "axes.spines.top": False, "axes.spines.right": False})
ORDER = ["Frozen", "lambda=0", "lambda=0.25", "lambda=1", "lambda=4", "Label only", "Masked"]
LABEL = {"Frozen": "Frozen", "lambda=0": r"$\lambda=0$ (BioContrastTM)", "lambda=0.25": r"$\lambda=0.25$",
         "lambda=1": r"$\lambda=1$ (NP)", "lambda=4": r"$\lambda=4$", "Label only": r"Label only, $\lambda=1$",
         "Masked": r"Masked, $\lambda=1$"}


def load():
    r = pd.concat([pd.read_csv(OUT / "results.csv"), pd.read_csv(OUT / "results_extra.csv")])
    b = pd.concat([pd.read_csv(OUT / "bridge.csv"), pd.read_csv(OUT / "bridge_extra.csv")])
    t = pd.read_csv(OUT / "tiers.csv")
    base = r[~r.method.str.contains("K=")]
    check = base.merge(t, on=["encoder", "seed", "method"], suffixes=("", "_t"))
    assert len(check) == len(base) and check.topics.eq(check.topics_t).all(), "reclustering mismatch"
    return r, b, t


def ms(g, col, d=3):
    return f"{g[col].mean():.{d}f} ({g[col].std():.{d}f})"


def main():
    r, b, t = load()
    rows = []
    for enc in ["lexical", "pubmedbert"]:
        for m in ORDER:
            g = r[(r.encoder == enc) & (r.method == m)]
            if g.empty:
                continue
            h = t[(t.encoder == enc) & (t.method == m)]
            rows.append({
                "Encoder": "TF--IDF" if enc == "lexical" else "PubMedBERT",
                "Model": LABEL[m],
                "Topics": f"{g.topics.mean():.1f}",
                "Range": f"{h.perturbed_min.min()}--{h.perturbed_max.max()}",
                "P/N/S at $K{=}30$": f"{h.km30_pharma.mean():.1f}/{h.km30_natural.mean():.1f}/{h.km30_shared.mean():.1f}",
                "Unassigned": f"{g.outliers.mean():.3f}",
                "$C_v$": ms(g, "c_v"),
                "NPMI": f"{g.c_npmi.mean():.3f}",
                "Diversity": f"{g.diversity.mean():.3f}",
                "|CES|": f"{g.abs_ces.mean():.3f}",
                "kNN overlap": f"{g.knn_overlap.mean():.3f}",
                "kNN purity": f"{g.knn_corpus.mean():.3f}",
            })
    frame = pd.DataFrame(rows)
    body = frame.to_latex(index=False, escape=False, column_format="@{}llrrlrlrrrrr@{}")
    (PAPER / "tables" / "public_preservation.tex").write_text(
        body.replace("|CES|", r"$|$CES$|$"), encoding="utf8")

    lex = r[r.encoder == "lexical"]
    krows = []
    for k in [30, 50, 75]:
        f = lex[lex.method == f"Frozen K={k}"].set_index("seed")
        p = lex[lex.method == f"lambda=1 K={k}"].set_index("seed")
        num = ["c_v", "c_npmi", "diversity", "abs_ces"]
        d = p[num] - f.reindex(p.index)[num]
        krows.append({"$K$": k, "Frozen $C_v$": f"{f.c_v.mean():.3f}", "NP $C_v$": f"{p.c_v.mean():.3f}",
                      r"$\Delta C_v$": f"{d.c_v.mean():+.3f}", "Frozen NPMI": f"{f.c_npmi.mean():.3f}",
                      "NP NPMI": f"{p.c_npmi.mean():.3f}", r"$\Delta$NPMI": f"{d.c_npmi.mean():+.3f}",
                      r"Seeds $\Delta$NPMI$>0$": f"{int((d.c_npmi > 0).sum())}/5",
                      r"$\Delta$Diversity": f"{d.diversity.mean():+.3f}", r"$\Delta|$CES$|$": f"{d.abs_ces.mean():+.3f}"})
    (PAPER / "tables" / "public_preservation_k.tex").write_text(
        pd.DataFrame(krows).to_latex(index=False, escape=False, column_format="@{}rrrrrrrrrr@{}"), encoding="utf8")

    brows = []
    for enc in ["lexical", "pubmedbert"]:
        for m in ORDER:
            g = b[(b.encoder == enc) & (b.method == m)]
            if g.empty:
                continue
            row = {"Encoder": "TF--IDF" if enc == "lexical" else "PubMedBERT", "Model": LABEL[m]}
            for grp in ["Pharma", "Natural"]:
                x = g[g.group == grp]
                row[f"$\\delta$ vs {grp}"] = f"{x.delta.mean():+.3f}"
                row[f"Seeds $\\delta<0$ ({grp})"] = f"{int((x.delta < 0).sum())}/5"
            s42 = g[g.seed == 42].sort_values("group")
            holm = multipletests(s42.p, method="holm")[1]
            row["Seed-42 Holm $p$ (N, P)"] = ", ".join(f"{v:.3f}" for v in holm)
            brows.append(row)
    (PAPER / "tables" / "public_preservation_bridge.tex").write_text(
        pd.DataFrame(brows).to_latex(index=False, escape=False, column_format="@{}llrrrrl@{}"), encoding="utf8")

    fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.9), gridspec_kw={"width_ratios": [1.1, 1]})
    offsets = {"lambda=0": (-4, 5), "lambda=0.25": (-6, 5), "lambda=1": (-14, -11), "lambda=4": (7, -10),
               "Label only": (4, 2), "Masked": (4, -3)}
    names = {"lambda=0": "\u03bb=0", "lambda=0.25": "\u03bb=0.25", "lambda=1": "\u03bb=1",
             "lambda=4": "\u03bb=4", "Label only": "label only", "Masked": "masked"}
    for enc, color, mark in [("lexical", BLUE, "o"), ("pubmedbert", ORANGE, "s")]:
        frozen = r[(r.encoder == enc) & (r.method == "Frozen")].knn_corpus.mean()
        ax[0].axhline(frozen, color=color, lw=0.7, ls=":")
        ax[0].text(0.525, frozen, f"frozen ({'TF\u2013IDF' if enc == 'lexical' else 'PubMedBERT'}), overlap 1",
                   color=color, fontsize=6, ha="right", va="bottom")
        for m in ORDER[1:]:
            g = r[(r.encoder == enc) & (r.method == m)]
            if g.empty:
                continue
            x, y = g.knn_overlap.mean(), g.knn_corpus.mean()
            ax[0].errorbar(x, y, xerr=g.knn_overlap.std(), yerr=g.knn_corpus.std(), fmt=mark, color=color,
                           ms=4, capsize=1.5, lw=0.6, mfc="white" if m in ["Label only", "Masked"] else color)
            if enc == "lexical":
                dx, dy = offsets[m]
                ax[0].annotate(names[m], (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=6, color=color)
        ax[0].plot([], [], mark, color=color, label="TF\u2013IDF" if enc == "lexical" else "PubMedBERT")
    ax[0].set_xlim(0.22, 0.53)
    ax[0].set_xlabel("kNN overlap with frozen space (structure kept)")
    ax[0].set_ylabel("kNN corpus purity (separation)")
    ax[0].set_title("(a)  Structure versus separation", loc="left", fontsize=8)
    ax[0].legend(frameon=False, fontsize=7, loc="lower center", bbox_to_anchor=(0.62, 0.12))
    lexm = ORDER
    tt = t[t.encoder == "lexical"]
    for i, m in enumerate(lexm):
        h = tt[tt.method == m].sort_values("seed")
        for j, (_, row) in enumerate(h.iterrows()):
            xx = i + (j - 2) * 0.12
            ax[1].vlines(xx, row.perturbed_min, row.perturbed_max, color=BLUE if i else GREY, lw=1.2)
            ax[1].plot(xx, row.topics, "o", color=BLUE if i else GREY, ms=2.5)
    ax[1].set_yscale("log")
    ax[1].set_yticks([2, 3, 5, 10, 20, 50], ["2", "3", "5", "10", "20", "50"])
    ax[1].set_xticks(range(len(lexm)), [names.get(m, m) for m in lexm], rotation=30, ha="right")
    ax[1].set_ylabel("HDBSCAN topics (TF\u2013IDF)")
    ax[1].set_title("(b)  Topic count under 10$^{-6}$ perturbation", loc="left", fontsize=8)
    fig.tight_layout()
    for ext in ["pdf", "png"]:
        fig.savefig(PAPER / "figures" / f"public_preservation.{ext}", bbox_inches="tight", dpi=600)

    def g(enc, m):
        return r[(r.encoder == enc) & (r.method == m)]

    def tg(enc, m):
        return t[(t.encoder == enc) & (t.method == m)]

    vals = {}
    for key, m in [("Zero", "lambda=0"), ("Quarter", "lambda=0.25"), ("One", "lambda=1"), ("Four", "lambda=4"),
                   ("Label", "Label only"), ("Mask", "Masked"), ("Frozen", "Frozen")]:
        x, h = g("lexical", m), tg("lexical", m)
        vals |= {f"NP{key}Topics": f"{x.topics.mean():.1f}", f"NP{key}Unassigned": f"{x.outliers.mean():.3f}",
                 f"NP{key}CV": f"{x.c_v.mean():.3f}", f"NP{key}NPMI": f"{x.c_npmi.mean():.3f}",
                 f"NP{key}Diversity": f"{x.diversity.mean():.3f}", f"NP{key}CES": f"{x.abs_ces.mean():.3f}",
                 f"NP{key}Overlap": f"{x.knn_overlap.mean():.3f}", f"NP{key}Purity": f"{x.knn_corpus.mean():.3f}",
                 f"NP{key}PharmaTopics": f"{h.km30_pharma.mean():.1f}",
                 f"NP{key}NaturalTopics": f"{h.km30_natural.mean():.1f}",
                 f"NP{key}SharedTopics": f"{h.km30_shared.mean():.1f}",
                 f"NP{key}RangeMin": str(h.perturbed_min.min()), f"NP{key}RangeMax": str(h.perturbed_max.max()),
                 f"NP{key}CovP": f"{h.coverage_pharma.mean():.3f}", f"NP{key}CovN": f"{h.coverage_natural.mean():.3f}"}
    for key, m in [("Frozen", "Frozen"), ("Zero", "lambda=0"), ("Quarter", "lambda=0.25"), ("One", "lambda=1"),
                   ("Four", "lambda=4")]:
        x = g("pubmedbert", m)
        vals |= {f"PB{key}Topics": f"{x.topics.mean():.1f}", f"PB{key}Overlap": f"{x.knn_overlap.mean():.3f}"}
    for m, key in [("lambda=1", "One"), ("lambda=4", "Four"), ("Label only", "Label")]:
        for grp in ["Pharma", "Natural"]:
            x = b[(b.encoder == "lexical") & (b.method == m) & (b.group == grp)]
            vals[f"NP{key}Bridge{grp}"] = f"{x.delta.mean():+.3f}"
            vals[f"NP{key}BridgeNeg{grp}"] = str(int((x.delta < 0).sum()))
    one = tg("lexical", "lambda=1")
    ratio = one.coverage_pharma.mean() / one.coverage_natural.mean()
    vals["NPOneCoverageRatio"] = f"{ratio:.2f}"
    vals["NPOneCoverageShift"] = f"{(ratio - 1) / (ratio + 1):.2f}"
    lines = [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in vals.items()]
    (PAPER / "tables" / "public_preservation_values.tex").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(frame.to_string())
    print(pd.DataFrame(krows).to_string())
    print(pd.DataFrame(brows).to_string())


if __name__ == "__main__":
    main()
