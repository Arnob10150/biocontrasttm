# BioContrastTM institutional export checklist

Work in F:\Scientometrics\biocontrasttm. Run all three searches in each database on the same date. Record extraction date, database editions, filters, total hits, each exported range, and any zero-hit searches in a local data/raw/search-log.md. Do not send passwords or API keys.

1. Open [the query file](configs/queries.yaml). Under Pharma, Natural and Bridge, copy the corresponding database value without its JSON escaping. In PowerShell the following prints all six expressions as plain text.
   
       $queries = Get-Content -Raw configs/queries.yaml | ConvertFrom-Json
       foreach ($label in 'Pharma','Natural','Bridge') { $label; $queries.$label.Scopus; $queries.$label.WoS }

2. In Scopus use Advanced document search. Run each Scopus expression separately. Check English, journal, article, 2015 through 2026 inclusive. Exclude preprint sources. Keep subscription and open-access records in the metadata export. Export CSV in non-overlapping batches of up to 2,000 records or up to 20,000 if supported. Include citation information, bibliographical information, abstract, funding details, affiliations and access status. Keep original English headers, especially Title, Abstract, Year, Document Type, Language of Original Document, Source title, DOI, PubMed ID, ISSN, EISSN, Source ID, Volume, Issue, Cited by, Funding Details, Affiliations and Open Access where offered.

3. In Web of Science select Core Collection, SCIE and SSCI only. Exclude the Preprint Citation Index. In Advanced Search run each WoS expression separately. Check English, Article and publication years 2015 through 2026. Export Full Record as UTF-8 tab-delimited or tagged plain text in batches of 1,000 or the interface maximum. Retain UT DI TI AB PY SO FU FX TC OA C1 RP DT LA PM SN EI VL IS and WE where available.

4. Save the batches with these case-sensitive prefixes. Use year and batch suffixes to prevent overwrites. Keep header rows in every batch. A zero-hit search needs a header-only export and a note in the log. Never put tests/fixtures files here.

| Search | Scopus CSV | Web of Science TXT |
|---|---|---|
| Pharma | data/raw/scopus/Pharma_2015_001.csv | data/raw/wos/Pharma_2015_001.txt |
| Natural | data/raw/scopus/Natural_2015_001.csv | data/raw/wos/Natural_2015_001.txt |
| Bridge | data/raw/scopus/Bridge_2015_001.csv | data/raw/wos/Bridge_2015_001.txt |

5. Check that abstracts, language, document type and year are present. Keep raw addresses. If a validated country is available provide a Country column using one consistent definition. Otherwise the importer matches the last component of the first listed address to English country names and selected aliases. Inspect unmapped addresses and harmonize country definitions. Blank access fields remain unknown. Supply explicit Closed or No where the source establishes closed status.

6. The official November 2026 Elsevier workbook is already in data/raw/discontinued/. The audit reads its Discontinued Titles tab and uses rows marked Discontinuation. If replacing the workbook, keep one version in the directory to make the analysis reproducible. A manually normalized CSV or XLSX is also supported with ISSN, E-ISSN, Scopus Source ID, Final Year, Final Volume, Final Issue and optional Status as headers. Keep identifiers as text. Review uncertain cutoffs. [Elsevier Scopus content and source list](https://www.elsevier.com/en-au/products/scopus/content)

7. The public descriptor file belongs at data/raw/desc2026.xml. Source [NLM 2026 XML archive](https://nlmpubs.nlm.nih.gov/projects/mesh/2026/xmlmesh/). If missing, run the download script in the runbook. No institutional full text is required. Public services receive bibliographic identifiers only for linkage.

8. Reconcile batch totals against the search log before fitting. Inspect unmatched and conflicting records and confirm the last included year is labelled partial. Follow [RUNBOOK.md](RUNBOOK.md).
