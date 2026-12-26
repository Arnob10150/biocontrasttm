from pathlib import Path

import pandas as pd

from run import fixtures
from src.ingest.load import load
from src.preprocess.prepare import prepare, split
from src.scientometrics.report import report


def test_provisional_separation(tmp_path):
    df = fixtures(split(prepare(load(Path("tests/fixtures")))))
    df["topic"] = df.index % 3
    df["ces"] = df.topic.map({0: 1, 1: -1, 2: 0})
    df["iCite_RCR"] = df.iCite_Provisional.map({True: 12.0, False: 2.0})
    df.loc[df.Year == 2024, "iCite_Provisional"] = True
    report(df, tmp_path)
    impact = pd.read_csv(tmp_path / "impact.csv")
    rcr = impact[impact.measure == "iCite_RCR"]
    assert set(rcr.stage) == {"provisional"}
    assert set(rcr["mean"]) == {12}
    assert rcr.n.sum() == len(df[(df.Year >= 2025) & (df.Split != "bridge")])
    assert (tmp_path / "cases.csv").stat().st_size > 0


def test_real_data_gate(tmp_path, monkeypatch):
    from argparse import Namespace

    import pytest

    from run import execute

    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="Gate 1"):
        execute(Namespace(smoke_test=False), tmp_path, {})
