import argparse
import importlib.metadata
import json
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml

from src.eval.metrics import agreement, bridge, mask, metrics, paired
from src.ingest.enrich import enrich, pmc
from src.ingest.load import load
from src.modeling.baselines import baseline
from src.modeling.biocontrasttm import ces, cluster, terms
from src.modeling.contrastive_head import train
from src.modeling.encoder import encode
from src.preprocess.discontinued_audit import audit
from src.preprocess.prepare import prepare, split
from src.scientometrics.report import report, tiers


def fixtures(x):
    rng = np.random.default_rng(42)
    x["MeSH_Disease_C_Codes"] = [["C_TEST", f"C{i}"] for i in x.Year]
    x["iCite_Provisional"] = x.Year >= 2025
    for k in ["RCR", "APT", "NIH_Percentile", "Human", "Animal", "MolCell"]:
        x["iCite_" + k] = rng.random(len(x))
    x["Is_Clinical_Trial"] = rng.random(len(x)) < 0.2
    return x


def workbook(d, x, words, folder):
    out = []
    for k, v in words.items():
        idx = np.where((d.topic == k) & (d.Split == "train"))[0]
        top = idx[np.argsort(np.linalg.norm(x[idx] - x[idx].mean(0), axis=1))[:5]]
        out.append(
            dict(
                topic_id=k,
                top_15_terms=", ".join(v),
                ces=d.ces.iloc[idx[0]],
                annotator_a="",
                annotator_b="",
                **{
                    f"example_{j}": d.Model_Text.iloc[i][:300]
                    for j, i in enumerate(top)
                },
            )
        )
    pd.DataFrame(out).to_csv(folder / "topic_labeling_sheet.csv", index=False)


def execute(args, out, cfg):
    smoke = args.smoke_test
    root = Path("tests/fixtures" if smoke else "data/raw")
    if not smoke:
        for db in ["scopus", "wos"]:
            for label in ["Pharma", "Natural", "Bridge"]:
                if not list((root / db).glob(label + "_*")):
                    sys.exit(
                        "Gate 1: missing "
                        + db
                        + "/"
                        + label
                        + "_* . See DATA_EXPORT_CHECKLIST.md"
                    )
    cuts = (
        root / "cuts.csv"
        if smoke
        else next(iter((root / "discontinued").glob("*.*")), None)
    )
    raw = audit(prepare(load(root)), cuts)
    data = split(fixtures(raw) if smoke else enrich(raw, root / "desc2026.xml"))
    data.to_parquet(
        out / "corpus.parquet" if smoke else "data/processed/corpus.parquet"
    )
    pd.crosstab(data.Corpus_Label, data.Source_DB).to_csv(out / "corpus.csv")
    cache = out if smoke else Path("data/processed")
    rows = []
    sensitivity = []
    for seed in cfg["seeds"]:
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        for variant, subset in [
            ("union", data),
            ("masked", data),
            ("both", data[data.Source_DB == "Both"]),
            ("cutoff", data[data.Scopus_Active_Status != "Discontinued_PostCutoff"]),
        ]:
            if variant == "cutoff" and not cuts:
                continue
            f = out / f"{seed}_{variant}"
            f.mkdir()
            d = subset.reset_index(drop=True).copy()
            text = (
                d.Model_Text.map(mask).values
                if variant == "masked"
                else d.Model_Text.values
            )
            tr = d.Split.eq("train").values
            te = d.Split.eq("test").values
            base = encode(text, cfg["encoder"], cache, smoke)
            z = train(base, d, cfg, seed, f)
            methods = ["BioContrastTM"]
            if variant == "union":
                methods += ["Domain", "LDA"]
                if not smoke:
                    methods.append("MiniLM")
                if args.ctm:
                    methods.append("CTM")
            for name in methods:
                x = z if name == "BioContrastTM" else base
                if name == "MiniLM":
                    x = encode(text, "sentence-transformers/all-MiniLM-L6-v2", cache)
                if name in ["LDA", "CTM"]:
                    y, space = baseline(name, text, x, tr, 6 if smoke else 50, seed)
                else:
                    y, space = cluster(x, tr, seed, small=smoke)
                words = terms(text[tr], y[tr])
                score = ces(y[tr], d.Corpus_Label[tr])
                d["topic"] = y
                d["ces"] = d.topic.map(score)
                coverage = (
                    d.assign(assigned=y >= 0)
                    .groupby(["Corpus_Label", "Split"])
                    .assigned.agg(["size", "sum", "mean"])
                )
                coverage.to_csv(f / (name + "_coverage.csv"))
                counts = pd.crosstab(d.topic[tr], d.Corpus_Label[tr]).drop(
                    index=-1, errors="ignore"
                )
                relative = counts.div(counts.sum())
                counts["conditional"] = (relative.Pharma - relative.Natural) / (
                    relative.Pharma + relative.Natural
                )
                counts["unconditional"] = counts.index.map(score)
                counts.to_csv(f / (name + "_exclusivity.csv"))
                result = dict(
                    seed=seed,
                    method=name,
                    variant=variant,
                    **metrics(space[te], y[te], words, text[te]),
                )
                result["abs_ces"] = d.ces[te].abs().mean()
                if variant == "union":
                    rows.append(result)
                else:
                    sensitivity.append(result)
                if name in ["Domain", "BioContrastTM"]:
                    np.save(f / (name + ".npy"), space[:, :2])
                if name != "BioContrastTM":
                    continue
                pd.DataFrame(bridge(d)).to_csv(f / "bridge.csv", index=False)
                pd.DataFrame(
                    [
                        dict(
                            threshold=t,
                            **pd.Series(tiers(d.ces[te], t)).value_counts().to_dict(),
                        )
                        for t in cfg["thresholds"]
                    ]
                ).to_csv(f / "thresholds.csv", index=False)
                report(d, f, args.codes)
                if variant == "union":
                    for k in cfg["k"]:
                        ky, _ = cluster(z, tr, seed, k)
                        sensitivity.append(
                            dict(
                                seed=seed,
                                variant="K" + str(k),
                                **metrics(
                                    z[te], ky[te], terms(text[tr], ky[tr]), text[te]
                                ),
                            )
                        )
                    if seed == 42:
                        workbook(d, z, words, out if smoke else Path("outputs"))
                        d[["Corpus_Label", "Split", "topic", "ces"]].to_csv(
                            out / "labels.csv", index=False
                        )
                        if not args.no_pmc:
                            oa = (
                                d.loc[tr, ["record_id", "Model_Text"]].copy()
                                if smoke
                                else pmc(d[d.Split == "train"])
                            )
                            idx = d.index[d.record_id.isin(oa.record_id)]
                            ox = encode(
                                oa.set_index("record_id").loc[
                                    d.record_id[idx], "Model_Text"
                                ],
                                cfg["encoder"],
                                cache,
                                smoke,
                            )
                            aa, _ = cluster(
                                base[idx], np.ones(len(idx), bool), seed, small=smoke
                            )
                            bb, _ = cluster(
                                ox, np.ones(len(idx), bool), seed, small=smoke
                            )
                            ari, jac = agreement(
                                aa,
                                bb,
                                terms(text[idx], aa),
                                terms(
                                    oa.set_index("record_id")
                                    .loc[d.record_id[idx], "Model_Text"]
                                    .values,
                                    bb,
                                ),
                            )
                            sensitivity.append(
                                {
                                    "seed": seed,
                                    "variant": "OA",
                                    "ari": ari,
                                    "jaccard": jac,
                                }
                            )
    results = pd.DataFrame(rows)
    results.to_csv(out / "metrics.csv", index=False)
    paired(results).to_csv(out / "paired.csv", index=False)
    pd.DataFrame(sensitivity).to_csv(out / "sensitivity.csv", index=False)
    from src.viz.render import render

    render(out, smoke)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--smoke-test", action="store_true")
    p.add_argument("--ctm", action="store_true")
    p.add_argument("--no-pmc", action="store_true")
    p.add_argument("--codes", nargs=3)
    args = p.parse_args()
    out = Path("outputs/runs") / (
        ("SYNTHETIC_" if args.smoke_test else "study_") + time.strftime("%Y%m%d_%H%M%S")
    )
    out.mkdir(parents=True)
    print(out, flush=True)
    cfg = yaml.safe_load(Path("configs/model.yaml").read_text())
    if args.smoke_test:
        cfg.update(seeds=[42], epochs=1, k=[6])
    meta = {
        "config": cfg,
        "args": vars(args),
        "git": subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            text=True,
            capture_output=True,
            check=False,
        ).stdout.strip()
        or "uncommitted",
        "versions": {
            d.name: d.version for d in importlib.metadata.distributions() if d.name
        },
        "rcr_note": "Check NIH April 2026 benchmark vintage before interpretation",
        "success": False,
    }
    start = time.time()
    try:
        execute(args, out, cfg)
        meta["success"] = True
    finally:
        meta["seconds"] = time.time() - start
        (out / "metadata.json").write_text(json.dumps(meta, indent=2))
