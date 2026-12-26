import concurrent.futures

import requests

queries = [
    "TITLE_ABS:BERTopic AND TITLE_ABS:bibliometric",
    'TITLE:"topic modeling" AND ABSTRACT:biomedical',
    'TITLE:"natural products" AND TITLE:"drug discovery"',
    'TITLE:"traditional medicine" AND TITLE:bibliometric',
    'TITLE:"Web of Science" AND TITLE:Scopus',
    'TITLE:"citation" AND TITLE:"funding"',
    'TITLE:"MeSH" AND ABSTRACT:indexing',
    'TITLE:"relative citation ratio"',
    'TITLE:"clinical translation" AND ABSTRACT:prediction',
    'TITLE:"topic modeling" AND ABSTRACT:coherence',
    'TITLE:"triangle of biomedicine"',
    'TITLE:"relative citation ratio" AND AUTH:Hutchins',
    'TITLE:"machine learning" AND AUTH:Hutchins AND ABSTRACT:translation',
]


def search(pair):
    i, q = pair
    q = (
        "("
        + q
        + ') AND OPEN_ACCESS:y AND SRC:MED AND PUB_TYPE:"Journal Article" NOT SRC:PPR'
        + (" AND PUB_YEAR:[2024 TO 2026]" if i < 10 else "")
    )
    r = requests.get(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
        params={"query": q, "format": "json", "pageSize": 6},
        timeout=40,
    )
    for a in r.json()["resultList"]["result"]:
        print(i, a["pubYear"], a.get("doi"), a["title"][:105])


with concurrent.futures.ThreadPoolExecutor(4) as pool:
    list(pool.map(search, enumerate(queries)))
