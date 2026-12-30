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
|capn3-spirometry|[Richard et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4818744/) Table 3 and Clinical measures|LGMD2A at inclusion, All column in the mutation section. FVC and FEV1 percent predicted, mean (SD). The table gives no endpoint-specific n. CC BY-NC-ND 4.0.|
|dysf-fvc|[Moore et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC9311426/) Table 3 and statistical methods|Dysferlinopathy, FVC percent predicted. Both visits use 162 participants with paired measurements. No SD of the paired change. CC BY-NC-ND 4.0.|
|sgcg-fvc|[Taneva et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC11431404/) Table 3, respiratory functions|LGMD 2C/R5. The respiratory subset has 48 people. The reported FVC percentage has no SD or specified reference equation. CC BY 4.0.|
|capn3-ck|[Rini et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC12386104/) Table 2, CAPN3 column|Serum CK in U/L, mean (SD). The column header gives a subgroup size only. CK-specific n withheld. CC BY 4.0.|
|dysf-ck|[Rini et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC12386104/) Table 2, DYSF column|Same western Sicily study as capn3-ck. CK-specific n withheld. The whole-cohort median and IQR in Table 1 are separate statistics. CC BY 4.0.|
|ano5-ck|[Rini et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC12386104/) Table 2, ANO5 column|Same study as capn3-ck and dysf-ck. Mean and SD in U/L for a subgroup of two. The CK row gives no separate denominator. CC BY 4.0.|
|sgca-ck|[Güner Özcanyüz et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC13255415/) Table 1, CK mean, LGMD-R3 column|Pediatric SGCA group. CK in IU/L. No CK-specific n or SD. CC BY-NC-ND 4.0.|
|sgcd-ck|[Güner Özcanyüz et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC13255415/) Table 1, CK mean, LGMD-R6 column|Pediatric SGCD group in the same study. The minimum and maximum are range endpoints. No CK-specific n or SD. CC BY-NC-ND 4.0.|
|col6a1-phenotypes|[Butterfield et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4520221/) Table 6, COL6A1 row|UCMD, INT and BM counts with the published row total of 64 cases. Facts-only.|
|col6a2-phenotypes|[Butterfield et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4520221/) Table 6, COL6A2 row|Same three columns with the published row total of 18 cases. The dash elsewhere in this row remains unparsed. Facts-only.|
|col6a3-phenotypes|[Butterfield et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4520221/) Table 6, COL6A3 row|Same three columns with the published row total of 21 cases. Facts-only.|

The eleven clinical and natural-history extracts added in 0.3.0 use six full-text articles. The collagen VI series includes selected classified cases from the authors and earlier publications. The three displayed categories exclude some cases included in each row total. Repeated totals describe a shared series. Do not add them or infer population prevalence. The pediatric study gives group sizes in the column headers but no separate CK denominator. Ranges do not supply standard deviations.

For an independent check, [the source verifier](../scripts/verify_clinical.py) pins the SHA-256 digest and table identifier for version 1 of each PMC XML file. Use `python scripts/verify_clinical.py --download` or `--directory PATH` with local files named 4818744.xml, 9311426.xml, 11431404.xml, 12386104.xml, 13255415.xml and 4520221.xml. A changed file or value stops verification. This script never updates the catalog.

Two other SGCA sources were reviewed and excluded. The [LGMD 2C/2D study](https://pmc.ncbi.nlm.nih.gov/articles/PMC4847860/) reports vital capacity and ejection fraction as medians and interquartile ranges. [Villa et al., Table 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC13862571/) gives modeled annual changes in scale points per year. Neither statistic fits the current mean or least-squares mean difference fields in their supported units.

Only individual factual data were transcribed and labels shortened. No figures, article text or full tables are supplied. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) applies to the indicated source articles. EMBARK, Richard et al., Moore et al. and Güner Özcanyüz et al. carry [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Facts-only denotes isolated numerical facts from abstracts or tables with no article reuse rights asserted. The code license does not relicense publications. Source verification here is manual and offline against the checked-in snapshot. Recheck corrections before use.

Gene metadata is a concise reference, not an exhaustive classification. See [LGMD classification, Table I](https://pmc.ncbi.nlm.nih.gov/articles/PMC7783424/), [MedlinePlus LGMD](https://medlineplus.gov/genetics/condition/limb-girdle-muscular-dystrophy/), [collagen VI](https://medlineplus.gov/genetics/condition/collagen-vi-related-myopathy/), [dystrophinopathies](https://medlineplus.gov/genetics/condition/duchenne-and-becker-muscular-dystrophy/) and [DM1](https://medlineplus.gov/genetics/condition/myotonic-dystrophy/). DMPK is included only for related-disease context.

## Reference registry

Additional offline records retrieved 2026-12-29. HGNC supplied official symbols, alternate names, MANE pairs, NCBI Gene and UniProt identifiers. [HGNC](https://www.genenames.org/) lookup paths are preserved in each gene's sources. UniProtKB accession, length and mass fields refer to the canonical protein ([UniProt attribution](https://www.uniprot.org/help/license)). Do not infer an isoform-specific mass. Expanded [Ensembl gene lookups](https://rest.ensembl.org/) supply the assembly, inclusive genomic span, protein-coding transcript annotations and translation lengths. Reference gene and transcript IDs retain versions where returned. The first transcript matches HGNC's MANE Select. RefSeq is an identifier cross-reference. Reported transcript length belongs to the Ensembl record.

For the first transcript of each gene, measurements.json preserves exon IDs, genomic coordinates, and an inclusive span of end − start + 1 for each exon. Audit these derived measurements against Ensembl's transcript length in nucleotides. These are reference annotations. No nucleotide sequences, vector designs or capacity estimates are supplied. Missing coding sequence lengths and organ-specific details mean unavailable in this extract.

## Citation coverage

The [public LNPDB repository](https://github.com/evancollins1/LNPDB/tree/fc7c38933b445eb54985014f2b8917606462eec1) and [Collins et al.](https://doi.org/10.1038/s41467-026-68818-1) support this bibliographic audit. The [upstream license](LNPDB-LICENSE) is retained. Retrieval on 2026-12-29 used revision fc7c38933b445eb54985014f2b8917606462eec1. The [manifest](lnpdb-publications.json) records the exact source URL and file digest. The only input field retained is Publication_PMID, reduced to counts by identifier. The 269 records with missing identifiers are counted separately. Each count represents source CSV records. Unique participants, materials and measurements cannot be inferred.

The year lookup queried [Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/search) for the 42 distinct identifiers using SRC:MED and EXT_ID, returning 41 pubYear values on the retrieval date. The unresolved identifier 40060499 accounts for 500 records. It remains in the per-ID table with a null year. The verification script reuses this frozen lookup. It does not reconfirm publication years or verify that an upstream PMID refers to the correct paper.
