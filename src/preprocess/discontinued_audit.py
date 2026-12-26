import re

import pandas as pd


def read_cutoffs(path):
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, dtype=str)
    with pd.ExcelFile(path) as workbook:
        sheet = next(
            (
                name
                for name in workbook.sheet_names
                if name.startswith("Discontinued Titles")
            ),
            None,
        )
        if sheet is None:
            return workbook.parse(0, dtype=str)
        records = workbook.parse(sheet, header=1, dtype=str)
    return records.loc[
        records["Indexation Change"].str.strip().eq("Discontinuation")
    ].rename(
        columns={
            "Sourcerecord ID": "SourceID",
            "Year": "FinalYear",
            "Volume": "FinalVolume",
            "Issue": "FinalIssue",
        }
    )


def keys(r):
    for k in ["SourceID", "ISSN", "EISSN"]:
        for v in re.findall(
            r"\d{4}-?\d{3}[\dXx]" if k != "SourceID" else r"\d+", str(r.get(k, ""))
        ):
            yield ("id" if k == "SourceID" else "issn", v.replace("-", "").upper())


def audit(df, path=None):
    index = {}
    if path:
        data = (
            read_cutoffs(path)
            .fillna("")
            .rename(
                columns={
                    "E-ISSN": "EISSN",
                    "Scopus Source ID": "SourceID",
                    "Final Year": "FinalYear",
                    "Final Volume": "FinalVolume",
                    "Final Issue": "FinalIssue",
                }
            )
        )
        if not {"FinalYear", "FinalVolume", "FinalIssue"} <= set(data):
            raise ValueError("Map coverage columns per checklist")
        for r in data.to_dict("records"):
            for k in keys(r):
                index[k] = r

    def flag(r):
        x = next((index[k] for k in keys(r) if k in index), None)
        if x is None:
            return "Not_In_List"
        if x.get("Status") == "Active":
            return "Active"
        for field in ["Year", "Volume", "Issue"]:
            a, b = str(r[field]), str(x["Final" + field])
            if not a.isdigit() or not b.isdigit():
                return "Unknown_Cutoff"
            if int(a) != int(b):
                return (
                    "Discontinued_" + ("Post" if int(a) > int(b) else "Pre") + "Cutoff"
                )
        return "Discontinued_PreCutoff"

    return df.assign(Scopus_Active_Status=df.apply(flag, axis=1))
