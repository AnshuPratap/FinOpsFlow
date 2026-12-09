import type {
  BillingCurrencyCode,
  CloudProvider,
  CostMeasure,
  DataProvenance,
} from './common'

export type AnomalySeverity = 'high' | 'medium' | 'low'
export type AnomalyStatus = 'open' | 'investigating' | 'resolved' | 'dismissed'

/**
 * Provisional Anomaly Signal contract.
 * Unit Economics & ML has not finalized an anomaly schema yet; per README.md,
 * anomalies are investigation signals and do not by themselves prove billing errors.
 */
export interface AnomalyAlertRecord {
  anomalyId: string
  detectedDate: string
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  costMeasure: CostMeasure
  providerName: CloudProvider
  serviceName: string
  applicationId: string
  expectedCost: number
  actualCost: number
  deltaAmount: number
  deltaPct: number | null
  severity: AnomalySeverity
  status: AnomalyStatus
  signalSummary: string
  isInvestigationSignalOnly: true
  provenance: DataProvenance
}

/** Provisional daily baseline vs. actual point for anomaly timeline charts. */
export interface AnomalyTimelinePoint {
  usageDate: string
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  costMeasure: CostMeasure
  actualCost: number
  expectedBaseline: number
  upperBound: number
  lowerBound: number
  isAnomaly: boolean
  anomalyId: string | null
  provenance: DataProvenance
}
