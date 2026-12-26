"""Neighbourhood-preserving projection: lambda sweep, CAP controls and encoder replication."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors

from run_public import embed
from src.eval.metrics import bridge, mask, metrics
from src.modeling.biocontrasttm import ces, cluster, terms
from src.modeling.contrastive_head import train

ROOT = Path("outputs/public")
OUT = ROOT / "preservation"
PRIMARY = 1.0  # fixed before any preservation run was evaluated
ENCODERS = {"lexical": None, "pubmedbert": "data/interim/pubmedbert"}


def structure(x, z, tr, te, labels, k=10):
    fx = NearestNeighbors(n_neighbors=k).fit(x[tr]).kneighbors(x[te], return_distance=False)
    fz = NearestNeighbors(n_neighbors=k).fit(z[tr]).kneighbors(z[te], return_distance=False)
    overlap = np.mean([len(set(a) & set(b)) / k for a, b in zip(fx, fz, strict=True)])
    return {"knn_overlap": overlap, "knn_corpus": (labels[tr][fz] == labels[te][:, None]).mean()}


def evaluate(z, x, used, data, tr, te, seed, k=None):
    y, coords = cluster(z, tr, seed, k=k)
    words = terms(used[tr], y[tr])
    scores = ces(y[tr], data.Corpus_Label[tr])
    frame = data[["PMID", "Split", "Corpus_Label"]].assign(topic=y, ces=pd.Series(y).map(scores))
    result = metrics(coords[te], y[te], words, used[te])
    result["abs_ces"] = frame.ces[te].abs().mean()
    result.update(structure(x, z, tr, te, data.Corpus_Label.to_numpy()))
    return result, frame, words, scores


def run(extra=False):
    data = pd.read_parquet(ROOT / "sample.parquet")
    oa = pd.read_parquet(ROOT / "openalex.parquet")
    data = data[~data.PMID.isin(oa.loc[oa.OpenAlex_Retracted.eq(True), "PMID"])].reset_index(drop=True)
    text = data.Model_Text.to_numpy()
    masked = np.array([mask(s) for s in text])
    tr = data.Split.eq("train").to_numpy()
    te = data.Split.eq("test").to_numpy()
    rows, contrasts, topics, assignments = [], [], [], []
    suffix = "_extra" if extra else ""
    for encoder, path in ({"pubmedbert": ENCODERS["pubmedbert"]} if extra else ENCODERS).items():
        cfg = json.loads((ROOT / encoder / "run.json").read_text())["config"]
        x = embed(text, tr, path, ROOT).astype("float32")
        runs = [] if extra else [("Frozen", 0.0, True, None, x, text)]
        lambdas = [0.25, 4.0] if extra else [0.0, 0.25, PRIMARY, 4.0] if encoder == "lexical" else [0.0, PRIMARY]
        runs += [(f"lambda={v:g}", v, True, None, x, text) for v in lambdas]
        if encoder == "lexical":
            xm = embed(masked, tr, path, ROOT).astype("float32")
            runs += [
                ("Label only", PRIMARY, False, None, x, text),
                ("Masked", PRIMARY, True, None, xm, masked),
            ]
        for seed in cfg["seeds"]:
            cache = {}
            for name, value, matched, _, base, used in runs:
                print(encoder, seed, name, flush=True)
                here = OUT / encoder / str(seed) / name.replace("=", "_").replace(" ", "_")
                here.mkdir(parents=True, exist_ok=True)
                z = base if name == "Frozen" else train(
                    base, data, cfg, seed, here, match_training_disease=matched, preserve=value
                )
                cache[name] = z
                ks = [None] + ([30, 50, 75] if name in ["Frozen", f"lambda={PRIMARY:g}"] and encoder == "lexical" else [])
                for k in ks:
                    result, frame, words, scores = evaluate(z, base, used, data, tr, te, seed, k)
                    method = name if k is None else f"{name} K={k}"
                    rows.append({"encoder": encoder, "seed": seed, "method": method, "lambda": value, **result})
                    if k is None:
                        contrasts.extend(
                            {"encoder": encoder, "seed": seed, "method": method, **r} for r in bridge(frame)
                        )
                        if seed == 42:
                            assignments.append(frame.assign(encoder=encoder, method=method))
                            for t, w in words.items():
                                c = frame.loc[tr & (frame.topic == t), "Corpus_Label"].value_counts()
                                topics.append({
                                    "encoder": encoder, "method": method, "topic": t,
                                    "pharma": c.get("Pharma", 0), "natural": c.get("Natural", 0),
                                    "ces": scores[t], "terms": " / ".join(w),
                                })
            pd.DataFrame(rows).to_csv(OUT / f"results{suffix}.csv", index=False)
    pd.DataFrame(contrasts).to_csv(OUT / f"bridge{suffix}.csv", index=False)
    pd.DataFrame(topics).to_csv(OUT / f"topics{suffix}.csv", index=False)
    pd.concat(assignments).to_csv(OUT / f"assignments{suffix}.csv", index=False)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    run(extra="--extra" in sys.argv)
