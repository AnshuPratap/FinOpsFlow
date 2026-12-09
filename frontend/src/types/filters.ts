import type { AnomalySeverity, AnomalyStatus } from './anomaly'
import type { AllocationMethod } from './allocation'
import type {
  BillingCurrencyCode,
  CloudProvider,
  CostMeasure,
  TimeGranularity,
} from './common'
import type { IssueSeverity } from './dataQuality'
import type { UnitEconomicsDenominatorType } from './telemetry'

/** Global filter state shared across all FinOpsFlow dashboard views. */
export interface DashboardGlobalFilters {
  dateRange: {
    start: string
    end: string
  }
  granularity: TimeGranularity
  /** Single-select currency so distinct currencies are never combined. */
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  /** EffectiveCost for analytics/unit economics vs BilledCost for invoice reconciliation. */
  costMeasure: CostMeasure
  /** Empty array means all providers included. */
  providers: CloudProvider[]
}

export interface SpendExplorerFilters extends DashboardGlobalFilters {
  serviceCategory: string | 'ALL'
  regionName: string | 'ALL'
  chargeCategory: string | 'ALL'
}

export interface UnitEconomicsFilters extends DashboardGlobalFilters {
  applicationId: string | 'ALL'
  businessUnit: string | 'ALL'
  denominatorType: UnitEconomicsDenominatorType
}

export interface CostAllocationFilters extends DashboardGlobalFilters {
  businessUnit: string | 'ALL'
  allocationMethod: AllocationMethod | 'ALL'
}

export interface AnomalyFilters extends DashboardGlobalFilters {
  severity: AnomalySeverity | 'ALL'
  status: AnomalyStatus | 'ALL'
}

export interface DataQualityFilters {
  severity: IssueSeverity | 'ALL'
  billingCurrency: BillingCurrencyCode | 'ALL'
}
