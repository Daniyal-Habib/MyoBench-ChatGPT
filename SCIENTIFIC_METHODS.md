# How MyoBench computes a result

MyoBench audits fixed, public or user-supplied evidence. Its outputs describe the submitted observations. Arithmetic agreement cannot validate a paper, establish efficacy or safety, or predict a treatment outcome.

## Start with the source

The [evidence ledger](benchmarks/sources.md) gives the scope of each extract. Check the original table, time point, cohort and analysis population. Record whether a count represents people, events, animals, study arms or technical replicates. A binomial denominator must count the sampling units eligible for the numerator. Two endpoints in the same group can involve the same people. Never add the denominators to infer enrollment.

* The checked-in JSON is a versioned transcription. SHA-256 detects changes relative to the local manifest. This check cannot authenticate a publication, establish independence or check later corrections.
* A general import carries the source and license supplied by its importer. Review permissions, normalization and the meaning of fields before analysis. An attested benchmark import additionally records the reviewer, stated source and rights. Neither process grants redistribution rights.
* Annotated transcript lengths, translated protein lengths, genomic coordinates and protein mass are distinct reference measurements. The gene record lists the versioned transcript accession. Its RefSeq link is a cross-reference. UniProt properties refer to the canonical protein. Unavailable metadata stays null.
* A reproduced percentage, interval estimate or statistical association is a calculation, separate from a reported observation or published model output. The software profiling task is separate from all evidence records.

## Table quality and units

After parsing, missing cells remain null. Blanks and whitespace-only strings count as missing. Literal text such as `NA` needs explicit review. Never encode an absent result as a zero. Original bytes are retained on confirmed import. Numeric analyses use finite float64 values. To preserve exact identifiers and long numbers, map those columns to text. Missingness can be informative. Compare strict rejection (`raise`) to available-case analysis (`omit`). Unpaired statistics omit missing values in each column. Pairs use rows with both values. A grouped test drops rows missing either group or outcome. Count tables require all entries.

For R rows and C columns, completeness equals 1 − missing cells / (RC). Duplicate excess is R minus distinct rows. The duplicate indicator can also name the first member of each duplicate set. Outliers lie strictly outside Q1 − 1.5 IQR to Q3 + 1.5 IQR. Flag lists include at most the first 50 one-based row positions per issue. Flags never imply exclusion.

In the auditor, each reported component xᵢ becomes cᵢ = xᵢ × the Pint conversion factor from the source unit to the selected unit. Length, mass, volume, time, amount and fraction units come from the [allowlist](myobench/analysis.py). The custom units nt, bp and aa are dimensionally separate. Prefix k multiplies by 1,000. Characters µ and μ are normalized to u. For the curated reference records the inclusive exon span is end − start + 1. Only the selected annotated transcript is audited.

* The recomputed total S is the accurate floating-point sum of the cᵢ. Missing components withhold S. The reported total T and units must agree across rows.
* Signed difference is S − T. Magnitude is |S − T|. Relative difference is (S − T)/T, percent change is 100 times that fraction and ratio is S/T. Denominator zero withholds relative quantities.
* Each component share is 100 cᵢ/S where S > 0. The total check uses relative tolerance 10⁻¹² and zero absolute tolerance. This is a numerical comparison only. It does not express measurement uncertainty.

## Describing one column

Let n count the available observations xᵢ, m = Σxᵢ/n and s² = Σ(xᵢ − m)²/(n − 1). Sum, min, max, range (max − min), median and linear-interpolated quantiles are unweighted. Quantiles interpolate sorted values at zero-based position (n − 1)p. Reported percentiles are 1, 5, 10, 25, 50, 75, 90, 95 and 99. Modes tie at maximum frequency greater than one. Up to 100 tied modes are listed. With no valid values, summary fields are unavailable.

* Standard deviation s and standard error s/√n require n ≥ 2. The standalone descriptive function computes the algebraic standard error. The analysis service withholds it for curated data and whenever independent sampling has not been confirmed. IQR is Q3 − Q1. MAD is the unscaled median of |xᵢ − median(x)|. CV is s/m for nonnegative ratio-scale data with m > 0.
* Let mⱼ be the mean jth centered power. Adjusted skewness is √(n(n − 1))/(n − 2) × m₃/m₂^(3/2). Fisher excess kurtosis is (n − 1)[(n + 1)(m₄/m₂² − 3) + 6]/[(n − 2)(n − 3)]. Both require variation, with n ≥ 3 and 4 respectively.
* A histogram uses min(40, ceil(√n)) equal-width bins, or one bin for constants. All bins except the last exclude the right edge. The empirical CDF is count(xᵢ ≤ t)/n. The normal Q–Q plot pairs sorted values at zero-based ranks i with Φ⁻¹((i + 0.5)/n). Up to 256 positions are displayed. The Gaussian density estimate averages normal kernels with Scott bandwidth s n^(-1/5) on a 64-point grid for varying samples of at least three observations. The violin plot mirrors these density values around a center line, scales the peak to the display height and marks the quartiles and median. Its width shows relative density within one sample. Boundary bias and bandwidth choice can alter apparent modes.

## Intervals

Use confidence level L from 0.8 to 0.999, α = 1 − L, z = Φ⁻¹(1 − α/2). Intervals are two-sided. They quantify uncertainty under a model, excluding selection bias and systematic measurement error. A warning below n = 30 is a review prompt. A larger n does not certify assumptions.

|Calculation|Formula and prerequisites|
|---|---|
|Student mean|m ± t(1 − α/2, n − 1) s/√n, independent approximately normal observations or adequate large-sample conditions|
|Normal mean|m ± z s/√n, large-sample approximation using sample standard error|
|Bootstrap mean|Percentiles α/2 and 1 − α/2 of 2,000 means from size-n resamples with replacement, n from 5 through 20,000, independent exchangeable observations, NumPy default RNG seed 42 unless overridden|
|Wilson proportion|For p = k/n, center (p + z²/(2n))/(1 + z²/n) and half-width z√[p(1 − p)/n + z²/(4n²)]/(1 + z²/n)|
|Clopper–Pearson proportion|Lower Beta quantile α/2 with shapes (k, n − k + 1), upper quantile 1 − α/2 with shapes (k + 1, n − k). Lower is zero when k = 0, upper is one when k = n.|

Mean intervals require at least two nonconstant observations. Bernoulli trials need 0/1 outcomes or integer k and n with 0 ≤ k ≤ n and n positive. Wilson on two columns uses one interval per row. Benchmark endpoints return percentages. The statistical confidence endpoint returns proportions between 0 and 1. The alternative interval in benchmark output checks sensitivity to method choice. A source interval is verified only when both limits, method and level are present and match the requested method and level.

Implementation references include [statsmodels proportion intervals](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportion_confint.html) and [SciPy binomial intervals](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html). The independent check uses Decimal ratios and SciPy intervals with absolute tolerance 10⁻⁶ percentage points and zero relative tolerance.

## Tests, associations and effect sizes

The analyst must establish sampling independence before requesting inference. For paired tests this means independent pairs with valid matching. Curated endpoint rows and exon components are blocked from sample-based inference. A within-row Wilson interval has a separate binomial assumption. Units must agree before testing. Missing units require manual review. A single outcome can be split by a grouping column for unpaired tests. Input order determines the sign of differences. Use pre-specified hypotheses and inspect the distributions first.

The implementations use the [SciPy statistical functions](https://docs.scipy.org/doc/scipy/reference/stats.html). Two-sided alternatives apply to signed and rank contrasts. A p-value quantifies extremeness under the null and the specified assumptions. It is not a posterior probability of a hypothesis.

|Method|Statistic and interpretation|
|---|---|
|Student or Welch|t = (m₁ − m₂)/SE. Student uses pooled variance sₚ² = Σ(nᵢ−1)sᵢ²/(n₁+n₂−2), SE = sₚ√(1/n₁ + 1/n₂), equal variance and n₁+n₂−2 degrees of freedom. Welch uses vᵢ = sᵢ²/nᵢ, SE = √(v₁ + v₂) and df = (v₁ + v₂)²/Σ[vᵢ²/(nᵢ−1)]. Effect = (m₁ − m₂)/sₚ when defined. Both return t intervals for the difference.|
|Paired t|For d = x − y, t = mean(d)√n/s_d with n − 1 df. Effect = mean(d)/s_d. Approximate normality concerns differences. RMS difference = √mean(d²). Descriptive Bland–Altman limits = mean(d) ± 1.96 s_d, meaningful for approximately normal, stable differences.|
|Mann–Whitney|U counts wins of sample one plus half ties. Effect = 2U/(n₁n₂) − 1. A location interpretation needs similarly shaped distributions.|
|Wilcoxon signed rank|Smaller signed-rank sum by magnitude after excluding zero differences. Assumes symmetric paired differences. The accompanying standardized mean difference and agreement limits are descriptive.|
|One-way ANOVA|F = [SS_between/(g − 1)] / [SS_within/(N − g)] with independent groups, roughly normal residuals and equal variances. SS_between = Σnᵢ(mᵢ − m)². Effect η² = SS_between/SS_total.|
|Kruskal–Wallis|H = 12 Σ(Rᵢ²/nᵢ)/[N(N+1)] − 3(N+1), with tie correction, Rᵢ group rank sums. Effect = (H − g + 1)/(N − g), which may be negative in small samples.|
|Levene|ANOVA F on absolute deviations from group medians tests equal variances.|
|Shapiro–Wilk|W = (Σaᵢx₍ᵢ₎)² / Σ(xᵢ − m)² using normal-order-statistic weights. One varying sample of 3–5,000 observations.|
|Chi-square|Σ(O − E)²/E, expected count E = row total × column total / N. Requires complete nonnegative integer cells, positive margins and all E ≥ 5. Cramér V = √[χ²/(N min(rows−1, columns−1))].|
|Fisher exact|Complete 2 × 2 counts with positive margins. The two-sided p-value sums tables no more probable than the observed table under the fixed-margin hypergeometric null. Statistic = ad/bc when finite.|
|Two-sample KS|D = supₜ abs(F₁(t) − F₂(t)). The Wasserstein distance integrates this absolute difference over t in the input unit. Ties can affect the continuous-null p-value.|

Pearson r is the centered dot product divided by the product of centered Euclidean norms. Spearman ρ uses average ranks. Kendall τ-b = (concordant − discordant)/√[(comparable + x-only ties)(comparable + y-only ties)], with comparable = concordant + discordant. Require at least three varying aligned pairs. Pearson inference assumes a bivariate normal population. For n ≥ 4 its interval uses tanh(atanh(r) ± z/√(n − 3)). Rank p-values can be approximate.

For m valid pairwise correlations, [statsmodels multiplicity adjustment](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html) caps adjusted p at 1. Bonferroni multiplies by m. Holm takes the running maximum of (m − i + 1)p₍ᵢ₎ on ascending p-values. Benjamini–Hochberg takes the reverse running minimum of m p₍ᵢ₎/i under independence or suitable positive dependence. Indices start at 1. Separate test requests are separate families.

## Published benchmark checks

The rate is 100 k/n. Let b be the reported rate converted to percent. Signed gap = rate − b in percentage points. Report absolute gap and gap/b if b ≠ 0. Agreement allows half a unit in the final reported decimal place, converted to percentage points, plus 10⁻¹⁰ for floating-point rounding. Inputs with missing rate or count remain unverified. Source percentages can round consistently even when confidence limits are very wide.

|Criterion|Definition|
|---|---|
|Completeness|Available cells divided by 3 × row count for events, denominator, reported rate only|
|Uncertainty coverage|Rows supporting a binomial interval divided by all rows. This measures availability, not statistical calibration.|
|Evidence coverage|Rows with a comparable reported rate and counts divided by all rows|
|Reproducibility|Matching rates divided by comparable rates, null if no comparisons|
|Rounding MAE|Mean absolute percentage-point gap among comparable rates|
|Source completeness|Fraction present among publication title, year, authors, PMID, DOI and retrieval date. This is metadata availability only.|

Across publications, gene, modality, method, time, cohort, species, design and normalization must align. Sources must differ, populations must be identified as distinct, independence must be attested and endpoint labels must match. These checks do not establish equivalence of ascertainment. For eligible endpoints the signed risk difference is p₁ − p₂ with a [Newcombe interval](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.confint_proportions_2indep.html) based on the two Wilson intervals. The lower half-width combines the first lower and second upper distances in quadrature. The upper half-width combines the opposite distances. A two-sided Fisher check uses Bonferroni correction within each study pair. Flags require adjusted p < α. Incompatible pairs remain side by side without a pooled comparison.

### Published model metrics

Supply disjoint, held-out aggregate groups and the **original** published probability or binary decision for every group. A probability must be constant within each group. An average prediction alone cannot recover all individual squared errors. Confirm these conditions manually. No fresh decision threshold is selected.

With yᵢ = kᵢ/nᵢ, published probability qᵢ and error eᵢ = qᵢ − yᵢ, the unweighted group metrics are MAE = mean(abs(e)), MSE = mean(e²), RMSE = √MSE, MAPE = mean(abs(e/y)) when every y is nonzero, and R² = 1 − Σe²/Σ(y − mean(y))² when the outcome varies. MAPE is returned as a fraction. Correlations follow the definitions above. See [scikit-learn model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html).

* Event-weighted Brier score = Σ[kᵢ(1 − qᵢ)² + (nᵢ − kᵢ)qᵢ²]/Σnᵢ. Calibration partitions [0, 1] into ten equal-width bins with 1 included in the last. ECE is the support-weighted mean absolute gap of each bin’s observed fraction and weighted predicted probability. Bin intervals are Wilson estimates under a common bin probability.
* For ≥10 groups the default model bootstrap resamples groups uniformly with replacement 500 times with seed 42. Percentile intervals require every resample to define the metric. Resamples provide no new observations.
* Using published classifications, accuracy = (TP + TN)/N, precision = TP/(TP + FP), recall = TP/(TP + FN), specificity = TN/(TN + FP), F1 = 2TP/(2TP + FP + FN), balanced accuracy = (recall + specificity)/2. Zero denominators yield null. Classification sampling intervals are unavailable.
* Published metrics are compared by absolute discrepancy against the extract's tolerance, default 10⁻⁸. Relative discrepancy divides by the absolute reported value when nonzero.

### Pareto and software checks

Orient each objective so larger is preferred by negating minimized values. A dominates B when A is at least as good on every objective and improves by more than the absolute tolerance on at least one. Exact ties remain together. Missing objectives are excluded. The result lists direct dominators. Use only compatible reporting criteria and software measurements. Differences in data availability do not reflect biological performance.

The optional profiling workload uses scikit-learn digits 0 and 1, pixel intensities divided by 16 and a stratified 75/25 split with seed 42. Logistic regression runs on CPU. Torch recomputes sigmoid(Xw + b) in float32, with one warmup. Compare the maximum absolute probability gap against the CPU float64 reference. Timings include batching and host transfer. Throughput equals held-out examples × 1,000 / mean milliseconds. Reported latency is the median. CPU percent equals 100 × process CPU time / wall time, which can exceed 100 for multiple cores. Peak resident memory is sampled and can miss transients. Device counters that cannot be read remain null.

## Reproduction practice

Keep original files, the JSON experiment export, matching data versions and dependency locks together. Inspect stored parameters, input hashes, software versions, warnings and output hashes. A hash identifies an exact serialization. Floating-point reductions can vary across platforms and numerical library versions. Use the reported precision and numerical test tolerances for scientific comparison. Review changes in cohort definitions and measurement procedures separately from arithmetic discrepancies.

## Continuous clinical endpoints

Read the [clinical extracts](benchmarks/sources.md) by endpoint, group and visit. A cohort mean in percent of normal, a percentage change, a timed change in seconds and a least-squares mean difference (LSMD) are separate estimands. No binomial denominators or contrasts are reconstructed. Printed intervals retain their confidence level. Width is upper minus lower in the reported unit. A consistency check tests whether lower ≤ estimate ≤ upper and flags discrepancies for review. Neither check verifies the underlying fit.

For arithmetic cohort means, an opt-in sensitivity calculation uses SEM = SD/√n and the unadjusted t interval described above. For changes, SD must describe the changes themselves. The analyst explicitly assumes independent participants and approximate normality within that visit. The workbench withholds this estimate when n is unknown or below three, SD is missing or zero, or the estimate is an adjusted contrast. Three is a conservative display rule. It does not establish adequacy. Very small samples, rounding, attrition and repeated visits restrict interpretation. Limits are never clipped. No across-visit trend or treatment comparison is inferred. Repeated measurements are excluded from general pooled statistics and performance frontiers.

## Publication coverage

One record in the analytical snapshot is one source PMID with count cᵢ. For year y with p matched publications, annual coverage T = Σcᵢ. The largest share is max(cᵢ)/T. For p ≥ 2 the range of remaining coverage after leaving out one publication is [T − max(cᵢ), T − min(cᵢ)]. With one publication the range is unavailable. This deterministic sensitivity analysis gives no confidence probability. Population inference is withheld. The default bibliographic frontier maximizes p or T and minimizes the largest share. Its comparison unit is the publication year. Unassigned years and missing identifiers remain separate and no empty year is imputed.

## Mapped summaries and quality metrics

Roles bind to final column names. Missing cells remain absent. Each column's missing percentage is 100 times its null count divided by the number of rows. Overall completeness is one minus the missing fraction of all cells. Structural gaps such as an inapplicable confidence limit still count as empty cells. These are availability diagnostics and do not measure study quality. Duplicate counts report rows beyond the first occurrence of each distinct row. Flagged row lists use one-based data rows, exclude headers and stop at 50 examples per diagnostic. Totals cover all rows.

A mapped denominator, confidence bound or year triggers a conservative aggregate or repeated-visit policy. Descriptive summaries refer to rows. Standard errors across rows, inferential correlation, hypothesis tests and pooled confidence estimates are withheld. Wilson intervals for explicit event counts and denominators are calculated separately for each complete pair. A reported interval cannot establish a sampling distribution, reconstruct participants or supply a missing denominator. Verify the endpoint definition, units and independence at the source. Import metadata is an analyst declaration.

## Phenotype case counts

The [collagen VI extracts](https://pmc.ncbi.nlm.nih.gov/articles/PMC4520221/) preserve selected mutually exclusive counts and the shared total printed in Table 6 for each gene. Each count is an integer between zero and the series total. Their sum may be smaller than the total. Source selection, family structure and incomplete category coverage preclude treating these rows as a random population sample. No incidence, prevalence, binomial limits or t intervals are computed.

## Agreement of fixed aggregate pairs

The [agreement function](myobench/model_audit.py) reads at most 10,000 already aligned positive pairs from one imported evaluation series. The analyst checks the citation, pairing, endpoint, comparable scale, cohort and reuse terms. The software checks numeric types, explicit equal units, common study and cohort labels where identifiable, and complete values in [10⁻¹⁰⁰, 10¹⁰⁰] for numerical stability. It rejects unsuitable pairs. Duplicate rows remain visible and trigger a warning.

For observation oᵢ and existing prediction pᵢ, let eᵢ = pᵢ − oᵢ and rᵢ = pᵢ/oᵢ. Each row receives the same weight regardless of its sample size.

|Quantity|Calculation|Interpretation|
|---|---|---|
|MAE|mean of absolute eᵢ|Error in the original unit|
|RMSE|√mean(eᵢ²)|Larger errors contribute more|
|Average fold error (AFE)|exp(mean(ln rᵢ))|Geometric bias, with one indicating no net bias|
|Absolute average fold error (AAFE)|exp(mean(abs(ln rᵢ)))|Multiplicative discrepancy, at least one|
|Within twofold|Count with 0.5 ≤ rᵢ ≤ 2|Descriptive count alongside the number of pairs|
|Leave-one-out range|Minimum and maximum AAFE after omitting each single row|Sensitivity for at least three pairs|

The fold-error definitions follow [published PBPK evaluation equations 2 and 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC8816611/). The extreme leave-one-out values follow from dropping the largest and smallest absolute log errors. The range measures influence, with no sampling coverage claim. Shared participants, previous fitting and time dependence are often unknown. The twofold band has no clinical pass threshold here. No model fitting, interpolation, extrapolation or forecast is performed. The [software example](examples/README.md) uses exact geometry and supports descriptive analysis only.
