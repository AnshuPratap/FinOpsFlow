import type {
  BillingCurrencyCode,
  CloudProvider,
  CostMeasure,
  DataProvenance,
} from './common'

/**
 * Confirmed FOCUS 1.0 + sample Id billing record contract.
 * Aligned with `BILLING_FIELDS` in `src/finopsflow_analytics/billing_schema.py`
 * and `documentation/data_schema.md` (44 raw columns + curated period/tag fields).
 */
export interface FocusBillingRecord {
  /** Custom sample source identifier (`Id` / `source_id`), nullable outside pinned sample. */
  sourceId: string | null
  availabilityZone: string | null
  billedCost: number
  billingAccountId: string
  billingAccountName: string | null
  billingCurrency: BillingCurrencyCode
  billingPeriodStart: string
  billingPeriodEnd: string
  chargeCategory: 'Usage' | 'Purchase' | 'Tax' | 'Credit' | 'Adjustment' | string
  chargeClass: 'Correction' | string | null
  chargeDescription: string | null
  chargeFrequency: 'Usage-Based' | 'One-Time' | 'Recurring' | string | null
  chargePeriodStart: string
  chargePeriodEnd: string
  commitmentDiscountCategory: string | null
  commitmentDiscountId: string | null
  commitmentDiscountName: string | null
  commitmentDiscountStatus: string | null
  commitmentDiscountType: string | null
  consumedQuantity: number | null
  consumedUnit: string | null
  contractedCost: number | null
  contractedUnitPrice: number | null
  effectiveCost: number
  invoiceIssuerName: string | null
  listCost: number | null
  listUnitPrice: number | null
  pricingCategory: 'Standard' | 'Committed' | 'Dynamic' | 'Other' | string | null
  pricingQuantity: number | null
  pricingUnit: string | null
  providerName: CloudProvider
  publisherName: string | null
  regionId: string | null
  regionName: string | null
  resourceId: string | null
  resourceName: string | null
  resourceType: string | null
  serviceCategory: string | null
  serviceName: string
  skuId: string | null
  skuPriceId: string | null
  subAccountId: string | null
  subAccountName: string | null
  /** Validated JSON object representation of resource tags (`tags_json`). */
  tagsJson: Record<string, string | number | boolean | null> | null
  /** Raw source tags string preserved for audit (`tags_raw`). */
  tagsRaw: string | null
}

/** Provisional analytical daily expenditure point grouped by provider and currency. */
export interface DailySpendPoint {
  usageDate: string
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  providerName: CloudProvider
  billedCost: number
  effectiveCost: number
  creditsAndAdjustments: number
  provenance: DataProvenance
}

/** Provisional analytical monthly expenditure point grouped by provider and currency. */
export interface MonthlySpendPoint {
  usageMonth: string
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  providerName: CloudProvider
  billedCost: number
  effectiveCost: number
  creditsAndAdjustments: number
  provenance: DataProvenance
}

/** Provisional cloud provider comparison summary for a selected currency. */
export interface ProviderSpendSummary {
  providerName: CloudProvider
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  billedCost: number
  effectiveCost: number
  listCost: number | null
  contractedCost: number | null
  creditsAndAdjustments: number
  recordCount: number | null
  provenance: DataProvenance
}

/** Provisional service and region expenditure breakdown item. */
export interface ServiceRegionBreakdown {
  providerName: CloudProvider
  serviceCategory: string
  serviceName: string
  regionId: string
  regionName: string
  chargeCategory: 'Usage' | 'Purchase' | 'Tax' | 'Credit' | 'Adjustment'
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  billedCost: number
  effectiveCost: number
  consumedQuantity: number | null
  consumedUnit: string | null
  provenance: DataProvenance
}

/** Provisional bridge step for financial waterfall visualization (List -> Contracted -> Billed -> Effective). */
export interface CostWaterfallStep {
  stepId: string
  label: string
  stepType: 'total' | 'delta' | 'subtotal'
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  /** Signed impact or running total depending on stepType. */
  amount: number
  costMeasureContext: CostMeasure | 'Comparison'
  provenance: DataProvenance
}
