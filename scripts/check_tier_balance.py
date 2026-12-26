"""Assignment-rule stability and per-corpus tier balance from saved projection checkpoints."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.nn.functional import normalize

from run_public import embed
from src.eval.metrics import mask
from src.modeling.biocontrasttm import ces, cluster
from src.modeling.contrastive_head import head

ROOT = Path("outputs/public")
OUT = ROOT / "preservation"
ENCODERS = {"lexical": None, "pubmedbert": "data/interim/pubmedbert"}
EPS = 1e-6  # well below float16 storage precision of the fixed vectors
DRAWS = 2
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def project(folder, x):
    net = head([x.shape[1], 512, 128]).to(DEVICE)
    net.load_state_dict(torch.load(folder / "head.pt", map_location=DEVICE, weights_only=True))
    net.eval()
    with torch.no_grad():
        return np.vstack([
            normalize(net(torch.tensor(x[i : i + 256], device=DEVICE))).cpu().numpy()
            for i in range(0, len(x), 256)
        ])


def tiers(y, labels, tr):
    e = np.array(list(ces(y[tr], labels[tr]).values()))
    return int((e >= 0.35).sum()), int((e <= -0.35).sum()), int((np.abs(e) < 0.35).sum())


def describe(z, data, tr, seed):
    labels = data.Corpus_Label
    y, _ = cluster(z, tr, seed)
    p, n, s = tiers(y, labels, tr)
    row = {"topics": p + n + s, "pharma_topics": p, "natural_topics": n, "shared_topics": s}
    for g in ["Pharma", "Natural"]:
        row[f"coverage_{g.lower()}"] = float((y[tr] >= 0)[labels[tr].eq(g).to_numpy()].mean())
    counts = [row["topics"]]
    for draw in range(DRAWS):
        noise = np.random.default_rng(draw).standard_normal(z.shape).astype("float32")
        counts.append(len(set(cluster(z + EPS * noise, tr, seed)[0][tr]) - {-1}))
    row |= {"perturbed_min": min(counts), "perturbed_max": max(counts)}
    k, _ = cluster(z, tr, seed, k=30)
    row["km30_pharma"], row["km30_natural"], row["km30_shared"] = tiers(k, labels, tr)
    return row


if __name__ == "__main__":
    data = pd.read_parquet(ROOT / "sample.parquet")
    oa = pd.read_parquet(ROOT / "openalex.parquet")
    data = data[~data.PMID.isin(oa.loc[oa.OpenAlex_Retracted.eq(True), "PMID"])].reset_index(drop=True)
    text = data.Model_Text.to_numpy()
    tr = data.Split.eq("train").to_numpy()
    rows = []
    for encoder, path in ENCODERS.items():
        cfg = json.loads((ROOT / encoder / "run.json").read_text())["config"]
        bases = {"unmasked": embed(text, tr, path, ROOT).astype("float32")}
        if encoder == "lexical":
            bases["masked"] = embed(np.array([mask(s) for s in text]), tr, path, ROOT).astype("float32")
        for seed in cfg["seeds"]:
            rows.append({"encoder": encoder, "seed": seed, "method": "Frozen",
                         **describe(bases["unmasked"], data, tr, seed)})
            for folder in sorted((OUT / encoder / str(seed)).iterdir()):
                if not (folder / "head.pt").exists():
                    continue
                z = project(folder, bases["masked" if folder.name == "Masked" else "unmasked"])
                method = folder.name.replace("lambda_", "lambda=").replace("_", " ")
                rows.append({"encoder": encoder, "seed": seed, "method": method, **describe(z, data, tr, seed)})
                print(rows[-1], flush=True)
            pd.DataFrame(rows).to_csv(OUT / "tiers.csv", index=False)
