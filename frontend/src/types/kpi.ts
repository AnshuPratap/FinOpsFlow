import type { BillingCurrencyCode, CostMeasure, DataProvenance } from './common'

/**
 * Provisional executive KPI summary contract.
 * Keeps `BilledCost` and `EffectiveCost` separate and qualifies all totals by currency.
 */
export interface DashboardKpiSummary {
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  selectedCostMeasure: CostMeasure
  dateRange: {
    start: string
    end: string
  }
  totalBilledCost: number
  totalEffectiveCost: number
  /** BilledCost minus EffectiveCost across the selected scope. */
  billedVsEffectiveVariance: number
  /** Net impact of negative Credit and Adjustment rows (preserves negative sign). */
  creditsAndAdjustmentsTotal: number
  /** Sum of cost attributed to applications in the selected costMeasure. */
  allocatedCost: number | null
  /** Cost lacking a valid application mapping; must remain visible and separate. */
  unallocatedCost: number | null
  /** Unallocated share as a percentage of total spend in the selected costMeasure. */
  unallocatedSharePct: number | null
  /** Percentage change comparing latest day against previous day; null if prior day is zero/missing. */
  latestDailyChangePct: number | null
  activeAnomalyCount: number
  highSeverityAnomalyCount: number
    recordRetentionRatePct: number | null
  provenance: DataProvenance
}
