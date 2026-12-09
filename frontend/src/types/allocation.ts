import type { BillingCurrencyCode, CloudProvider, CostMeasure, DataProvenance } from './common'

export type AllocationMethod = 'Direct' | 'Shared' | 'Unallocated'

/**
 * Provisional Cost Allocation rule contract aligned with `documentation/data_schema.md`.
 * Shared weights must sum to 1 per resource and effective period.
 */
export interface CostAllocationRule {
  ruleId: string
  providerName: CloudProvider
  billingAccountId: string
  resourceId: string | null
  applicationId: string
  businessUnit: string
  allocationMethod: Exclude<AllocationMethod, 'Unallocated'>
  allocationWeight: number
  effectiveFrom: string
  effectiveTo: string | null
  provenance: DataProvenance
}

/** Provisional aggregated cost allocation breakdown per application and method. */
export interface AllocationSummaryItem {
  providerName: CloudProvider
  businessUnit: string
  applicationId: string
  allocationMethod: AllocationMethod
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  costMeasure: CostMeasure
  allocatedCost: number
  shareOfTotalPct: number
  provenance: DataProvenance
}

export interface SankeyNodeItem {
  id: string
  label: string
  stage: 'provider' | 'method' | 'business_unit' | 'application'
}

export interface SankeyLinkItem {
  source: string
  target: string
  value: number
  allocationMethod: AllocationMethod
}

/** Provisional Sankey flow structure for cost attribution visualization. */
export interface CostAllocationFlowData {
  billingCurrency: Exclude<BillingCurrencyCode, 'MISSING'>
  costMeasure: CostMeasure
  nodes: SankeyNodeItem[]
  links: SankeyLinkItem[]
  provenance: DataProvenance
}
