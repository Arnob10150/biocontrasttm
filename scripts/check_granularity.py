"""Compare the frozen and projected representations at matched topic counts."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.nn.functional import normalize

from run_public import embed
from src.eval.metrics import metrics
from src.modeling.biocontrasttm import ces, cluster, terms
from src.modeling.contrastive_head import head

ROOT = Path("outputs/public")
RUN = ROOT / "lexical"


def run():
    sample = pd.read_parquet(ROOT / "sample.parquet")
    sources = pd.read_parquet(ROOT / "openalex.parquet")
    removed = sources.loc[sources.OpenAlex_Retracted.eq(True), "PMID"]
    data = sample.loc[~sample.PMID.isin(removed)].reset_index(drop=True)
    text = data.Model_Text.to_numpy()
    tr = data.Split.eq("train").to_numpy()
    te = data.Split.eq("test").to_numpy()
    base = embed(text, tr, None, ROOT).astype("float32")
    rows = []
    for seed in [42, 101, 202, 303, 404]:
        model = head([base.shape[1], 512, 128])
        model.load_state_dict(
            torch.load(
                RUN / str(seed) / "BioContrastTM" / "head.pt",
                map_location="cpu",
                weights_only=True,
            )
        )
        model.eval()
        with torch.no_grad():
            z = normalize(model(torch.from_numpy(base))).numpy()
        for n in [30, 50, 75]:
            for name, representation in [("Frozen", base), ("Projected", z)]:
                assignment, space = cluster(representation, tr, seed, k=n)
                vocab = terms(text[tr], assignment[tr])
                score = ces(assignment[tr], data.Corpus_Label[tr])
                quality = metrics(space[te], assignment[te], vocab, text[te])
                abs_ces = np.mean([abs(score[t]) for t in assignment[te]])
                rows.append(
                    {
                        "seed": seed,
                        "K": n,
                        "representation": name,
                        "abs_ces": abs_ces,
                        **quality,
                    }
                )
        print(seed, flush=True)
    result = pd.DataFrame(rows)
    result.to_csv(RUN / "matched_granularity.csv", index=False)
    assert len(result) == 30 and result.outliers.eq(0).all()
    return result


def write_table(result):
    summary = result.groupby(["K", "representation"])[
        ["c_v", "c_npmi", "diversity", "abs_ces"]
    ].mean()
    print(summary.to_string())
    (Path("paper/tables") / "public_granularity.tex").write_text(
        summary.reset_index()
        .rename(
            columns={
                "K": "Topics",
                "representation": "Representation",
                "c_v": "C_v",
                "c_npmi": "NPMI",
                "diversity": "Diversity",
                "abs_ces": "|CES|",
            }
        )
        .to_latex(index=False, escape=True, float_format="%.3f"),
        encoding="utf8",
    )


if __name__ == "__main__":
    write_table(
        pd.read_csv(RUN / "matched_granularity.csv")
        if "--render-only" in sys.argv
        else run()
    )
