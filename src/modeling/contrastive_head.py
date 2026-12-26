import random
from collections import defaultdict

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn.functional import normalize


def head(dims):
    a, b, c = dims
    return nn.Sequential(
        nn.Linear(a, b), nn.LayerNorm(b), nn.GELU(), nn.Dropout(0.1), nn.Linear(b, c)
    )


def batches(df, split, seed):
    if split not in ["train", "val"]:
        raise ValueError(split)
    rng = random.Random(seed)
    by = defaultdict(lambda: defaultdict(list))
    for i, r in df[df.Split == split].iterrows():
        if r.Corpus_Label == "Bridge":
            raise ValueError("Bridge leakage")
        for code in r.MeSH_Disease_C_Codes:
            by[code][r.Corpus_Label].append(i)
    all_batches = []
    for group in by.values():
        a, b = group["Pharma"], group["Natural"]
        if min(len(a), len(b)) < 2:
            continue
        rng.shuffle(a)
        rng.shuffle(b)
        if len(a) < len(b):
            a, b = b, a
        for i in range(0, len(a), 32):
            aa = a[i : i + 32]
            bb = rng.sample(b, min(32, len(b)))
            if len(aa) > 1:
                all_batches.append((aa + bb, len(aa)))
    rng.shuffle(all_batches)
    return all_batches


def loss(z, n, tau):
    scores = z @ z.T / tau
    diag = torch.eye(len(z), device=z.device, dtype=torch.bool)
    y = torch.arange(len(z), device=z.device) < n
    positive = (y[:, None] == y[None, :]) & ~diag
    return (
        scores.masked_fill(diag, -torch.inf).logsumexp(1)
        - (scores * positive).sum(1) / positive.sum(1)
    ).mean()


def neighbourhood(z, x, tau=0.1):
    """KL from frozen-space to projected-space in-batch neighbour distributions."""
    diag = torch.eye(len(z), device=z.device, dtype=torch.bool)
    p = (x @ x.T / tau).masked_fill(diag, -torch.inf).log_softmax(1).masked_fill(diag, 0)
    q = (z @ z.T / tau).masked_fill(diag, -torch.inf).log_softmax(1).masked_fill(diag, 0)
    return (p.exp().masked_fill(diag, 0) * (p - q)).sum(1).mean()


def train(x, df, cfg, seed, folder, *, match_training_disease=True, preserve=0.0):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    best = float("inf")
    history = []
    val = batches(df, "val", seed)
    if not val:
        raise ValueError("No eligible validation pairs")
    for tau in cfg["tau"]:
        torch.manual_seed(seed)
        net = head(cfg["dims"]).to(device)
        opt = torch.optim.AdamW(net.parameters(), lr=0.001)

        def project(idx, net=net):
            return normalize(
                net(torch.tensor(x[idx], device=device, dtype=torch.float32))
            )

        def objective(idx, n, t, net=net):
            z = project(idx, net)
            err = loss(z, n, t)
            if preserve:
                base = normalize(torch.tensor(x[idx], device=device, dtype=torch.float32))
                err = err + preserve * neighbourhood(z, base)
            return err

        for e in range(cfg["epochs"]):
            net.train()
            values = []
            training = batches(df, "train", seed + e)
            if not match_training_disease:
                training = randomize_training_pairs(training, df.Corpus_Label, seed + e)
            for idx, n in training:
                opt.zero_grad()
                err = objective(idx, n, tau)
                err.backward()
                opt.step()
                values.append(err.item())
            if not values:
                raise ValueError("No eligible training pairs")
            net.eval()
            with torch.no_grad():
                score = float(
                    np.mean([objective(i, n, 0.07).item() for i, n in val])
                )
            history.append([tau, e, np.mean(values), score])
            if score < best:
                best = score
                torch.save(net.state_dict(), folder / "head.pt")
    pd.DataFrame(history, columns=["tau", "epoch", "train", "validation"]).to_csv(
        folder / "curve.csv", index=False
    )
    net.load_state_dict(torch.load(folder / "head.pt", weights_only=True))
    with torch.no_grad():
        return np.vstack(
            [project(slice(i, i + 256)).cpu().numpy() for i in range(0, len(x), 256)]
        )


def randomize_training_pairs(training, labels, seed):
    """Keep eligible training participants and batch sizes, relax disease matching."""
    rng = random.Random(seed)
    pools = defaultdict(set)
    for idx, _ in training:
        for i in idx:
            pools[labels.iloc[i]].add(i)
    ordered = {label: sorted(pool) for label, pool in pools.items()}
    return [
        (
            rng.sample(ordered[labels.iloc[idx[0]]], n)
            + rng.sample(ordered[labels.iloc[idx[n]]], len(idx) - n),
            n,
        )
        for idx, n in training
    ]
