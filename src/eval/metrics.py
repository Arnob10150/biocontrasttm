import functools
import operator
import re
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from gensim.corpora import Dictionary
from gensim.models import CoherenceModel
from scipy.stats import mannwhitneyu, wilcoxon
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from statsmodels.stats.multitest import multipletests


@functools.cache
def mask_pattern():
    return re.compile(
        yaml.safe_load(Path("configs/lexical_mask.yaml").read_text())["pattern"],
        re.IGNORECASE,
    )


def mask(text):
    return mask_pattern().sub(" ", text)


def metrics(x, y, words, text):
    kept = y != -1
    result = {"outliers": 1 - kept.mean(), "topics": len(words)}
    if 1 < len(set(y[kept])) < sum(kept):
        result.update(
            silhouette=silhouette_score(
                x[kept], y[kept], sample_size=3000, random_state=42
            ),
            db=davies_bouldin_score(x[kept], y[kept]),
        )
    if words:
        terms = functools.reduce(operator.iadd, words.values(), [])
        result["diversity"] = len(set(terms)) / len(terms)
        tokenize = CountVectorizer(
            ngram_range=(1, 2), stop_words="english"
        ).build_analyzer()
        vocab = set(terms)
        docs = [[w if w in vocab else "__other__" for w in tokenize(t)] for t in text]
        dictionary = Dictionary(docs)
        topics = [
            [w for w in topic if w in dictionary.token2id] for topic in words.values()
        ]
        topics = [t for t in topics if len(t) > 1]
        if topics:
            for key in ["c_v", "c_npmi"]:
                result[key] = CoherenceModel(
                    topics=topics,
                    texts=docs,
                    dictionary=dictionary,
                    coherence=key,
                    processes=1,
                ).get_coherence()
    return result


def bridge(df):
    groups = df[df.Split.isin(["test", "bridge"])].groupby("Corpus_Label").ces
    a = groups.get_group("Bridge").dropna().abs()
    out = []
    for name in ["Pharma", "Natural"]:
        b = groups.get_group(name).dropna().abs()
        if len(a) * len(b):
            u, p = mannwhitneyu(a, b, alternative="less")
            out.append(
                {
                    "group": name,
                    "bridge_mean": a.mean(),
                    "pure_mean": b.mean(),
                    "delta": 2 * u / (len(a) * len(b)) - 1,
                    "p": p,
                }
            )
    return out


def paired(df):
    rows = []
    for key in ["c_v", "c_npmi", "diversity", "silhouette", "db", "outliers"]:
        if key not in df:
            continue
        pivot = df.pivot(index="seed", columns="method", values=key)
        for method in pivot.columns.drop("BioContrastTM"):
            delta = (pivot.BioContrastTM - pivot[method]).dropna()
            if len(delta):
                rows.append(
                    {
                        "metric": key,
                        "method": method,
                        "n": len(delta),
                        "mean_difference": delta.mean(),
                        "sd_difference": delta.std(),
                        "p": wilcoxon(delta).pvalue if delta.ne(0).any() else 1.0,
                    }
                )
    out = pd.DataFrame(rows)
    if rows:
        out["holm"] = multipletests(out.p, method="holm")[1]
    return out


def agreement(a, b, terms_a, terms_b):
    from scipy.optimize import linear_sum_assignment

    score = np.array(
        [
            [len(set(x) & set(y)) / len(set(x) | set(y)) for y in terms_b.values()]
            for x in terms_a.values()
        ]
    )
    return adjusted_rand_score(a, b), score[linear_sum_assignment(-score)].sum() / max(
        score.shape
    ) if score.size else np.nan
