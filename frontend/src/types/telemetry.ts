import type { BillingCurrencyCode, CostMeasure, DataProvenance } from './common'

/**
 * Provisional Telemetry Input contract aligned with `documentation/telementry_schema.md`
 * and `documentation/data_schema.md`.
 * Missing telemetry counts remain `null` and are never treated as `0`.
 */
export interface TelemetryRecord {
  usageDate: string
  applicationId: string
  businessUnit: string
  activeUsers: number | null
  apiCalls: number | null
  customerId?: string | null
  provenance: DataProvenance
}

export type UnitEconomicsDenominatorType = 'ActiveUsers' | 'ApiCalls'

export type UnitEconomicsQualityFlag =
  | 'valid'
  | 'zero_denominator'
  | 'missing_telemetry'
  | 'unallocated_cost'
  | 'missing_cost'

/**
 * Provisional Unit Economics Output contract aligned with `documentation/data_schema.md`.
 * Keeps currency, cost measure, allocated cost, and denominator paired at the same grain.
 */
export interface UnitEconomicsRecord {
  usageDate: string
  applicationId: string
  businessUnit: string
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  costMeasure: CostMeasure
  totalCost: number
  allocatedCost: number
  denominatorType: UnitEconomicsDenominatorType
  denominatorValue: number | null
  /** `allocatedCost / denominatorValue`; null when denominator is 0 or missing. */
  unitCost: number | null
  /** Day-over-day % change in allocated cost; null if previous day cost is 0 or missing. */
  dailyCostChangePct: number | null
  qualityFlag: UnitEconomicsQualityFlag
  provenance: DataProvenance
}

/**
 * Provisional Monthly Unit Economics summary contract.
 * Monthly active users must come from a separate distinct-user denominator (never sum of daily DAU).
 */
export interface MonthlyUnitEconomicsSummary {
  usageMonth: string
  applicationId: string
  businessUnit: string
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  costMeasure: CostMeasure
  allocatedCost: number
  /** Separately supplied distinct monthly active users (not summed from daily rows). */
  monthlyUniqueUsers: number | null
  totalMonthlyApiCalls: number | null
  costPerMonthlyActiveUser: number | null
  costPerApiCall: number | null
  qualityFlag: UnitEconomicsQualityFlag
  provenance: DataProvenance
}
