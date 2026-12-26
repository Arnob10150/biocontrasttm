# Corpus fields

Each row is a deduplicated article. record_id derives from DOI or title and year. DOI, PMID, UT, Journal, ISSN, EISSN, SourceID, Volume, Issue and Year describe the source. Source_DB takes Scopus_Only, WoS_Only or Both. Scopus_Active_Status records audit matches, with Unknown_Cutoff for ambiguous coverage.

Title and Abstract alone form Model_Text. Corpus_Label takes Pharma, Natural or Bridge. Split takes train, val, test or bridge. MeSH_Descriptors, MeSH_Disease_C_Codes and Publication_Types are lists. Is_Clinical_Trial is based on publication types. C1, RP, FX, Funding_Info, Affil_Country, Has_Funding and OA_Status retain metadata for evaluation. Has_Funding indicates a recorded field.

WoS_TC and Scopus_CitedBy remain separate. iCite_RCR, iCite_Provisional, iCite_Cited, iCite_NIH_Percentile, iCite_APT, iCite_Clinical, iCite_Clinical_PMIDs, iCite_Human, iCite_Animal, iCite_MolCell and icite_snapshot_date describe linkage. Missing values do not mean zero. Keep provisional observations separate.
