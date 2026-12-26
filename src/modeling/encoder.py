import hashlib

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer


def encode(texts, name, folder, smoke=False):
    texts = list(texts)
    key = hashlib.sha256((name + str(smoke)).encode())
    for t in texts:
        key.update(t.encode() + b"\0")
    path = folder / (key.hexdigest() + ".npy")
    if path.exists():
        return np.load(path, mmap_mode="r")
    if smoke:
        model = HashingVectorizer(n_features=768)
        size = 768
    else:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(name)
        size = model.get_sentence_embedding_dimension()
    tmp = path.with_suffix(".tmp")
    x = np.lib.format.open_memmap(
        tmp, mode="w+", dtype="float16", shape=(len(texts), size)
    )
    for i in range(0, len(x), 64):
        batch = texts[i : i + 64]
        x[i : i + 64] = (
            model.transform(batch).toarray()
            if smoke
            else model.encode(batch, batch_size=16, normalize_embeddings=True)
        )
    x.flush()
    del x
    tmp.replace(path)
    return np.load(path, mmap_mode="r")
