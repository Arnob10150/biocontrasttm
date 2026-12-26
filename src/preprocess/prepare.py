import hashlib
import re
from collections import defaultdict

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process


def clean(s):
    return " ".join(
        re.sub(
            r"\b(?:background|objectives?|aims?|methods?|results?|conclusions?|purpose|discussion|introduction|materials and methods)\s*:",
            " ",
            s,
            flags=re.IGNORECASE,
        ).split()
    )


def prepare(rows):
    doc = []
    dois = {}
    titles = defaultdict(dict)
    for r in rows:
        t = clean(r["Title"])
        a = clean(r["Abstract"])
        if len(a.split()) < 50 or not t:
            continue
        d = re.sub(
            r"^(https?://(dx\.)?doi.org/|doi:)|\s+", "", r["DOI"].lower().strip()
        )
        k = re.sub(r"[\W_]+", "", t.lower())
        y = r["Year"]
        i = dois.get(d)
        if i is None:
            idx = titles[y]
            i = idx.get(k)
            if i is None and idx:
                hit = process.extractOne(
                    k, idx.keys(), scorer=fuzz.ratio, score_cutoff=95
                )
                if hit:
                    i = idx[hit[0]]
            if i is not None and d and doc[i]["DOI"] and d != doc[i]["DOI"]:
                i = None
        r.update(Title=t, Abstract=a, Model_Text=t + ". " + a, DOI=d)
        if i is None:
            i = len(doc)
            doc.append(r)
        else:
            z = doc[i]
            if z["Source_DB"] != r["Source_DB"]:
                z["Source_DB"] = "Both"
            if z["Corpus_Label"] != r["Corpus_Label"]:
                z["Corpus_Label"] = "Bridge"
            for key, v in r.items():
                if pd.isna(z[key]) or z[key] == "":
                    z[key] = v
        titles[y][k] = i
        if d:
            dois[d] = i
    for r in doc:
        r["record_id"] = hashlib.sha256(
            (r["DOI"] or str(r["Year"]) + r["Title"].lower()).encode()
        ).hexdigest()
        r["Has_Funding"] = bool(r["Funding_Info"] or r["FX"])
    if not doc:
        raise ValueError("No eligible records")
    return pd.DataFrame(doc)


def split(df, seed=42):
    rng = np.random.default_rng(seed)
    out = []
    for year, g in df.groupby("Year"):
        groups = [g[g.Corpus_Label == label] for label in ["Pharma", "Natural"]]
        n = min(3333, *map(len, groups))
        for x in groups:
            a = x.loc[rng.permutation(x.index)[:n]].copy()
            a["Split"] = (
                ["train"] * (round(0.8 * n))
                + ["val"] * (n - round(0.8 * n) - n // 10)
                + ["test"] * (n // 10)
            )
            out.append(a)
    b = df[df.Corpus_Label == "Bridge"]
    out.append(b.loc[rng.permutation(b.index)[:5000]].assign(Split="bridge"))
    return pd.concat(out, ignore_index=True)
