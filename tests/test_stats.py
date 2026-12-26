import numpy as np
import pandas as pd

from src.eval.metrics import agreement, bridge, mask, paired
from src.scientometrics.report import longitudinal, tiers, venue


def test_mask():
    assert not mask("Herbal drugs pharmaceutical extracts").strip()


def test_venue():
    assert np.allclose(venue([4, 4]), [0.5, 0])
    assert np.allclose(venue([1, 3]), [0.625, 0.25])
    assert list(tiers(pd.Series([0.35, -0.35, 0, np.nan]))) == [
        "Pharma",
        "Natural",
        "Shared",
        "Unassigned",
    ]


def test_bridge():
    x = pd.DataFrame(
        {
            "Split": ["bridge", "test", "test"] * 10,
            "Corpus_Label": ["Bridge", "Pharma", "Natural"] * 10,
            "ces": [0, 0.7, -0.8] * 10,
        }
    )
    assert all(r["delta"] == -1 and r["p"] < 0.05 for r in bridge(x))


def test_alignment():
    assert agreement(
        [0, 1, 0], [1, 0, 1], {0: ["a"], 1: ["b"]}, {1: ["a"], 0: ["b"]}
    ) == (1, 1)


def test_trend():
    x = pd.DataFrame(
        [(2015 + i, int(j < i)) for i in range(10) for j in range(10)],
        columns=["Year", "topic"],
    )
    assert np.isclose(longitudinal(x)[1].iloc[1].slope, 0.1)


def test_paired():
    x = pd.DataFrame(
        [
            (i, m, i + j)
            for i in range(5)
            for j, m in enumerate(["BioContrastTM", "Domain"])
        ],
        columns=["seed", "method", "c_v"],
    )
    assert paired(x).holm.iloc[0] >= 0.0625
