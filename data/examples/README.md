# Import an annotated reference table

Both example files are equivalent exports of the Ensembl SGCB exon annotation in the built-in dataset `length-sgcb`. These are public reference annotations. The reported total is the spliced transcript length in nucleotides. Each row states its versioned accession, inclusive genomic coordinates and source URL. The arithmetic check adds lengths derived as end minus start plus one and compares the sum with the annotated total.

Import one file through Datasets. Use the first row’s source URL, the category **Measurements** and the applicable [Ensembl terms](https://www.ensembl.org/info/about/legal/disclaimer.html). Keep the field names. The optional numerical units are nt for value and reported_total, bp for start and end. Choose the saved table in Measurement Auditor. Distinct transcript isoforms require separate tables.

CSV and TSV require a header. JSON is an array of flat objects, JSONL has one object per line. XLSX supports a single sheet with values only. Parquet columns must be flat scalars. Blank values are missing. Import requires a source and rights declaration, both recorded as user-supplied. It does not authenticate either. Preserve accession-like numbers as text to avoid any significant-digit loss.
