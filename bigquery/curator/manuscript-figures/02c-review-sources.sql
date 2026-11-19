-- ============================================================================
-- Script: 02c-review-sources.sql
--
-- Description:
--   Where the SCVs that CvC reviewed came from, the input to manuscript
--   Figure 2C ("Sources of workflow for the CvC Project"). Each reviewed SCV is
--   given one source: the first one its variant matches, in the priority order
--   below, at the ClinVar release in which CvC first reviewed the variant.
--
--   Running this script creates the input tables (if missing), a table function
--   and the views behind the Figure 2 sheet. It reads ClinVar and CvC data and
--   changes none of it.
--     bq query --use_legacy_sql=false < 02c-review-sources.sql
--   generate_figure2.py then reads the pinned views and draws Figure 2C.
--   Run 00-excluded-scvs.sql and 03ab-review-outcomes-and-reasons.sql first.
--
-- Table function (NULL means through the latest batch):
--   clinvar_ingest.manuscript_figure2c_scv_sources(as_of_date DATE)
--   One row per reviewed SCV, with every source its variant matched, the source
--   it is counted in, and the gene and release the sources were judged on.
--
-- Views, pinned to ClinVar release 2026-11-08, the date of Figures 1 and 3,
-- because a view cannot take a parameter. To move the figure, change the DATE
-- literal in manuscript_figure2c_scv_sources_view and rerun this script:
--   clinvar_ingest.manuscript_figure2c_scv_sources_view (pinned)
--   clinvar_ingest.manuscript_figure2c_sources_view     one row per bar
--   clinvar_ingest.manuscript_figure2c_detail_view      every combination of
--                                                       matched sources
--
-- Input tables, loaded from sheets the user named (see README, Figure 2):
--   clinvar_ingest.manuscript_figure2c_community_requests
--     One row per SCV named in the ClinGen Curation of ClinVar Request for
--     Review form. An SCV requested more than once is one row.
--   clinvar_ingest.manuscript_figure2c_high_limited_genes
--     Genes whose Limited GDR is a "high limited" one. Their variants do not
--     count as discordance project variants.
--
-- Scope:
--   The SCVs Figure 3A counts as reviewed (manuscript_figure3ab_scv_outcomes,
--   in_scope), so the two figures share one total. That is, germline
--   pathogenicity SCVs (proposition_type = 'path', read from the annotated
--   version) that CvC reviewed: an annotation in a batch finalized on or before the cutoff, with
--   a review status other than Archive (archived annotations were corrected
--   before submission). Annotations listed in
--   clinvar_ingest.manuscript_excluded_annotations (the discordance project
--   retraction's flags and removals) are anti-joined on annotation_id, so they
--   neither add SCVs nor move a variant's first review date. Other CvC work on
--   the same SCVs still counts.
--
-- Sources, in priority order. Each is judged per variant at the release of its
-- first CvC review (the earliest annotation_release_date of its reviewed SCVs):
--   1 Community requests        - any of the variant's SCVs is in the Request
--                                 for Review form.
--   2 Intralaboratory conflicts - one submitter has germline pathogenicity
--                                 SCVs on the variant, in the same rank, with
--                                 different clinical significance tiers (P/LP,
--                                 VUS, B/LB): the rule behind the ClinVar Self
--                                 Conflicting SCVs sheet
--                                 (clinvar_ingest.self_conflicting_vcv_as_of).
--   3 Variants on VCEP lists    - a ClinSig outlier (rule 4) in a gene whose
--                                 VCEP gene specification is approved: column Q
--                                 of the Outliers tab of the ClinVar ClinSig
--                                 Outliers sheet (variation_tracker.report_gene).
--   4 ClinSig outliers          - an SCV in the variant's top ranked group whose
--                                 classification makes up a third or less of
--                                 that group, when the group has a medically
--                                 significant conflict: the rule behind the
--                                 Outliers tab (clinvar_curator.cvc_outlier_clinsig).
--   5 Discordance project genes - the variant has a P/LP SCV, and every ClinGen
--                                 GDR for its gene is Limited, No Known Disease
--                                 Relationship, Disputed or Refuted, and the gene
--                                 is not in the high limited list.
--   6 Other                     - none of the above. sources_matched still
--                                 names two audit groups that never decide a
--                                 source: Mixed-GDR gene (a P/LP variant in a
--                                 gene with an insufficient GDR and a Moderate+
--                                 one, which the discordance project reviewed
--                                 but the user took out of its source) and
--                                 VCEP gene, not outlier.
--   VCEP lists come before ClinSig outliers because every VCEP list variant is
--   also an outlier (user decision, 2026-11-19).
--
--   VCEP status and GDRs are today's, not as of the review: ClinVar history has
--   them for neither.
-- ============================================================================

CREATE TABLE IF NOT EXISTS `clinvar_ingest.manuscript_figure2c_community_requests` (
  scv_id STRING NOT NULL OPTIONS (description = 'SCV accession without version'),
  first_requested DATE OPTIONS (description = 'Earliest form response naming the SCV'),
  responses INT64 OPTIONS (description = 'Form responses naming the SCV')
)
OPTIONS (description = 'Figure 2C: SCVs named in the ClinGen Curation of ClinVar Request for Review form, one row per SCV');

CREATE TABLE IF NOT EXISTS `clinvar_ingest.manuscript_figure2c_high_limited_genes` (
  gene_symbol STRING NOT NULL,
  note STRING
)
OPTIONS (description = 'Figure 2C: genes with a high limited GDR, left out of the discordance project source');

CREATE OR REPLACE TABLE FUNCTION `clinvar_ingest.manuscript_figure2c_scv_sources`(as_of_date DATE) AS (

WITH cutoff AS (
  SELECT COALESCE(as_of_date, MAX(batch_end_date)) AS as_of
  FROM `clinvar_curator.cvc_clinvar_batches`
),

-- Reviewed annotations: in a finalized batch, not archived, not left out.
reviewed AS (
  SELECT av.scv_id, av.scv_ver, av.variation_id, av.annotation_release_date
  FROM `clinvar_curator.cvc_annotations_view` av
  JOIN cutoff
    ON av.batch_date <= cutoff.as_of
  LEFT JOIN `clinvar_ingest.manuscript_excluded_annotations` x
    ON x.annotation_id = av.annotation_id
  WHERE av.is_reviewed
    AND av.review_status != 'Archive'
    AND x.annotation_id IS NULL
),

-- The SCVs Figure 3A counts as reviewed, so both figures share one total:
-- germline pathogenicity by the annotated version, each SCV once.
reviewed_scvs AS (
  SELECT
    f.scv_id,
    f.variation_id,
    MIN(r.annotation_release_date) AS first_review_release
  FROM `clinvar_ingest.manuscript_figure3ab_scv_outcomes`(as_of_date) f
  JOIN reviewed r
    ON r.scv_id = f.scv_id
  WHERE f.in_scope
  GROUP BY f.scv_id, f.variation_id
),

-- Each variant's sources are judged at the release of its first review.
variants AS (
  SELECT variation_id, MIN(first_review_release) AS rel
  FROM reviewed_scvs
  GROUP BY variation_id
),

community AS (
  SELECT DISTINCT rs.variation_id
  FROM reviewed_scvs rs
  JOIN `clinvar_ingest.manuscript_figure2c_community_requests` cr
    ON cr.scv_id = rs.scv_id
),

intralab AS (
  SELECT DISTINCT variation_id
  FROM (
    SELECT v.variation_id, o.submitter_id, o.rank
    FROM variants v
    JOIN `clinvar_ingest.clinvar_scvs` o
      ON o.variation_id = v.variation_id
      AND v.rel BETWEEN o.start_release_date AND o.end_release_date
      AND (o.deleted_release_date IS NULL OR o.deleted_release_date >= v.rel)
      AND o.rank >= 0
      AND o.proposition_type = 'path'
    GROUP BY v.variation_id, o.submitter_id, o.rank
    HAVING COUNT(DISTINCT o.clinsig_type) > 1
  )
),

outlier AS (
  SELECT DISTINCT v.variation_id
  FROM variants v
  JOIN `clinvar_ingest.clinvar_sum_scvs` css
    ON css.variation_id = v.variation_id
    AND css.proposition_type = 'path'
    AND v.rel BETWEEN css.start_release_date AND css.end_release_date
    AND css.outlier_pct <= 0.333
  JOIN `clinvar_ingest.clinvar_sum_vsp_top_rank_group_change` vt
    ON vt.variation_id = css.variation_id
    AND vt.statement_type = css.statement_type
    AND vt.proposition_type = css.proposition_type
    AND vt.top_rank = css.rank
    AND v.rel BETWEEN vt.start_release_date AND vt.end_release_date
  JOIN `clinvar_ingest.clinvar_sum_vsp_rank_group` crg
    ON crg.variation_id = css.variation_id
    AND crg.rank = css.rank
    AND crg.statement_type = css.statement_type
    AND crg.proposition_type = css.proposition_type
    AND v.rel BETWEEN crg.start_release_date AND crg.end_release_date
    AND crg.agg_sig_type > 4
),

has_plp AS (
  SELECT DISTINCT v.variation_id
  FROM variants v
  JOIN `clinvar_ingest.clinvar_scvs` s
    ON s.variation_id = v.variation_id
    AND v.rel BETWEEN s.start_release_date AND s.end_release_date
    AND s.proposition_type = 'path'
    AND s.rank >= 0
    AND s.clinsig_type = 2
),

gene AS (
  SELECT v.variation_id, ANY_VALUE(cv.symbol) AS gene_symbol
  FROM variants v
  JOIN `clinvar_ingest.clinvar_variations` cv
    ON cv.id = v.variation_id
    AND v.rel BETWEEN cv.start_release_date AND cv.end_release_date
  GROUP BY v.variation_id
),

-- Genes whose ClinGen GDRs are all insufficient: Limited or below.
gdr AS (
  SELECT
    gene_symbol,
    LOGICAL_AND(classification IN ('Limited', 'No Known', 'Disputed', 'Refuted')) AS all_insufficient,
    LOGICAL_OR(classification IN ('Limited', 'No Known', 'Disputed', 'Refuted')) AS any_insufficient,
    STRING_AGG(DISTINCT classification ORDER BY classification) AS gdr_classifications
  FROM `clinvar_ingest.manuscript_clingen_gene_validity`
  GROUP BY gene_symbol
),

vcep AS (
  SELECT
    gene_symbol,
    ARRAY_AGG(vcep_gene_spec_status ORDER BY
      CASE vcep_gene_spec_status
        WHEN 'approved' THEN 1
        WHEN 'in progress' THEN 2
        WHEN 'not started' THEN 3
        WHEN 'not applicable' THEN 4
        ELSE 5
      END
    LIMIT 1)[OFFSET(0)] AS vcep_gene_spec_status
  FROM `variation_tracker.report_gene`
  GROUP BY gene_symbol
),

variant_sources AS (
  SELECT
    v.variation_id,
    v.rel AS first_review_release,
    g.gene_symbol,
    gdr.gdr_classifications,
    vcep.vcep_gene_spec_status,
    c.variation_id IS NOT NULL AS is_community_request,
    il.variation_id IS NOT NULL AS is_intralab_conflict,
    ol.variation_id IS NOT NULL AND IFNULL(vcep.vcep_gene_spec_status = 'approved', FALSE) AS is_vcep_list,
    ol.variation_id IS NOT NULL AS is_clinsig_outlier,
    p.variation_id IS NOT NULL
      AND IFNULL(gdr.all_insufficient, FALSE)
      AND hl.gene_symbol IS NULL AS is_discordance_gene,
    hl.gene_symbol IS NOT NULL AS is_high_limited_gene,
    -- Audit only, never a source: a P/LP variant in a gene with both an
    -- insufficient GDR and a Moderate, Strong or Definitive one. The
    -- discordance project reviewed many of these; the user took them out of
    -- the discordance source on 2026-11-19, so they count in a later source.
    p.variation_id IS NOT NULL
      AND IFNULL(gdr.any_insufficient AND NOT gdr.all_insufficient, FALSE) AS is_mixed_gdr_gene,
    -- Audit only: an approved VCEP gene, outlier or not.
    IFNULL(vcep.vcep_gene_spec_status = 'approved', FALSE) AS is_vcep_gene
  FROM variants v
  LEFT JOIN community c USING (variation_id)
  LEFT JOIN intralab il USING (variation_id)
  LEFT JOIN outlier ol USING (variation_id)
  LEFT JOIN has_plp p USING (variation_id)
  LEFT JOIN gene g USING (variation_id)
  LEFT JOIN gdr ON gdr.gene_symbol = g.gene_symbol
  LEFT JOIN vcep ON vcep.gene_symbol = g.gene_symbol
  LEFT JOIN `clinvar_ingest.manuscript_figure2c_high_limited_genes` hl ON hl.gene_symbol = g.gene_symbol
)

SELECT
  cutoff.as_of AS as_of_date,
  rs.scv_id,
  rs.variation_id,
  vs.gene_symbol,
  rs.first_review_release AS scv_first_review_release,
  vs.first_review_release AS variant_first_review_release,
  EXTRACT(YEAR FROM vs.first_review_release) AS variant_first_review_year,
  vs.is_community_request,
  vs.is_intralab_conflict,
  vs.is_vcep_list,
  vs.is_clinsig_outlier,
  vs.is_discordance_gene,
  vs.is_high_limited_gene,
  vs.is_mixed_gdr_gene,
  vs.is_vcep_gene,
  vs.vcep_gene_spec_status,
  vs.gdr_classifications,
  CASE
    WHEN vs.is_community_request THEN 1
    WHEN vs.is_intralab_conflict THEN 2
    WHEN vs.is_vcep_list THEN 3
    WHEN vs.is_clinsig_outlier THEN 4
    WHEN vs.is_discordance_gene THEN 5
    ELSE 6
  END AS source_order,
  CASE
    WHEN vs.is_community_request THEN 'Community requests'
    WHEN vs.is_intralab_conflict THEN 'Intralaboratory conflicts'
    WHEN vs.is_vcep_list THEN 'Variants on VCEP lists'
    WHEN vs.is_clinsig_outlier THEN 'ClinSig outliers'
    WHEN vs.is_discordance_gene THEN 'Discordance project genes'
    ELSE 'Other'
  END AS source,
  -- Every source the variant matched, for the overlap table.
  ARRAY_TO_STRING(ARRAY(
    SELECT name FROM UNNEST([
      IF(vs.is_community_request, 'Community', NULL),
      IF(vs.is_intralab_conflict, 'Intralab', NULL),
      IF(vs.is_vcep_list, 'VCEP', NULL),
      IF(vs.is_clinsig_outlier AND NOT vs.is_vcep_list, 'Outlier', NULL),
      IF(vs.is_discordance_gene, 'Discordance', NULL),
      IF(vs.is_mixed_gdr_gene, 'Mixed-GDR gene', NULL),
      IF(vs.is_high_limited_gene, 'High limited gene', NULL),
      IF(vs.is_vcep_gene AND NOT vs.is_vcep_list, 'VCEP gene, not outlier', NULL)
    ]) AS name WHERE name IS NOT NULL
  ), ' + ') AS sources_matched,
  CONCAT('https://www.ncbi.nlm.nih.gov/clinvar/variation/', CAST(rs.variation_id AS STRING), '/') AS clinvar_url
FROM reviewed_scvs rs
JOIN variant_sources vs USING (variation_id)
CROSS JOIN cutoff

);

CREATE OR REPLACE VIEW `clinvar_ingest.manuscript_figure2c_scv_sources_view` AS
SELECT *
FROM `clinvar_ingest.manuscript_figure2c_scv_sources`(DATE '2026-11-08');

-- One row per bar of Figure 2C.
CREATE OR REPLACE VIEW `clinvar_ingest.manuscript_figure2c_sources_view` AS
SELECT
  as_of_date,
  source_order,
  source,
  COUNT(*) AS scvs,
  COUNT(DISTINCT variation_id) AS variants,
  ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_scvs
FROM `clinvar_ingest.manuscript_figure2c_scv_sources_view`
GROUP BY as_of_date, source_order, source
ORDER BY source_order;

-- The most granular breakdown: every combination of matched sources, by the
-- source counted and the year the variant was first reviewed. An SCV count
-- covers every reviewed SCV on those variants, so it exceeds the variant count.
CREATE OR REPLACE VIEW `clinvar_ingest.manuscript_figure2c_detail_view` AS
SELECT
  as_of_date,
  source_order,
  source,
  IF(sources_matched = '', 'None', sources_matched) AS sources_matched,
  variant_first_review_year,
  COUNT(*) AS scvs,
  COUNT(DISTINCT variation_id) AS variants
FROM `clinvar_ingest.manuscript_figure2c_scv_sources_view`
GROUP BY as_of_date, source_order, source, sources_matched, variant_first_review_year
ORDER BY source_order, sources_matched, variant_first_review_year;
