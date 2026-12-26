import concurrent.futures
import csv
import pathlib
import re
import time

import requests

P = pathlib.Path


def get(url, **args):
    for i in range(3):
        try:
            r = requests.get(url, params=args, timeout=20)
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if i == 2:
                raise
            time.sleep(2**i)


def check(pair):
    key, doi = pair
    row = [key, doi]
    try:
        c = get("https://api.crossref.org/works/" + doi)["message"]
        assert (
            c["type"] == "journal-article"
            and c["DOI"].lower() == doi
            and not c.get("update-to")
        )
        row.append("Crossref")
        e = get(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            query=f'DOI:"{doi}" AND OPEN_ACCESS:y AND SRC:MED NOT SRC:PPR',
            format="json",
        )["resultList"]["result"][0]
        assert (
            e["doi"].lower() == doi
            and "journal article" in e["pubType"]
            and not re.search(
                "editorial|preprint|retract|correction|letter|comment",
                e["pubType"],
                re.IGNORECASE,
            )
        )
        row.append("EPMC")
        a = get("https://api.openalex.org/works/https://doi.org/" + doi)
        assert (
            a["type"] == "article"
            and a["open_access"]["is_oa"]
            and a["primary_location"]["source"]["type"] == "journal"
            and not a["is_retracted"]
        )
        row.append("OpenAlex")
        clean = lambda t: (
            re.sub("<[^>]*>", "", t).replace("&", r"\&").replace("%", r"\%")
        )
        authors = " and ".join(
            clean(u["family"] + ", " + u.get("given", "")) for u in c["author"]
        )
        fields = {
            "author": authors,
            "title": "{" + clean(c["title"][0]) + "}",
            "journal": clean(c["container-title"][0]),
            "year": c["published"]["date-parts"][0][0],
            "volume": c.get("volume", ""),
            "pages": c.get("page", c.get("article-number", "")),
            "doi": doi,
        }
        return [
            key,
            doi,
            "PASS",
            fields["year"],
            e["pmid"],
        ], "@article{" + key + ",\n" + ",\n".join(
            k + "={" + str(v) + "}" for k, v in fields.items() if v
        ) + "\n}\n"
    except (
        AssertionError,
        LookupError,
        TypeError,
        ValueError,
        requests.RequestException,
    ) as err:
        print(key, row, str(err)[:150], type(err))
        return [key, doi, "FAILED after " + " ".join(row[2:]), "", ""], ""


if __name__ == "__main__":
    pairs = (
        re.findall(
            r"@article\{(\w+),[^@]*?doi=\{([^}]+)",
            P("paper/refs.bib").read_text(encoding="utf8"),
        )
        if P("paper/refs.bib").exists()
        else [s.split() for s in P("configs/references.txt").read_text().splitlines()]
    )
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        rows, bibs = zip(*pool.map(check, pairs))
    with open("outputs/bib_audit.csv", "w", newline="") as f:
        csv.writer(f).writerows([["key", "doi", "status", "year", "pmid"], *rows])
    P("outputs/candidates.bib").write_text("\n".join(bibs), encoding="utf8")
    assert all(bibs) and sum(2024 <= r[3] <= 2026 for r in rows) >= 0.7 * len(rows)
