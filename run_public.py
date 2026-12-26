"""Fit and evaluate the public BioContrastTM study."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from src.eval.metrics import bridge, mask, metrics, paired
from src.modeling.baselines import baseline
from src.modeling.biocontrasttm import ces, cluster, terms
from src.modeling.contrastive_head import batches, train
from src.modeling.encoder import encode

ROOT = Path("outputs/public")


def embed(text, train_mask, model_path, cache):
    if model_path is not None:
        return encode(text, model_path, cache)
    vectorizer = TfidfVectorizer(
        stop_words="english", min_df=3, sublinear_tf=True, max_features=30000
    )
    matrix = vectorizer.fit(text[train_mask]).transform(text)
    reducer = TruncatedSVD(n_components=128, random_state=42).fit(matrix[train_mask])
    return normalize(reducer.transform(matrix)).astype("float16")


def run(args):
    start = time.perf_counter()
    data = pd.read_parquet(ROOT / "sample.parquet")
    oa_path = ROOT / "openalex.parquet"
    if oa_path.exists():
        oa = pd.read_parquet(oa_path)
        excluded = oa.loc[oa.OpenAlex_Retracted.eq(True), "PMID"]
        data = data.loc[~data.PMID.isin(excluded)].reset_index(drop=True)
    output = ROOT / args.name
    output.mkdir(exist_ok=True)
    text = data.Model_Text.to_numpy()
    tr = data.Split.eq("train").to_numpy()
    te = data.Split.eq("test").to_numpy()
    cfg = yaml.safe_load(Path("configs/model.yaml").read_text())
    cfg["epochs"] = 4
    encoded = {
        variant: embed(t, tr, args.model, ROOT)
        for variant, t in [
            ("unmasked", text),
            ("masked", np.array([mask(s) for s in text])),
        ]
    }
    cfg["dims"] = [encoded["unmasked"].shape[1], 512, 128]
    print("Embedding complete", {k: v.shape for k, v in encoded.items()}, flush=True)
    rows = []
    all_assignments = []
    topic_rows = []
    br = []
    for seed in cfg["seeds"]:
        folder = output / str(seed)
        folder.mkdir(exist_ok=True)
        x = encoded["unmasked"]
        pm = None
        for name in [
            "Frozen",
            "LDA",
            "CTM",
            "BioContrastTM",
            "Masked",
            "K-means 30",
            "K-means 50",
            "K-means 75",
        ]:
            print(seed, name, flush=True)
            here = folder / name.replace(" ", "_")
            here.mkdir(exist_ok=True)
            if name in ["LDA", "CTM"]:
                y, coords = baseline(name, text, x, tr, 30, seed)
            elif name.startswith("K-means"):
                assert pm is not None
                y, coords = cluster(pm, tr, seed, k=int(name.split()[-1]))
            elif name == "Frozen":
                y, coords = cluster(x, tr, seed)
            else:
                z = train(
                    encoded["masked"] if name == "Masked" else x, data, cfg, seed, here
                )
                if name == "BioContrastTM":
                    pm = z
                y, coords = cluster(z, tr, seed)
            used = np.array([mask(s) for s in text]) if name == "Masked" else text
            words = terms(used[tr], y[tr])
            scores = ces(y[tr], data.Corpus_Label[tr])
            assigned = data[["PMID", "Year", "Corpus_Label", "Split"]].assign(
                topic=y,
                method=name,
                seed=seed,
                x=coords[:, 0],
                y=coords[:, 1],
            )
            assigned["ces"] = assigned.topic.map(scores)
            result = metrics(coords[te], y[te], words, used[te])
            result["abs_ces"] = assigned.loc[te, "ces"].abs().mean()
            rows.append({"seed": seed, "method": name, **result})
            all_assignments.append(assigned)
            br.extend({"seed": seed, "method": name, **row} for row in bridge(assigned))
            for k, w in words.items():
                counts = assigned.loc[tr & (y == k), "Corpus_Label"].value_counts()
                topic_rows.append(
                    {
                        "seed": seed,
                        "method": name,
                        "topic": k,
                        "pharma": counts.get("Pharma", 0),
                        "natural": counts.get("Natural", 0),
                        "ces": scores[k],
                        "terms": " / ".join(w),
                    }
                )
        pd.DataFrame(rows).to_csv(output / "metrics.csv", index=False)
        pd.DataFrame(br).to_csv(output / "bridge.csv", index=False)
        pd.DataFrame(topic_rows).to_csv(output / "topics.csv", index=False)
        pd.concat(all_assignments, ignore_index=True).to_csv(
            output / "assignments.csv", index=False
        )
    paired(
        pd.DataFrame(rows).query("method in ['BioContrastTM','Frozen','LDA','CTM']")
    ).to_csv(output / "paired.csv", index=False)
    (output / "run.json").write_text(
        json.dumps(
            {
                "encoder": args.model or "TF-IDF with train-only truncated SVD",
                "config": cfg,
                "seconds": time.perf_counter() - start,
                "n": len(data),
                "val_pairs": len(batches(data, "val", 42)),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model")
    parser.add_argument("--name", default="study")
    run(parser.parse_args())
