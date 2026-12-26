import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import normalize


def cluster(x, tr, seed, k=None, small=False):
    if k:
        model = KMeans(k, n_init=5, random_state=seed).fit(x[tr])
        return model.predict(x), x
    import hdbscan
    import umap

    reducer = umap.UMAP(
        n_components=5,
        n_neighbors=8 if small else 15,
        metric="cosine",
        random_state=seed,
        transform_seed=seed,
    )
    z = np.empty((len(x), 5), dtype="float32")
    z[tr] = reducer.fit_transform(x[tr])
    if (~tr).any():
        z[~tr] = reducer.transform(x[~tr])
    model = hdbscan.HDBSCAN(min_cluster_size=4 if small else 15, prediction_data=True)
    y = np.full(len(x), -1)
    y[tr] = model.fit_predict(z[tr])
    if (~tr).any() and max(y) >= 0:
        y[~tr] = hdbscan.approximate_predict(model, z[~tr])[0]
    return y, z


def terms(text, y):
    keys = sorted(set(y) - {-1})
    if not keys:
        return {}
    vec = CountVectorizer(stop_words="english", ngram_range=(1, 2), max_features=50000)
    from scipy.sparse import csr_matrix

    keep = y != -1
    docs = vec.fit_transform(text[keep])
    index = np.searchsorted(keys, y[keep])
    groups = csr_matrix(
        (np.ones(len(index)), (index, np.arange(len(index)))),
        shape=(len(keys), len(index)),
    )
    matrix = groups @ docs
    weight = np.log1p(matrix.sum() / len(keys) / np.asarray(matrix.sum(0)).ravel())
    score = normalize(matrix, norm="l1").multiply(weight).tocsr()
    words = vec.get_feature_names_out()
    return {
        int(k): words[row.indices[row.data.argsort()[::-1][:15]]].tolist()
        for k, row in zip(keys, score, strict=True)
    }


def ces(y, labels):
    p = [np.asarray(y)[np.asarray(labels) == a] for a in ["Pharma", "Natural"]]
    if not all(map(len, p)):
        raise ValueError("Empty group")
    return {
        int(t): float((a - b) / (a + b))
        for t in set(np.concatenate(p)) - {-1}
        for a, b in [[(g == t).mean() for g in p]]
    }
