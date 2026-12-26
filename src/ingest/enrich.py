import hashlib
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

session = requests.Session()
session.mount(
    "https://",
    HTTPAdapter(
        max_retries=Retry(
            total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504]
        )
    ),
)


def fetch(url, **params):
    cache = (
        Path("data/interim")
        / hashlib.sha256(
            (url + str(params) + (str(date.today()) if "icite" in url else "")).encode()
        ).hexdigest()
    )
    if not cache.exists():
        if "eutils" in url:
            key = os.getenv("NCBI_API_KEY")
            time.sleep(0.12 if key else 0.36)
            if key:
                params["api_key"] = key
            if os.getenv("NCBI_EMAIL"):
                params["email"] = os.getenv("NCBI_EMAIL")
        r = session.get(url, params=params, timeout=60)
        r.raise_for_status()
        cache.write_bytes(r.content)
    return cache.read_bytes()


def mesh(path):
    out = {}
    for _, node in ET.iterparse(path):
        if node.tag == "DescriptorRecord":
            out[node.findtext("DescriptorUI")] = [
                s.text for s in node.findall(".//TreeNumber") if s.text.startswith("C")
            ]
            node.clear()
    return out


def pub(xml, tree):
    el = ET.fromstring(xml)
    for p in el.findall(".//PubmedArticle"):
        types = [t.text for t in p.findall(".//PublicationType")]
        desc = p.findall(".//MeshHeading/DescriptorName")
        yield {
            "PMID": p.findtext(".//PMID"),
            "MeSH_Descriptors": [d.text for d in desc],
            "MeSH_Disease_C_Codes": sorted(
                {k for d in desc for k in tree.get(d.get("UI"), [])}
            ),
            "Publication_Types": types,
            "Is_Clinical_Trial": bool(
                {"Clinical Trial", "Randomized Controlled Trial"} & set(types)
            ),
            "exclude": "Journal Article" not in types
            or bool(
                set(types)
                & {
                    "Retracted Publication",
                    "Preprint",
                    "Editorial",
                    "Letter",
                    "Comment",
                    "News",
                    "Published Erratum",
                }
            ),
        }


def icite(data, day):
    for a in data["data"]:
        yield dict(
            PMID=str(a["pmid"]),
            icite_snapshot_date=day,
            **{
                k: a.get(v)
                for k, v in zip(
                    [
                        "iCite_RCR",
                        "iCite_Provisional",
                        "iCite_Cited",
                        "iCite_NIH_Percentile",
                        "iCite_APT",
                        "iCite_Clinical",
                        "iCite_Clinical_PMIDs",
                        "iCite_Human",
                        "iCite_Animal",
                        "iCite_MolCell",
                    ],
                    [
                        "rcr",
                        "rcrIsProvisional",
                        "citedByPmidCount",
                        "nihRcrPercentile",
                        "apt",
                        "isClinicalArticle",
                        "citingClinicalPmids",
                        "human",
                        "animal",
                        "molCell",
                    ],
                    strict=True,
                )
            },
        )


def enrich(df, path):
    tree = mesh(path)
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    for i, r in df.loc[df.PMID.eq("") & df.DOI.ne("")].iterrows():
        ids = ET.fromstring(
            fetch(url + "esearch.fcgi", db="pubmed", term=r.DOI + "[doi]")
        ).findall("./IdList/Id")
        if len(ids) == 1:
            df.at[i, "PMID"] = ids[0].text
    ids = sorted(set(df.PMID) - {""})
    articles = []
    citations = []
    for j in range(0, len(ids), 200):
        batch = ",".join(ids[j : j + 200])
        articles.extend(
            pub(fetch(url + "efetch.fcgi", db="pubmed", id=batch, retmode="xml"), tree)
        )
        day = str(date.today())
        citations.extend(
            icite(
                json.loads(
                    fetch(
                        "https://icite.od.nih.gov/api/pubs", pmids=batch, legacy="false"
                    )
                ),
                day,
            )
        )
    if not articles or not citations:
        raise ValueError("No linked metadata")
    x = df.merge(pd.DataFrame(articles), how="left").merge(
        pd.DataFrame(citations), how="left"
    )
    x["MeSH_Disease_C_Codes"] = x.MeSH_Disease_C_Codes.map(
        lambda z: z if isinstance(z, list) else []
    )
    return x[x.exclude.ne(True)].copy()


def sections(xml):
    root = ET.fromstring(xml)
    return " ".join(
        " ".join(p.itertext())
        for s in root.findall("./body/sec")
        if re.search(
            "method|result",
            s.get("sec-type", "") + " " + str(s.findtext("title")),
            re.IGNORECASE,
        )
        for p in s.findall(".//p")
    )


def pmc(df):
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
    out = []
    for label, g in df[df.Split != "bridge"].groupby("Corpus_Label"):
        n = 0
        for r in g.sample(frac=1, random_state=42).itertuples():
            if not r.PMID:
                continue
            hits = json.loads(
                fetch(
                    url + "search",
                    query=f'EXT_ID:{r.PMID} AND SRC:MED AND OPEN_ACCESS:y AND PUB_TYPE:"Journal Article" NOT SRC:PPR',
                    format="json",
                )
            )["resultList"]["result"]
            if (
                not hits
                or hits[0].get("isOpenAccess") != "Y"
                or not re.fullmatch("PMC[0-9]+", hits[0].get("pmcid", ""))
            ):
                continue
            text = sections(fetch(url + hits[0]["pmcid"] + "/fullTextXML"))
            if len(text.split()) >= 50:
                out.append(
                    {
                        "record_id": r.record_id,
                        "Corpus_Label": label,
                        "Model_Text": text,
                    }
                )
                n += 1
            if n == 5000:
                break
    x = pd.DataFrame(out)
    if x.empty or x.Corpus_Label.nunique() != 2:
        raise ValueError("Insufficient OA coverage")
    x = x.groupby("Corpus_Label").head(x.Corpus_Label.value_counts().min())
    x.to_parquet("data/processed/pmc_oa_slice.parquet")
    return x
