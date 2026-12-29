# Evidence ledger

Each ID identifies one selected aggregate extract, version 1.0. Source URL, cohort, locator, time and rights category travel with each record. Never pool rows. AE means adverse event and TEAE means treatment-emergent adverse event. The extracts are incomplete and cannot establish safety, benefit or comparative performance.

|ID|Original publication and location|Scope|
|---|---|---|
|sgcb-r4|[Mendell et al.](https://doi.org/10.1038/s41591-023-02730-9) Table 2|Total column, selected preferred terms and overall related TEAEs|
|embark|[Mendell et al.](https://doi.org/10.1038/s41591-024-03304-z) Safety|People, not number of events, active arm only|
|study-102|[Mendell et al.](https://doi.org/10.3389/fcell.2023.1167762) Table 5A|Part 1 only, selected related events|
|mini-dmd|[Butterfield et al.](https://doi.org/10.1038/s41591-025-03750-3) Table 2|Common related events, all ambulatory column|
|ciffreo|[PMID 41722591](https://pubmed.ncbi.nlm.nih.gov/41722591/) Findings|Active safety denominator, not randomized enrollment|
|marina|[PMID 41707138](https://pubmed.ncbi.nlm.nih.gov/41707138/) Results|Related dystrophy DM1, all infused including placebo. No abstract percentage for these counts|
|kenjo|[Kenjo et al.](https://doi.org/10.1038/s41467-021-26714-w) Figure 4|Animal sample sizes only, one entry for shared c–d caption. No rate or biological effect inferred|
|sgcb-outcomes|[Mendell et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC10803256/) Tables 3–4 and serum CK Results|Immunoblot relative to normal, changes from baseline for serum CK and function. Only cohort means and SDs. Day 60 CK n follows the text reporting all participants. Year 2 CK n is withheld.|
|fortify|[Mathews et al.](https://pubmed.ncbi.nlm.nih.gov/43164410/) abstract, Methods and Results|FKRP Phase 3 interim analysis. Seven selected adjusted contrasts with their own levels. The 112 randomized and 73 completing follow-up are not endpoint denominators.|
|embark-expression|[Mendell et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC11750718/) Results and Fig. 4a|Week 12 immunoblot. Participant counts for the biopsy subset. No baseline measurement.|

Only individual factual data were transcribed and labels shortened. No figures, article text or full tables are supplied. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) applies to the indicated source articles. EMBARK's article carries [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Facts-only denotes isolated numerical facts from abstracts with no article reuse rights asserted. The code license does not relicense publications. Source verification here is manual and offline against the checked-in snapshot. Recheck corrections before use.

Gene metadata is a concise reference, not an exhaustive classification. See [LGMD classification, Table I](https://pmc.ncbi.nlm.nih.gov/articles/PMC7783424/), [MedlinePlus LGMD](https://medlineplus.gov/genetics/condition/limb-girdle-muscular-dystrophy/), [collagen VI](https://medlineplus.gov/genetics/condition/collagen-vi-related-myopathy/), [dystrophinopathies](https://medlineplus.gov/genetics/condition/duchenne-and-becker-muscular-dystrophy/) and [DM1](https://medlineplus.gov/genetics/condition/myotonic-dystrophy/). DMPK is included only for related-disease context.

## Reference registry

Additional offline records retrieved 2026-12-29. HGNC supplied official symbols, alternate names, MANE pairs, NCBI Gene and UniProt identifiers. [HGNC](https://www.genenames.org/) lookup paths are preserved in each gene's sources. UniProtKB accession, length and mass fields refer to the canonical protein ([UniProt attribution](https://www.uniprot.org/help/license)). Do not infer an isoform-specific mass. Expanded [Ensembl gene lookups](https://rest.ensembl.org/) supply the assembly, inclusive genomic span, protein-coding transcript annotations and translation lengths. Reference gene and transcript IDs retain versions where returned. The first transcript matches HGNC's MANE Select. RefSeq is an identifier cross-reference. Reported transcript length belongs to the Ensembl record.

For the first transcript of each gene, measurements.json preserves exon IDs, genomic coordinates, and an inclusive span of end − start + 1 for each exon. Audit these derived measurements against Ensembl's transcript length in nucleotides. These are reference annotations. No nucleotide sequences, vector designs or capacity estimates are supplied. Missing coding sequence lengths and organ-specific details mean unavailable in this extract.

## Citation coverage

The [public LNPDB repository](https://github.com/evancollins1/LNPDB/tree/fc7c38933b445eb54985014f2b8917606462eec1) and [Collins et al.](https://doi.org/10.1038/s41467-026-68818-1) support this bibliographic audit. The [upstream license](LNPDB-LICENSE) is retained. Retrieval on 2026-12-29 used revision fc7c38933b445eb54985014f2b8917606462eec1. The [manifest](lnpdb-publications.json) records the exact source URL and file digest. The only input field retained is Publication_PMID, reduced to counts by identifier. The 269 records with missing identifiers are counted separately. Each count represents source CSV records. Unique participants, materials and measurements cannot be inferred.

The year lookup queried [Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/search) for the 42 distinct identifiers using SRC:MED and EXT_ID, returning 41 pubYear values on the retrieval date. The unresolved identifier 40060499 accounts for 500 records. It remains in the per-ID table with a null year. The verification script reuses this frozen lookup. It does not reconfirm publication years or verify that an upstream PMID refers to the correct paper.
