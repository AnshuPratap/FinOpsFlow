/**
 * Shared foundational types for FinOpsFlow frontend contracts.
 * Clearly distinguishes confirmed team schemas from provisional output contracts.
 */

/** Indicates whether a type reflects an implemented backend schema or a provisional design. */
export type ContractStatus = 'confirmed-schema' | 'provisional-contract'

/** Explicit provenance tag carried by datasets so synthetic previews are never mistaken for live data. */
export interface DataProvenance {
  isSynthetic: boolean
  dataLabel: 'SYNTHETIC_MOCK_DATA' | 'LIVE_ANALYTICAL_DATA'
  contractStatus: ContractStatus
  sourceNote: string
}

/**
 * Approved/supported ISO 4217 currency codes for display, plus an explicit MISSING bucket.
 * Currencies must never be summed together without an approved FX conversion policy.
 */
export type BillingCurrencyCode = 'USD' | 'INR' | 'MISSING'

/** Cost basis selector: EffectiveCost is proposed for unit economics; BilledCost for invoice reconciliation. */
export type CostMeasure = 'EffectiveCost' | 'BilledCost'

/** Supported cloud provider names matching FOCUS 1.0 ProviderName values. */
export type CloudProvider = 'AWS' | 'Microsoft' | 'Google Cloud' | 'Oracle'

/** Supported reporting time granularities. */
export type TimeGranularity = 'daily' | 'monthly'
