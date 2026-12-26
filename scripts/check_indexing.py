"""Second, independent indexing check: MEDLINE (Europe PMC subset IM) and DOAJ listing.

DOAJ list: https://doaj.org/csv, saved to data/raw/doaj/doaj_journals.csv (downloaded 2026-12-26).
"""

import glob
import json
from pathlib import Path

import pandas as pd

OUT = Path("outputs/public")


def norm(x):
    return x.strip().upper().replace("-", "") if isinstance(x, str) and x.strip() else None


def main():
    d = pd.read_csv("data/raw/doaj/doaj_journals.csv", dtype=str)
    doaj = {norm(x) for x in pd.concat([d["Journal ISSN (print version)"], d["Journal EISSN (online version)"]])} - {None}
    medline = {}
    for f in glob.glob("data/raw/public/*.json"):
        for r in json.load(open(f, encoding="utf8"))["records"]:
            subsets = (r.get("subsetList") or {}).get("subset", [])
            medline[str(r["pmid"])] = any(s.get("code") == "IM" for s in subsets)
    ids = pd.read_csv(OUT / "study_ids.csv", dtype={"PMID": str})[["PMID"]]
    s = ids.merge(pd.read_parquet(OUT / "sample.parquet", columns=["PMID", "Journal", "ISSN", "EISSN", "Corpus_Label"]),
                  on="PMID", validate="one_to_one")
    s["MEDLINE"] = s.PMID.map(medline)
    assert s.MEDLINE.notna().all()
    s["DOAJ"] = s.ISSN.map(norm).isin(doaj) | s.EISSN.map(norm).isin(doaj)
    s["Either"] = s.MEDLINE | s.DOAJ
    s.to_csv(OUT / "indexing.csv", index=False)
    rest = s[~s.Either]
    top = rest.Journal.value_counts()
    values = {
        "IndexN": len(s),
        "MedlineN": f"{s.MEDLINE.sum():,}",
        "DoajN": f"{s.DOAJ.sum():,}",
        "EitherN": f"{s.Either.sum():,}",
        "EitherPct": f"{100 * s.Either.mean():.1f}",
        "NeitherN": f"{len(rest):,}",
        "NeitherJournals": rest.Journal.nunique(),
        "TopNeitherN": top.iloc[0],
        "PharmaEither": f"{100 * s[s.Corpus_Label.eq('Pharma')].Either.mean():.1f}",
        "NaturalEither": f"{100 * s[s.Corpus_Label.eq('Natural')].Either.mean():.1f}",
        "BridgeEither": f"{100 * s[s.Corpus_Label.eq('Bridge')].Either.mean():.1f}",
    }
    assert top.index[0].startswith("Evidence-based complementary"), top.index[0]
    Path("nlp/tables/public_indexing_values.tex").write_text(
        "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in values.items()), encoding="utf8")
    print(values)


if __name__ == "__main__":
    main()
