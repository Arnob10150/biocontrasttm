"""Compare disease-matched training with equally sized corpus-label-only batches."""

import json
from pathlib import Path

import pandas as pd

from run_public import embed
from src.eval.metrics import bridge, metrics
from src.modeling.biocontrasttm import ces, cluster, terms
from src.modeling.contrastive_head import train

ROOT = Path("outputs/public")
RUN = ROOT / "lexical"


if __name__ == "__main__":
    d = pd.read_parquet(ROOT / "sample.parquet")
    oa = pd.read_parquet(ROOT / "openalex.parquet")
    d = d[~d.PMID.isin(oa.loc[oa.OpenAlex_Retracted.eq(True), "PMID"])].reset_index(
        drop=True
    )
    text = d.Model_Text.to_numpy()
    tr = d.Split.eq("train").to_numpy()
    te = d.Split.eq("test").to_numpy()
    base = embed(text, tr, None, ROOT)
    config = json.loads((RUN / "run.json").read_text())["config"]
    rows = []
    contrasts = []
    for seed in config["seeds"]:
        here = RUN / str(seed) / "CorpusLabelOnly"
        here.mkdir(exist_ok=True)
        z = train(base, d, config, seed, here, match_training_disease=False)
        y, coords = cluster(z, tr, seed)
        scores = ces(y[tr], d.Corpus_Label[tr])
        x = d[["Split", "Corpus_Label"]].assign(ces=pd.Series(y).map(scores))
        result = metrics(coords[te], y[te], terms(text[tr], y[tr]), text[te])
        rows.append(
            {
                "seed": seed,
                "method": "Corpus label only",
                "abs_ces": x.ces[te].abs().mean(),
                **result,
            }
        )
        contrasts.extend({"seed": seed, **row} for row in bridge(x))
        print(seed, flush=True)
    result = pd.DataFrame(rows)
    result.to_csv(RUN / "matching_ablation.csv", index=False)
    pd.DataFrame(contrasts).to_csv(RUN / "matching_ablation_bridge.csv", index=False)
    original = (
        pd.read_csv(RUN / "metrics.csv")
        .query("method == 'BioContrastTM'")
        .assign(method="Disease matched")
    )
    keys = ["topics", "c_v", "c_npmi", "diversity", "outliers", "abs_ces"]
    summary = (
        pd.concat([original, result], ignore_index=True).groupby("method")[keys].mean()
    )
    summary.index.name = None
    summary.columns = ["Topics", "C_v", "NPMI", "Diversity", "Unassigned", "|CES|"]
    (Path("paper/tables") / "public_matching_ablation.tex").write_text(
        summary.to_latex(escape=True, float_format="%.3f"), encoding="utf8"
    )
    print(summary.to_string())
