import pandas as pd

from src.modeling.contrastive_head import randomize_training_pairs


def test_randomized_pairs_preserve_corpus_sizes_and_training_pools():
    labels = pd.Series(["Pharma"] * 4 + ["Natural"] * 4 + ["Bridge"])
    matched = [([0, 1, 4, 5, 6], 2), ([6, 7, 2, 3, 1], 2)]
    randomized = randomize_training_pairs(matched, labels, seed=42)
    assert randomized == randomize_training_pairs(matched, labels, seed=42)
    for (before, n), (after, n_after) in zip(matched, randomized, strict=True):
        assert n_after == n
        assert labels.iloc[after].tolist() == labels.iloc[before].tolist()
        assert len(after) == len(set(after))
        assert max(after) < 8
