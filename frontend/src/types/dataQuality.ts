import type { BillingCurrencyCode, DataProvenance } from './common'

export type IssueSeverity = 'error' | 'warning' | 'info'

/**
 * Confirmed `stg.billing_issues` table contract from
 * `src/finopsflow_analytics/billing_schema.py`.
 */
export interface StagingBillingIssue {
  runId: string
  sourceFileId: string
  logicalRecordOrdinal: number
  fieldName: string
  ruleCode: string
  ruleVersion: string
  severity: IssueSeverity
  affectedOutput: string
  tokenState: string | null
}

/**
 * Provisional currency-qualified reconciliation contract matching the formula in
 * `documentation/data_schema.md`:
 * `raw = curated + excluded_original + (included_original - curated)`.
 */
export interface CurrencyReconciliationBucket {
  billingCurrency: BillingCurrencyCode
  rawRecordCount: number
  curatedRecordCount: number
  excludedRecordCount: number
  unparseableAmountCount: number
  rawBilledTotal: number | null
  curatedBilledTotal: number | null
  excludedBilledTotal: number | null
  rawEffectiveTotal: number | null
  curatedEffectiveTotal: number | null
  excludedEffectiveTotal: number | null
  reconcilesExact: boolean
  provenance: DataProvenance
}

/** Provisional profiling completeness summary inspired by `data/reports/focus_missing_value_profile.csv`. */
export interface FieldCompletenessMetric {
  columnName: string
  totalRows: number
  blankCount: number
  literalNullTextCount: number
  actualNullCount: number
  missingPercentage: number
  provenance: DataProvenance
}

/** Provisional categorical casing/alias candidate awaiting team normalization approval. */
export interface CategoryNormalizationCandidate {
  columnName: string
  rawValue: string
  suggestedNormalizedValue: string
  rowCount: number
  requiresTeamApproval: true
  provenance: DataProvenance
}

/** Combined Data Quality view payload for the Data Quality page. */
export interface DataQualityOverview {
  reconciliationBuckets: CurrencyReconciliationBucket[]
  stagingIssues: StagingBillingIssue[]
  fieldCompleteness: FieldCompletenessMetric[]
  normalizationCandidates: CategoryNormalizationCandidate[]
  provenance: DataProvenance
}
