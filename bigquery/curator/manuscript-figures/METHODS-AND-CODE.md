# Manuscript figures: methods, statistics and code

This document is the single reference for how every CvC manuscript figure's data is produced: the data each figure reads, every counting rule, every statistical method, and the exact code that implements each one. It also records which of that code was written with AI help. Each figure's review sheet has a `Methods and code` tab that summarizes its section here and links back.

Readers: manuscript authors writing the Methods section, and reviewers or analysts who want to check a number.

## Contents

- [Code versions referenced](#code-versions-referenced)
- [Use of AI to write the code](#use-of-ai-to-write-the-code)
- [Statistical methods and software](#statistical-methods-and-software)
- [Definitions shared by all figures](#definitions-shared-by-all-figures)
- [Inputs that have no source in code](#inputs-that-have-no-source-in-code)
- [Figure 1](#figure-1-clinvar-landscape) · [Figure 2C](#figure-2c-sources-of-reviewed-scvs) · [Figures 3A and 3B](#figures-3a-and-3b-review-outcomes-and-reasons) · [Figure 3C](#figure-3c-molecular-consequence) · [Figure 4](#figure-4-outcomes-at-the-point-of-submission) · [Figure 5](#figure-5-flags-in-genes-with-insufficient-gene-disease-evidence) · [Figure 6](#figure-6-reasons-conflicts-resolved)
- [AI provenance by file](#ai-provenance-by-file)
- [Citing the code at submission](#citing-the-code-at-submission)

## Code versions referenced

Every code link below points to a fixed commit, so it keeps showing the code as it was when this document was written. Lines are cited as `file#La-Lb`.

| Short name | Repository | Commit | What it is |
| --- | --- | --- | --- |
| **A** | [clinvar-curation-input-tool](https://github.com/clingen-data-model/clinvar-curation-input-tool) | [`bfe55db`](https://github.com/clingen-data-model/clinvar-curation-input-tool/tree/bfe55db8fcb303abefad66b7b9999da41d9e5f69) | `main` on 2026-11-19: figure code for Figures 1, 3, 4, 5 and 6 and the CvC curator views |
| **A2** | clinvar-curation-input-tool | [`c592d2e`](https://github.com/clingen-data-model/clinvar-curation-input-tool/tree/c592d2eb65b897e2ae989d1e73cdccc703795dd0) | branch `feat/manuscript-figure2`, draft [PR #193](https://github.com/clingen-data-model/clinvar-curation-input-tool/pull/193): Figure 2 code |
| **B** | [clinvar-ingest-bq-tools](https://github.com/clingen-data-model/clinvar-ingest-bq-tools) | [`2b73741`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/tree/2b73741dc0724663669000ed22c3cf8548cae267) | `main` on 2026-12-11: the ClinVar BigQuery pipeline the figures read from |

Link prefixes:

- A: `https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/`
- A2: `https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/`
- B: `https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/`

**Caveat on the upstream pipeline.** BigQuery tables are built by whichever version of a Repo B script ran when the data was loaded, which is not necessarily the pinned commit. For example, `00-setup-translation-tables.sql` changed on 2026-11-25, after release 2026-11-08 was loaded. The pinned code shows the method; it is not proof of the exact build. Nothing records which script version built each table.

**Figure 6 layout.** [PR #192](https://github.com/clingen-data-model/clinvar-curation-input-tool/pull/192) (open) combines Figure 6's panels into one image and swaps the panel letters: A becomes the monthly bars and B the totals. It changes no SQL and no counting, so the methods below still apply.

## Use of AI to write the code

All the custom code behind every figure was written with **Claude Code** (Anthropic), working with Larry Babb. This covers the figure queries (`NN-*.sql`), the figure generators (`generate_figureN.py`), the shared style module, the CvC curator views, and the statistics in Figure 3C. Every commit that touched these files carries a `Co-Authored-By: Claude …` trailer. The models named in those trailers are:

- Claude Opus 4.8, on the curator views vendored in August 2026;
- Claude Opus 5.5, on all the figure code written in November 2026.

Part of the upstream ClinVar pipeline in Repo B was also written or changed with Claude, mostly Claude Opus 4.5 and 4.6. That includes the monthly conflict tables that Figure 6 depends on. The core temporal tables that hold rank groups and outlier percentages show no Claude trailer. The [AI provenance](#ai-provenance-by-file) section lists every file.

**How to read the provenance.**
- A trailer means the commit was AI assisted.
- No trailer does not prove the commit was written without AI: squash merges and older commits may lack it.
- `ai_provenance.py` regenerates the table from git, so it can be refreshed at submission.

**What a person did.** The rules each figure follows were set by the user in review sessions: counting units, exclusions, cutoffs, label wording and priority orders. Each decision is dated in the README and on the sheets. Counts were checked against the data, as described under each figure's "Verification" section.

**What has not been done.** No independent person has reviewed the code line by line. This document makes that possible by linking each rule to its lines.

**Suggested manuscript wording (to adapt to the journal's policy):**

> Data processing and figure code (SQL for Google BigQuery and Python) were written with the assistance of Claude Code (Anthropic; Claude Opus 4.8 and 5.5), under the direction of the authors, who specified every counting rule and inclusion criterion and verified the resulting counts against the source data. Statistical tests were implemented in Python 3 using only the standard library and were cross-checked against independent spreadsheet formulas. All code is available at https://github.com/clingen-data-model/clinvar-curation-input-tool and archived on Zenodo (https://doi.org/10.5281/zenodo.25493068).

## Statistical methods and software

**Inferential statistics.** Only Figure 3C uses statistical tests. Every other figure reports counts and percentages and compares no sampled groups, so it has no tests.

| Figure | Method | Implementation |
| --- | --- | --- |
| 1, 2C, 3A, 3B, 4, 5, 6 | Counts and percentages. Figure 1B adds a per-gene rate (conflict variants / variants) on a log10 x-axis | BigQuery SQL; Python standard library for drawing |
| 3C | Exact binomial test, Wilson score interval, Holm adjustment, chi-square goodness of fit. Odds ratios with a Wald CI, Fisher's exact test and a chi-square test of independence are also computed, but they are not drawn | **Custom Python, written with Claude**, with no statistics package. [A `generate_figure3.py#L63-L180`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L63-L180). Cross-checked by live formulas on the Figure 3 sheet's `Figure 3C statistics` tab |

**Software:**
- Google BigQuery (Standard SQL)
- Python 3, standard library only (`math`, `csv`, `subprocess`); the scripts deliberately avoid third-party packages
- the `bq` command-line tool
- headless Google Chrome, which renders the SVG figures to PNG

## Definitions shared by all figures

**Scope.**
- Germline pathogenicity SCVs only (`proposition_type = 'path'`). Somatic SCVs and other germline types, such as drug response, are left out.
- An SCV is "in a release" when the release date falls between its `start_release_date` and `end_release_date` in `clinvar_ingest.clinvar_scvs`. That table is built by [B `09-clinvar-scvs-proc.sql`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/09-clinvar-scvs-proc.sql) from each release's `scv_summary`.

**Tier.**
- Each SCV's classification falls into one tier: P/LP, VUS or B/LB (`clinsig_type` 2, 1, 0).
- Figures combine tiers as a bitmask: B/LB = 1, VUS = 2, P/LP = 4.
  - A *conflict* is a mask of 3, 5, 6 or 7.
  - A *medically significant conflict* is 5, 6 or 7: P/LP against VUS or B/LB.
  - VUS vs B/LB (mask 3) is a non-medically significant conflict.

**Classification groups** (counted together, never broken out):
- P = p, p-lp (pathogenic low penetrance), era (established risk allele)
- LP = lp, lp-lp, lra (likely risk allele)
- VUS = vus, vus-h, vus-m, vus-l, ura (uncertain risk allele)

The term mapping is in [B `00-setup-translation-tables.sql#L174-L246`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql#L174-L246).

**Rank and top ranked group.**
- Rank comes from review status: 4 practice guideline, 3 expert panel, 1 criteria provided, 0 no assertion criteria, −3 flagged submission. See [B `00-setup-translation-tables.sql#L306-L330`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql#L306-L330).
- Like ClinVar's aggregate, a variant's state is read from its *top ranked group*: the non-flagged SCVs at its highest rank.
- Flagged SCVs (rank −3) never contribute.

**Outlier.**
- An SCV is an outlier when its tier is held by one third or fewer (≤ 0.333) of the **distinct submitters** in its rank group.
- The figures use it among variants whose top ranked group has a medically significant conflict.
- The share counts submitters, not SCVs. Code: [B `02-clinvar-sum-vsp-rank-group-proc.sql#L51-L55`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/02-clinvar-sum-vsp-rank-group-proc.sql#L51-L55), with percentages rounded to 3 decimals in [B `src/bq-utils.ts#L337-L353`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/src/bq-utils.ts#L337-L353).

**CvC annotations, reviews and batches.** Defined in [A `bigquery/curator/00-initialize-cvc-tables.sql`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql):
- Annotations come from the CvC annotation Google Sheet, copied into BigQuery.
- A batch's decision on an SCV is its latest annotation in that batch, `is_latest`: [#L146-L159](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql#L146-L159).
- Reviews marked Archive were corrected before submission and never count.
- A submission is valid (`valid_submission`) only when, on the batch's release, the SCV existed at the annotated version and had not been submitted at that version in an earlier batch: [#L211-L262](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql#L211-L262).
- A batch's `batch_release_date` is the ClinVar release current when it was finalized, set in [A `Review&Submit/Generate.js#L91-L108`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/Review%26Submit/Generate.js#L91-L108).

**Annotations left out of every figure.**
- `clinvar_ingest.manuscript_excluded_annotations` lists the discordance project's flags and removals: 597 annotations on 233 SCVs.
- For each SCV with a batch 129 "Discordance project retraction" removal, it holds every flagging candidate and removal annotated on or before that removal.
- Figures anti-join on `annotation_id`, so other CvC work on those SCVs still counts.
- The 88 other retracted gene-disease relationship flags count as ordinary retracted flags.
- Code: [A `00-excluded-scvs.sql#L63-L97`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/00-excluded-scvs.sql#L63-L97).

## Inputs that have no source in code

These inputs feed figures but aren't built by any script in either repository. The paper needs each one's source and date.

| Input | Used by | What is known | Needed |
| --- | --- | --- | --- |
| `clinvar_ingest.gencc_dsm_genes` (4,311 genes) | Figure 1B | A native BigQuery table created 2026-01-27, described only as the "GenCC gene list filtered to Definitive, Strong, and Moderate" | GenCC download date and file, and the filter applied |
| `clinvar_ingest.manuscript_clingen_gene_validity` | Figures 5 and 2C | Copied from the `Copy of Table 1` tab of the older manuscript figures sheet (`1aLk5SB7…`) by `refresh_manuscript_clingen_gene_validity`. The export has no date; its latest evaluation is 2026-02-05 | The ClinGen download date and source URL |
| `variation_tracker.report_gene` (VCEP gene-spec status) | Figure 2C | Copied from the `Report Gene List` tab of a Google Sheet (`1bADskBc…`) | Source and date of the VCEP status list |
| Figure 5 panel-to-domain map | Figure 5 | Drafted by Claude in `05-gdr-flags-by-domain.sql`; 8 panels are marked `needs_review` | Author confirmation |
| Community request responses, high-limited gene list | Figure 2C | Both input tables are still empty | Load both, then rerun 2C |

## Figure 1: ClinVar landscape

**Question.**
- **1A:** what share of ClinVar variants with a germline pathogenicity classification has one submission, concordant submissions, or each kind of conflict?
- **1B:** across GenCC Definitive/Strong/Moderate genes, what percentage of each gene's variants is in medically significant conflict, against its number of pathogenicity SCVs?

**Unit and time.** Variants (1B: per gene). A snapshot of ClinVar release 2026-11-08, pinned in the SQL views and in `FIGURE_RELEASE`.

**Method.**
1. Take the path SCVs in the release, drop flagged ones, and read each variant's top ranked group. Variants whose SCVs are all flagged have no aggregate and are left out (281).
2. Assign the variant state, first match wins:
   1. one SCV in the top group → 1 submission;
   2. mask 5/6/7 → P/LP vs VUS/B/LB;
   3. mask 3 → VUS vs B/LB;
   4. P with LP, or B with LB → confidence conflict;
   5. otherwise → concordant.
3. Split medically significant conflicts into 7 types. P vs LP is kept apart in two-tier conflicts, and every three-tier conflict is one type.
4. **1B gene set:** GenCC genes, matched to ClinVar genes on HGNC id, then to single-gene variants. Only genes with at least one non-flagged P/LP SCV are kept.
5. **1B rate:** variants with a medically significant conflict in the top group / variants with a non-flagged path SCV. The x-axis is SCVs on a log10 scale.
6. **Labels:** BRCA1, BRCA2 and TP53; then the 3 genes with the most conflict variants; the 3 highest rates among genes with ≥ 1,000 SCVs; and the 2 highest rates overall.
7. Figure 1 reads no CvC data, so the discordance project's SCVs stay in as ClinVar submissions. An audit view measures their effect.

**Statistics.** None.

**Code (A, `bigquery/curator/manuscript-figures/`).**
- [Variant state core `01-clinvar-landscape.sql#L120-L226`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/01-clinvar-landscape.sql#L120-L226)
- [Gene rates `#L250-L326`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/01-clinvar-landscape.sql#L250-L326)
- [Label rule `generate_figure1.py#L265-L279`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure1.py#L265-L279)
- Single-gene assignment: [B `04-single-gene-variation-proc.sql#L47-L580`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/04-single-gene-variation-proc.sql#L47-L580). Each variant gets at most one gene, chosen by 7 ordered rules; multi-gene variants are left out.

**Verification.**
- `generate_figure1.py` stops unless the panel totals equal the call-out view and the 7 conflict types add up to the medically significant total ([#L386-L393](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure1.py#L386-L393)).
- Every quoted count comes from `manuscript_figure1_callouts`.

**Open.** The source and date of `gencc_dsm_genes`.

## Figure 2C: Sources of reviewed SCVs

**Question.** Which source brought each variant CvC reviewed into the workflow?

**Unit and time.**
- SCVs (variants also reported). These are the same reviewed SCVs as Figure 3A: 28,009 SCVs on 20,880 variants.
- Batches through 2026-11-08.
- Each variant's sources are judged on the ClinVar release of its first CvC review, with two exceptions: VCEP status and ClinGen gene-disease relationships are current values, because there is no history for either.

**Method.** Each variant takes the first source that matches, in this order:
1. **Community request:** an SCV is on the request list. *This list is not loaded yet.*
2. **Intralaboratory conflict:** one submitter has path SCVs in the same rank with more than one tier.
3. **VCEP list:** a ClinSig outlier in a gene with an approved VCEP gene specification.
4. **ClinSig outlier:** an outlier SCV in a top ranked group with a medically significant conflict. See the shared definition: ≤ 1/3 of distinct submitters.
5. **Discordance genes:** a P/LP SCV in a gene whose ClinGen relationships are *all* Limited, No Known, Disputed or Refuted. Genes with any other relationship are left out ("Mixed-GDR"), as are high-limited genes (*not loaded yet*).
6. **Other.**

**Statistics.** None.

**Code (A2).**
- [`02c-review-sources.sql#L50-L353`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/bigquery/curator/manuscript-figures/02c-review-sources.sql#L50-L353)
  - [intralab `#L148-L162`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/bigquery/curator/manuscript-figures/02c-review-sources.sql#L148-L162)
  - [outlier `#L164-L185`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/bigquery/curator/manuscript-figures/02c-review-sources.sql#L164-L185)
  - [priority `#L286-L301`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/bigquery/curator/manuscript-figures/02c-review-sources.sql#L286-L301)
- [`generate_figure2.py#L265-L284`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/bigquery/curator/manuscript-figures/generate_figure2.py#L265-L284)

**Verification.**
- The bars, the detail view and Figure 3A all total 28,009 / 20,880.
- 97% of reviewed SCVs still on the Outliers worklist land in the Outlier or VCEP bars.

**Open.**
- Two inputs are still empty, so the counts are provisional.
- Branch `feat/manuscript-figure2` predates main's annotation-level exclusion. Its copy of `03ab` is stale, but 2C reads the deployed (main) version. Merge main into the branch before citing.
- The intralab rule copies a sheet rule (`self_conflicting_vcv_as_of`) that was not found in either repo, so the two are not proven equivalent.
- A variant's first review can come from a superseded, non-archived annotation.

## Figures 3A and 3B: Review outcomes and reasons

**Question.**
- **3A:** of the SCVs and variants CvC reviewed, how many were submitted to ClinVar as flagging candidates?
- **3B:** what reason did CvC give for each submitted SCV?

**Unit and time.**
- SCVs, each counted once, and variants. This is CvC's cumulative work, not a snapshot of flags.
- Batches 101–138, through 2026-11-08 (submitted 2023-09-07 to 2026-10-30).

**Method.**
1. Drop excluded annotations first.
2. Each batch's decision is its latest annotation. The SCV's final review is its latest non-Archive batch decision.
3. Outcomes:
   - **Flagging candidate submitted:** at least one valid flagging candidate submission, even if the flag was later retracted or re-reviewed as no change.
   - **No change:** otherwise, when the final action is no change.
   - **Flagging candidate not submitted:** otherwise, when the final action is flagging candidate.
4. A variant takes its SCVs' first outcome in that order.
5. **3B:** each submitted SCV takes the reason from its latest valid submission. Every reason string is its own bar, and a missing reason becomes Other.

**Statistics.** None.

**Code (A).**
- [`03ab-review-outcomes-and-reasons.sql#L82-L222`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03ab-review-outcomes-and-reasons.sql#L82-L222) (outcome CASE at #L195-L205)
- [latest valid submission per SCV `#L141-L153`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03ab-review-outcomes-and-reasons.sql#L141-L153)
- [3B reasons view `#L330-L349`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03ab-review-outcomes-and-reasons.sql#L330-L349)
- [`generate_figure3ab.py#L96-L104`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3ab.py#L96-L104) (variant priority)

**Verification.**
- The generator stops on any unexpected outcome.
- The sheet has extracts of the outcomes, detail, reasons and excluded-SCV views.

**Open.** The README says "not submitted" needs an OK or Fixed review; the code only requires a final review that isn't Archive. The two agree only if no other review statuses exist.

## Figure 3C: Molecular consequence

**Question.** Do the variants currently flagged through CvC have a different mix of molecular consequences from ClinVar's pathogenicity-assessed variants overall?

**Unit and time.**
- Variants, in a snapshot of release 2026-11-08.
- *All ClinVar:* every variant with a path SCV (4,455,922).
- *CvC-flagged:* the subset with an SCV that is flagged in the release, carries a ClinGen flag comment, and was submitted by CvC as a flagging candidate by then (2,020).

**Method.**
1. One consequence per variant, from MANE Select HGVS: the first term of the consequence label, and for variants with several MANE Select rows, the most severe.
2. Five groups: predicted LOF (nonsense, frameshift, splice donor/acceptor), missense, inframe indels, UTR/intronic, and other (everything else, including no MANE Select).
3. CvC flags are matched on SCV accession. Excluded annotations are left out.

**Statistics (custom code, written with Claude).** For each consequence group:
- **Size of the difference:** flagged % minus the All ClinVar %, treating the ClinVar share as a fixed baseline.
- **95% CI:** a Wilson score interval on the flagged proportion, minus the baseline.
- **p value:** a two-sided exact binomial test against the baseline proportion, Holm-adjusted across the 5 groups.
- **Overall test:** chi-square goodness of fit, 4 df, with a closed-form upper tail.
- **Also computed, not drawn:** odds ratios for flagged versus all other variants, with a Wald CI; Fisher's exact test (two-sided, summing table probabilities ≤ the observed one); a chi-square test of independence.
- **Results:** all per-group p < 0.001; goodness of fit χ² = 730.2.

**Limitations.** Flagged variants are selected, not sampled. Variants in the same gene or curation list are not independent, so p values may overstate certainty.

**Code (A).**
- [Statistics `generate_figure3.py#L63-L180`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L63-L180)
  - [Fisher `#L74-L85`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L74-L85)
  - [binomial `#L88-L93`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L88-L93)
  - [Holm `#L96-L103`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L96-L103)
  - [chi-square tail `#L106-L120`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L106-L120)
  - [Wilson `#L123-L128`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L123-L128)
  - [per-group statistics `#L131-L164`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L131-L164)
  - [overall tests `#L167-L180`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py#L167-L180)
- [Consequence groups `03-flagged-scv-by-consequence.sql#L150-L195`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03-flagged-scv-by-consequence.sql#L150-L195)
- [CvC and flag-source matching `#L196-L240`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03-flagged-scv-by-consequence.sql#L196-L240)

**Verification.** The Figure 3 sheet's `Figure 3C statistics` tab recomputes every value with spreadsheet formulas from the same counts, independently of the Python code.

## Figure 4: Outcomes at the point of submission

**Question.** What would each CvC batch's flagging candidates do to the variant's ClinVar aggregate classification, at the point they were submitted?

**Unit and time.**
- Variants.
- Each batch is judged on its own ClinVar release (`batch_release_date`), using only that batch's flagging candidates. Batches through 2026-11-08.

**Method.**
1. **Batch decision:** the latest annotation per batch and SCV. Archive reviews and excluded annotations are dropped. A no change annotated after a flag the same batch submitted is ignored.
2. **Valid flags:** the decision is still flagging candidate, the SCV is a path SCV on the batch release, and the submission is valid.
3. **Before and after:** take the path SCVs with rank ≥ 0 on the batch release, and remove only that batch's flags, matched on SCV id and version.
   - Each rank group's tier mask is computed before and after.
   - *Before* is the highest group.
   - *After* is the highest group with SCVs left.
4. **Outcome:** the first of 11 ordered rules, covering resolved, reduced, removed, top rank not flagged, exposed at a lower rank and so on.
   - These roll up to 4A's categories: Conflict resolved, Conflict reduced, Classification removed, and Classification unchanged (with or without flags).
   - A variant flagged in several batches keeps its strongest outcome.
5. Retracted flags still count, because the figure shows the point of submission.
6. **4B:** the starting conflict → the state after, for variants that left their conflict state.

**Statistics.** None.

**Code (A, `04-conflict-resolution-outcomes.sql`).**
- [batch decision `#L138-L173`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/04-conflict-resolution-outcomes.sql#L138-L173)
- [valid flags `#L186-L232`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/04-conflict-resolution-outcomes.sql#L186-L232)
- [before/after `#L256-L331`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/04-conflict-resolution-outcomes.sql#L256-L331)
- [outcome rules `#L337-L349`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/04-conflict-resolution-outcomes.sql#L337-L349)
- [strongest outcome `#L353-L373`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/04-conflict-resolution-outcomes.sql#L353-L373)
- [4A/4B mapping `#L420-L470`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/04-conflict-resolution-outcomes.sql#L420-L470)

**Verification.**
- A query confirmed that none of the 597 excluded annotations reaches any decision, flag or retraction.
- The generator stops on an unplaced Sankey source.

**Open.** The outcome detail `no contributing scv flagged` exists in the code (#L338) but is not described in the README. It is counted under Classification unchanged.

## Figure 5: Flags in genes with insufficient gene-disease evidence

**Question.** In which clinical domains, and at which ClinGen validity level, are the SCVs CvC flagged with the reason "P/LP classification for a variant in a gene with insufficient evidence for a gene-disease relationship"?

**Unit and time.**
- SCVs.
- Flags from batches through 2026-11-08, with ClinVar state read on release 2026-11-08.
- Only flags not retracted and flagged in ClinVar on that release are drawn.

**Method.**
1. Valid, non-Archive, latest-in-batch flagging candidates with that reason. Excluded annotations are dropped.
2. **Level:** a keyword in the curator's note, first match wins: "limited", "disput", "refut", "no known". Otherwise, the gene's single low-evidence ClinGen level. Otherwise, Not recorded.
3. **Gene:** from the single-gene table, matched to the ClinGen export on HGNC id.
4. **Domain:** from the expert panel of the gene's ClinGen relationship.
   - Relationships at the same level are preferred, then any low-evidence relationship, then any relationship.
   - The most recently evaluated wins.
   - Panels map to domains through a hand-made table.
5. **Retracted:** a later remove flagged submission on the same SCV.

**Statistics.** None.

**Code (A, `05-gdr-flags-by-domain.sql`).**
- [ClinGen export parsing `#L103-L137`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql#L103-L137)
- [panel → domain map `#L140-L201`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql#L140-L201)
- [flags and note level `#L223-L248`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql#L223-L248)
- [level `#L285-L307`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql#L285-L307)
- [domain `#L311-L339`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql#L311-L339)
- [retracted and shown `#L341-L410`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql#L341-L410)

**Verification.**
- Bar totals match the README (153 shown SCVs in 11 domains).
- 15 call-outs are reproducible from `manuscript_figure5_callouts_view`.

**Open.**
- The domain map is an unconfirmed draft, with 8 panels marked `needs_review`.
- The ClinGen export is undated.
- The README doesn't describe the note-keyword rule. It also counts 16 domains including Somatic Cancer, but the code has 15.
- The gene comes from the latest single-gene row, not the one current at the cutoff.

## Figure 6: Reasons conflicts resolved

**Question.** Why do ClinVar conflicts stop being conflicts, and how often is a flagged submission the reason? This covers all of ClinVar, not only variants CvC reviewed.

**Unit and time.**
- **Resolution events, over time:** each is counted in the monthly release where the conflict stopped, so a variant that resolves twice counts twice.
- **Releases:** the first ClinVar release of each month, 2023-08 to 2026-11 (release 2026-11-08), each compared with the previous month's first release.
- This is not a snapshot: resolutions that later return to conflict still count.

**Method.**
1. **In conflict:** ClinVar's aggregate says "Conflicting" **and** a path rank group has mask 3/5/6/7. The highest-ranked conflicting group is used.
2. **Resolved:** in conflict last month and not this month. A medically significant conflict that becomes VUS vs B/LB is "modified", not resolved.
3. **One reason per resolution,** first match wins: expert panel submission added, single submitter withdrawn, 1 star added to a 0 star conflict, rank changed, flagged, removed, rank lowered, reclassified, outlier reclassified.
   - Context reasons (single submitter withdrawn, rank changed, outlier reclassified) map to the SCV change behind them.
   - Fallbacks come from the SCV change table: flagged, a higher-ranked SCV added, or **rank raised**.
4. **Flagged through CvC:** a flagged reason SCV has a valid CvC flagging candidate submitted on or before the release, matched on accession. Otherwise it is flagged outside CvC (NCBI or ClinGen, read from the flag comment). The figure shows both in one bar and footnotes the split.
5. Resolutions credited only to excluded annotations are dropped (4).

**Statistics.** None.

**Code.**
- Figure SQL (A, `06-conflict-resolution-reasons.sql`):
  - [resolved events `#L129-L155`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/06-conflict-resolution-reasons.sql#L129-L155)
  - [fallback `#L157-L184`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/06-conflict-resolution-reasons.sql#L157-L184)
  - [reason mapping `#L186-L214`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/06-conflict-resolution-reasons.sql#L186-L214)
  - [CvC candidates `#L236-L247`](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/06-conflict-resolution-reasons.sql#L236-L247)
- Upstream monthly conflict pipeline (B, `scripts/conflict-resolution-analysis/`, **written with Claude Opus 4.5**):
  - [monthly conflicts `01-get-monthly-conflicts.sql#L159-L208`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/01-get-monthly-conflicts.sql#L159-L208)
  - [resolved `02-monthly-conflict-changes.sql#L151-L201`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/02-monthly-conflict-changes.sql#L151-L201)
  - [contributing SCVs `04-monthly-conflict-scv-snapshots.sql#L140-L238`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/04-monthly-conflict-scv-snapshots.sql#L140-L238)
  - [SCV changes `05-monthly-conflict-scv-changes.sql#L179-L540`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/05-monthly-conflict-scv-changes.sql#L179-L540)
  - [primary reason `06-resolution-modification-analytics.sql#L183-L226`](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/06-resolution-modification-analytics.sql#L183-L226)
  - These tables are rebuilt only when `00-run-all-analytics.sh` is run by hand.

**Verification.**
- Running the function with no exclusion returns 19,507 resolutions; the deployed one returns 19,503, with every column identical.
- The generator stops on an unplaced reason.

**Open.**
- Figure 6's test for a CvC candidate is looser than Figure 4's. It doesn't require the latest non-Archive batch decision or a path SCV on the release, and retracted candidates still credit CvC. The size of the effect has not been measured.
- The SQL comment says "the same test Figure 4 uses", which isn't accurate.

## AI provenance by file

This table was generated by `python3 ai_provenance.py` at the commits above.
- **Commits:** the commits that touched the file up to the pinned commit.
- **With a Claude trailer:** how many of them name Claude as co-author.
- **Repo labels:** "curator" is Repo A, "ingest" is Repo B.

#### Figure 1

| File | Commits | With a Claude trailer | Models named | Last change |
| --- | ---: | ---: | --- | --- |
| [01-clinvar-landscape.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/01-clinvar-landscape.sql) (curator) | 2 | 2 | Claude Opus 4.8 (1M context), Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [generate_figure1.py](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure1.py) (curator) | 1 | 1 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [00-setup-temporal-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/00-setup-temporal-tables.sql) (ingest) | 11 | 1 | Claude Opus 4.6 (1M context) | 2026-10-20 |
| [09-clinvar-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/09-clinvar-scvs-proc.sql) (ingest) | 8 | 2 | Claude Opus 4.6, Claude Opus 4.6 (1M context) | 2026-07-02 |
| [03-scv-summary-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/03-scv-summary-proc.sql) (ingest) | 12 | 1 | Claude Opus 4.6 | 2026-07-02 |
| [00-setup-translation-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql) (ingest) | 16 | 2 | Claude Opus 4.5, Claude Opus 4.6 | 2026-11-25 |
| [schema-table-functions-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/general/schema-table-functions-proc.sql) (ingest) | 8 | 4 | Claude Opus 4.5, Claude Opus 4.8 (1M context), Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-12-08 |
| [01-clinvar-genes-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/01-clinvar-genes-proc.sql) (ingest) | 6 | 0 | none | 2025-06-25 |
| [02-clinvar-single-gene-variations-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/02-clinvar-single-gene-variations-proc.sql) (ingest) | 5 | 0 | none | 2026-10-20 |
| [04-single-gene-variation-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/04-single-gene-variation-proc.sql) (ingest) | 7 | 3 | Claude Opus 5.5 | 2026-10-20 |

#### Figure 2C

| File | Commits | With a Claude trailer | Models named | Last change |
| --- | ---: | ---: | --- | --- |
| [02c-review-sources.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/bigquery/curator/manuscript-figures/02c-review-sources.sql) (curator) | 2 | 2 | Claude Opus 5.5 (1M context) | 2026-11-19 |
| [generate_figure2.py](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/c592d2eb65b897e2ae989d1e73cdccc703795dd0/bigquery/curator/manuscript-figures/generate_figure2.py) (curator) | 2 | 2 | Claude Opus 5.5 (1M context) | 2026-11-19 |
| [03ab-review-outcomes-and-reasons.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03ab-review-outcomes-and-reasons.sql) (curator) | 2 | 2 | Claude Opus 5.5 | 2026-11-19 |
| [05-gdr-flags-by-domain.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql) (curator) | 1 | 1 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [00-initialize-cvc-tables.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql) (curator) | 1 | 1 | Claude Opus 4.8 (1M context) | 2026-08-06 |
| [Generate.js](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/Review%26Submit/Generate.js) (curator) | 1 | 1 | Claude Opus 4.6 (1M context) | 2026-06-18 |
| [00-excluded-scvs.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/00-excluded-scvs.sql) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [00-setup-temporal-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/00-setup-temporal-tables.sql) (ingest) | 11 | 1 | Claude Opus 4.6 (1M context) | 2026-10-20 |
| [09-clinvar-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/09-clinvar-scvs-proc.sql) (ingest) | 8 | 2 | Claude Opus 4.6, Claude Opus 4.6 (1M context) | 2026-07-02 |
| [03-scv-summary-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/03-scv-summary-proc.sql) (ingest) | 12 | 1 | Claude Opus 4.6 | 2026-07-02 |
| [00-setup-translation-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql) (ingest) | 16 | 2 | Claude Opus 4.5, Claude Opus 4.6 | 2026-11-25 |
| [schema-table-functions-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/general/schema-table-functions-proc.sql) (ingest) | 8 | 4 | Claude Opus 4.5, Claude Opus 4.8 (1M context), Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-12-08 |
| [01-clinvar-sum-variation-scv-change-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/01-clinvar-sum-variation-scv-change-proc.sql) (ingest) | 4 | 1 | Claude Opus 5.5 | 2026-10-20 |
| [02-clinvar-sum-vsp-rank-group-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/02-clinvar-sum-vsp-rank-group-proc.sql) (ingest) | 4 | 0 | none | 2026-07-02 |
| [03-clinvar-sum-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/03-clinvar-sum-scvs-proc.sql) (ingest) | 4 | 0 | none | 2026-07-02 |
| [05-clinvar-sum-vsp-top-rank-group-change-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/05-clinvar-sum-vsp-top-rank-group-change-proc.sql) (ingest) | 4 | 0 | none | 2026-07-02 |
| [bq-utils.ts](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/src/bq-utils.ts) (ingest) | 24 | 2 | Claude | 2026-04-10 |
| [04-clinvar-variations-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/04-clinvar-variations-proc.sql) (ingest) | 5 | 0 | none | 2025-06-25 |
| [report_gene_ext.def](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/external-table-setup/report_gene_ext.def) (ingest) | 3 | 1 | Claude Opus 4.5 | 2026-02-27 |
| [refresh-external-table-copies-proc](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/external-table-setup/refresh-external-table-copies-proc) (ingest) | 1 | 1 | Claude Opus 4.5 | 2026-02-27 |

#### Figures 3A and 3B

| File | Commits | With a Claude trailer | Models named | Last change |
| --- | ---: | ---: | --- | --- |
| [03ab-review-outcomes-and-reasons.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03ab-review-outcomes-and-reasons.sql) (curator) | 2 | 2 | Claude Opus 5.5 | 2026-11-19 |
| [generate_figure3ab.py](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3ab.py) (curator) | 2 | 2 | Claude Opus 5.5 | 2026-11-19 |
| [00-initialize-cvc-tables.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql) (curator) | 1 | 1 | Claude Opus 4.8 (1M context) | 2026-08-06 |
| [Generate.js](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/Review%26Submit/Generate.js) (curator) | 1 | 1 | Claude Opus 4.6 (1M context) | 2026-06-18 |
| [00-excluded-scvs.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/00-excluded-scvs.sql) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [00-setup-temporal-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/00-setup-temporal-tables.sql) (ingest) | 11 | 1 | Claude Opus 4.6 (1M context) | 2026-10-20 |
| [09-clinvar-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/09-clinvar-scvs-proc.sql) (ingest) | 8 | 2 | Claude Opus 4.6, Claude Opus 4.6 (1M context) | 2026-07-02 |
| [03-scv-summary-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/03-scv-summary-proc.sql) (ingest) | 12 | 1 | Claude Opus 4.6 | 2026-07-02 |
| [00-setup-translation-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql) (ingest) | 16 | 2 | Claude Opus 4.5, Claude Opus 4.6 | 2026-11-25 |
| [schema-table-functions-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/general/schema-table-functions-proc.sql) (ingest) | 8 | 4 | Claude Opus 4.5, Claude Opus 4.8 (1M context), Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-12-08 |

#### Figure 3C

| File | Commits | With a Claude trailer | Models named | Last change |
| --- | ---: | ---: | --- | --- |
| [03-flagged-scv-by-consequence.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/03-flagged-scv-by-consequence.sql) (curator) | 4 | 4 | Claude Opus 4.8 (1M context), Claude Opus 5.5 | 2026-11-19 |
| [generate_figure3.py](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure3.py) (curator) | 3 | 3 | Claude Opus 5.5 | 2026-11-19 |
| [00-initialize-cvc-tables.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql) (curator) | 1 | 1 | Claude Opus 4.8 (1M context) | 2026-08-06 |
| [Generate.js](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/Review%26Submit/Generate.js) (curator) | 1 | 1 | Claude Opus 4.6 (1M context) | 2026-06-18 |
| [00-excluded-scvs.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/00-excluded-scvs.sql) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |

#### Figure 4

| File | Commits | With a Claude trailer | Models named | Last change |
| --- | ---: | ---: | --- | --- |
| [04-conflict-resolution-outcomes.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/04-conflict-resolution-outcomes.sql) (curator) | 3 | 3 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-19 |
| [generate_figure4.py](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure4.py) (curator) | 3 | 3 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-19 |
| [00-initialize-cvc-tables.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql) (curator) | 1 | 1 | Claude Opus 4.8 (1M context) | 2026-08-06 |
| [Generate.js](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/Review%26Submit/Generate.js) (curator) | 1 | 1 | Claude Opus 4.6 (1M context) | 2026-06-18 |
| [00-excluded-scvs.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/00-excluded-scvs.sql) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [00-setup-temporal-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/00-setup-temporal-tables.sql) (ingest) | 11 | 1 | Claude Opus 4.6 (1M context) | 2026-10-20 |
| [09-clinvar-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/09-clinvar-scvs-proc.sql) (ingest) | 8 | 2 | Claude Opus 4.6, Claude Opus 4.6 (1M context) | 2026-07-02 |
| [03-scv-summary-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/03-scv-summary-proc.sql) (ingest) | 12 | 1 | Claude Opus 4.6 | 2026-07-02 |
| [00-setup-translation-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql) (ingest) | 16 | 2 | Claude Opus 4.5, Claude Opus 4.6 | 2026-11-25 |
| [schema-table-functions-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/general/schema-table-functions-proc.sql) (ingest) | 8 | 4 | Claude Opus 4.5, Claude Opus 4.8 (1M context), Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-12-08 |

#### Figure 5

| File | Commits | With a Claude trailer | Models named | Last change |
| --- | ---: | ---: | --- | --- |
| [05-gdr-flags-by-domain.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/05-gdr-flags-by-domain.sql) (curator) | 1 | 1 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [generate_figure5.py](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure5.py) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-19 |
| [00-initialize-cvc-tables.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql) (curator) | 1 | 1 | Claude Opus 4.8 (1M context) | 2026-08-06 |
| [Generate.js](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/Review%26Submit/Generate.js) (curator) | 1 | 1 | Claude Opus 4.6 (1M context) | 2026-06-18 |
| [00-excluded-scvs.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/00-excluded-scvs.sql) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [00-setup-temporal-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/00-setup-temporal-tables.sql) (ingest) | 11 | 1 | Claude Opus 4.6 (1M context) | 2026-10-20 |
| [09-clinvar-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/09-clinvar-scvs-proc.sql) (ingest) | 8 | 2 | Claude Opus 4.6, Claude Opus 4.6 (1M context) | 2026-07-02 |
| [03-scv-summary-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/03-scv-summary-proc.sql) (ingest) | 12 | 1 | Claude Opus 4.6 | 2026-07-02 |
| [00-setup-translation-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql) (ingest) | 16 | 2 | Claude Opus 4.5, Claude Opus 4.6 | 2026-11-25 |
| [schema-table-functions-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/general/schema-table-functions-proc.sql) (ingest) | 8 | 4 | Claude Opus 4.5, Claude Opus 4.8 (1M context), Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-12-08 |
| [01-clinvar-genes-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/01-clinvar-genes-proc.sql) (ingest) | 6 | 0 | none | 2025-06-25 |
| [02-clinvar-single-gene-variations-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/02-clinvar-single-gene-variations-proc.sql) (ingest) | 5 | 0 | none | 2026-10-20 |
| [04-single-gene-variation-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/04-single-gene-variation-proc.sql) (ingest) | 7 | 3 | Claude Opus 5.5 | 2026-10-20 |

#### Figure 6

| File | Commits | With a Claude trailer | Models named | Last change |
| --- | ---: | ---: | --- | --- |
| [06-conflict-resolution-reasons.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/06-conflict-resolution-reasons.sql) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-19 |
| [generate_figure6.py](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/generate_figure6.py) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-19 |
| [00-initialize-cvc-tables.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/00-initialize-cvc-tables.sql) (curator) | 1 | 1 | Claude Opus 4.8 (1M context) | 2026-08-06 |
| [Generate.js](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/Review%26Submit/Generate.js) (curator) | 1 | 1 | Claude Opus 4.6 (1M context) | 2026-06-18 |
| [00-excluded-scvs.sql](https://github.com/clingen-data-model/clinvar-curation-input-tool/blob/bfe55db8fcb303abefad66b7b9999da41d9e5f69/bigquery/curator/manuscript-figures/00-excluded-scvs.sql) (curator) | 2 | 2 | Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-11-12 |
| [00-setup-temporal-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/00-setup-temporal-tables.sql) (ingest) | 11 | 1 | Claude Opus 4.6 (1M context) | 2026-10-20 |
| [09-clinvar-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/09-clinvar-scvs-proc.sql) (ingest) | 8 | 2 | Claude Opus 4.6, Claude Opus 4.6 (1M context) | 2026-07-02 |
| [03-scv-summary-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/03-scv-summary-proc.sql) (ingest) | 12 | 1 | Claude Opus 4.6 | 2026-07-02 |
| [00-setup-translation-tables.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/dataset-preparation/00-setup-translation-tables.sql) (ingest) | 16 | 2 | Claude Opus 4.5, Claude Opus 4.6 | 2026-11-25 |
| [schema-table-functions-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/general/schema-table-functions-proc.sql) (ingest) | 8 | 4 | Claude Opus 4.5, Claude Opus 4.8 (1M context), Claude Opus 5.5, Claude Opus 5.5 (1M context) | 2026-12-08 |
| [01-clinvar-sum-variation-scv-change-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/01-clinvar-sum-variation-scv-change-proc.sql) (ingest) | 4 | 1 | Claude Opus 5.5 | 2026-10-20 |
| [02-clinvar-sum-vsp-rank-group-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/02-clinvar-sum-vsp-rank-group-proc.sql) (ingest) | 4 | 0 | none | 2026-07-02 |
| [03-clinvar-sum-scvs-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/03-clinvar-sum-scvs-proc.sql) (ingest) | 4 | 0 | none | 2026-07-02 |
| [05-clinvar-sum-vsp-top-rank-group-change-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-summation/05-clinvar-sum-vsp-top-rank-group-change-proc.sql) (ingest) | 4 | 0 | none | 2026-07-02 |
| [bq-utils.ts](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/src/bq-utils.ts) (ingest) | 24 | 2 | Claude | 2026-04-10 |
| [06-clinvar-vcv-classifications-proc.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/temporal-data-collection/06-clinvar-vcv-classifications-proc.sql) (ingest) | 6 | 1 | Claude Opus 4.6 | 2026-03-31 |
| [00-run-all-analytics.sh](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/00-run-all-analytics.sh) (ingest) | 1 | 1 | Claude Opus 4.5 | 2025-12-27 |
| [01-get-monthly-conflicts.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/01-get-monthly-conflicts.sql) (ingest) | 3 | 2 | Claude Opus 4.5 | 2026-07-02 |
| [02-monthly-conflict-changes.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/02-monthly-conflict-changes.sql) (ingest) | 2 | 2 | Claude Opus 4.5 | 2025-12-29 |
| [04-monthly-conflict-scv-snapshots.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/04-monthly-conflict-scv-snapshots.sql) (ingest) | 3 | 2 | Claude Opus 4.5 | 2026-07-02 |
| [05-monthly-conflict-scv-changes.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/05-monthly-conflict-scv-changes.sql) (ingest) | 2 | 2 | Claude Opus 4.5 | 2025-12-29 |
| [06-resolution-modification-analytics.sql](https://github.com/clingen-data-model/clinvar-ingest-bq-tools/blob/2b73741dc0724663669000ed22c3cf8548cae267/scripts/conflict-resolution-analysis/06-resolution-modification-analytics.sql) (ingest) | 2 | 2 | Claude Opus 4.5 | 2025-12-29 |

## Citing the code at submission

This repository is archived on Zenodo. Release `manuscript-figures-v1` (21 December 2026, commit `b7c7ba8`) has DOI [10.5281/zenodo.25493068](https://doi.org/10.5281/zenodo.25493068); the concept DOI [10.5281/zenodo.25493067](https://doi.org/10.5281/zenodo.25493067) always resolves to the newest version. clinvar-ingest-bq-tools is cited by its GitHub link at the pinned commit. `.zenodo.json` at the repository root sets the Zenodo record's title, author and license.

1. With the Zenodo GitHub integration switched on for this repository, every GitHub release gets a version DOI, and all versions share one concept DOI.
2. Merge the figure PRs (#192, #193), then publish a release from the commit the final figures were drawn from, for example `manuscript-figures-v1`. Mark it not latest, so the extension's own releases (3.x) stay the latest.
3. Move `PINS` in `ai_provenance.py` and the commit table above to that tag, then rerun the script and the figure generators.
4. Cite the release's version DOI in the paper's Code Availability statement and the AI disclosure.
