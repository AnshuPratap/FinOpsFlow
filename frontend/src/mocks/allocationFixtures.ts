import type {
  AllocationSummaryItem,
  CostAllocationFlowData,
  CostAllocationRule,
} from '../types'
import { SYNTHETIC_PROVISIONAL_PROVENANCE } from './provenance'

const P = SYNTHETIC_PROVISIONAL_PROVENANCE

/** Provisional allocation mapping rules matching `documentation/data_schema.md`. */
export const MOCK_ALLOCATION_RULES: readonly CostAllocationRule[] = [
  {
    ruleId: 'RULE-001',
    providerName: 'AWS',
    billingAccountId: 'ACCT-AWS-1001',
    resourceId: 'arn:aws:ec2:us-east-1:1001:instance/i-synth01',
    applicationId: 'APP-CORE-API',
    businessUnit: 'Core Platform',
    allocationMethod: 'Direct',
    allocationWeight: 1.0,
    effectiveFrom: '2026-11-01',
    effectiveTo: null,
    provenance: P,
  },
  {
    ruleId: 'RULE-002',
    providerName: 'AWS',
    billingAccountId: 'ACCT-AWS-1001',
    resourceId: 'arn:aws:rds:us-east-1:1001:db/shared-pg-01',
    applicationId: 'APP-PAYMENTS',
    businessUnit: 'Payments',
    allocationMethod: 'Shared',
    allocationWeight: 0.7,
    effectiveFrom: '2026-11-01',
    effectiveTo: null,
    provenance: P,
  },
  {
    ruleId: 'RULE-003',
    providerName: 'AWS',
    billingAccountId: 'ACCT-AWS-1001',
    resourceId: 'arn:aws:rds:us-east-1:1001:db/shared-pg-01',
    applicationId: 'APP-ANALYTICS',
    businessUnit: 'Data & Insights',
    allocationMethod: 'Shared',
    allocationWeight: 0.3,
    effectiveFrom: '2026-11-01',
    effectiveTo: null,
    provenance: P,
  },
  {
    ruleId: 'RULE-004',
    providerName: 'Microsoft',
    billingAccountId: 'ACCT-AZ-2002',
    resourceId: '/subscriptions/synth/resourceGroups/payments/aks-pay-01',
    applicationId: 'APP-PAYMENTS',
    businessUnit: 'Payments',
    allocationMethod: 'Direct',
    allocationWeight: 1.0,
    effectiveFrom: '2026-11-01',
    effectiveTo: null,
    provenance: P,
  },
  {
    ruleId: 'RULE-005',
    providerName: 'Google Cloud',
    billingAccountId: 'ACCT-GCP-3003',
    resourceId: 'projects/finops-synth/locations/us-central1/services/bq-analytics',
    applicationId: 'APP-ANALYTICS',
    businessUnit: 'Data & Insights',
    allocationMethod: 'Direct',
    allocationWeight: 1.0,
    effectiveFrom: '2026-11-01',
    effectiveTo: null,
    provenance: P,
  },
]

/**
 * Allocation summaries reconciling exactly with MOCK_PROVIDER_SUMMARIES:
 * - USD EffectiveCost total = 15,545.00 (14,045.00 allocated + 1,500.00 unallocated)
 * - USD BilledCost total    = 17,600.00 (15,900.00 allocated + 1,700.00 unallocated)
 * - INR EffectiveCost total = 385,000.00 (335,000.00 allocated + 50,000.00 unallocated)
 * - INR BilledCost total    = 420,000.00 (366,000.00 allocated + 54,000.00 unallocated)
 */
export const MOCK_ALLOCATION_SUMMARIES: readonly AllocationSummaryItem[] = [
  // USD · EffectiveCost
  { providerName: 'AWS', businessUnit: 'Core Platform', applicationId: 'APP-CORE-API', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 4400, shareOfTotalPct: 28.3, provenance: P },
  { providerName: 'AWS', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 2200, shareOfTotalPct: 14.15, provenance: P },
  { providerName: 'AWS', businessUnit: 'Data & Insights', applicationId: 'APP-ANALYTICS', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 800, shareOfTotalPct: 5.15, provenance: P },
  { providerName: 'AWS', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 600, shareOfTotalPct: 3.86, provenance: P },

  { providerName: 'Microsoft', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 2300, shareOfTotalPct: 14.8, provenance: P },
  { providerName: 'Microsoft', businessUnit: 'Core Platform', applicationId: 'APP-CORE-API', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 1130, shareOfTotalPct: 7.27, provenance: P },
  { providerName: 'Microsoft', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 500, shareOfTotalPct: 3.22, provenance: P },

  { providerName: 'Google Cloud', businessUnit: 'Data & Insights', applicationId: 'APP-ANALYTICS', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 1885, shareOfTotalPct: 12.13, provenance: P },
  { providerName: 'Google Cloud', businessUnit: 'Core Platform', applicationId: 'APP-CORE-API', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 400, shareOfTotalPct: 2.57, provenance: P },
  { providerName: 'Google Cloud', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 200, shareOfTotalPct: 1.29, provenance: P },

  { providerName: 'Oracle', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 930, shareOfTotalPct: 5.98, provenance: P },
  { providerName: 'Oracle', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'EffectiveCost', allocatedCost: 200, shareOfTotalPct: 1.29, provenance: P },

  // USD · BilledCost
  { providerName: 'AWS', businessUnit: 'Core Platform', applicationId: 'APP-CORE-API', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 5060, shareOfTotalPct: 28.75, provenance: P },
  { providerName: 'AWS', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 2530, shareOfTotalPct: 14.38, provenance: P },
  { providerName: 'AWS', businessUnit: 'Data & Insights', applicationId: 'APP-ANALYTICS', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 920, shareOfTotalPct: 5.23, provenance: P },
  { providerName: 'AWS', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 690, shareOfTotalPct: 3.92, provenance: P },

  { providerName: 'Microsoft', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 2640, shareOfTotalPct: 15.0, provenance: P },
  { providerName: 'Microsoft', businessUnit: 'Core Platform', applicationId: 'APP-CORE-API', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 1300, shareOfTotalPct: 7.39, provenance: P },
  { providerName: 'Microsoft', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 560, shareOfTotalPct: 3.18, provenance: P },

  { providerName: 'Google Cloud', businessUnit: 'Data & Insights', applicationId: 'APP-ANALYTICS', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 2040, shareOfTotalPct: 11.59, provenance: P },
  { providerName: 'Google Cloud', businessUnit: 'Core Platform', applicationId: 'APP-CORE-API', allocationMethod: 'Shared', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 430, shareOfTotalPct: 2.44, provenance: P },
  { providerName: 'Google Cloud', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 230, shareOfTotalPct: 1.31, provenance: P },

  { providerName: 'Oracle', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 980, shareOfTotalPct: 5.57, provenance: P },
  { providerName: 'Oracle', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'USD', costMeasure: 'BilledCost', allocatedCost: 220, shareOfTotalPct: 1.25, provenance: P },

  // INR · EffectiveCost (total = 385,000: 335,000 allocated + 50,000 unallocated)
  { providerName: 'AWS', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'INR', costMeasure: 'EffectiveCost', allocatedCost: 190000, shareOfTotalPct: 49.35, provenance: P },
  { providerName: 'AWS', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'INR', costMeasure: 'EffectiveCost', allocatedCost: 30000, shareOfTotalPct: 7.79, provenance: P },
  { providerName: 'Oracle', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'INR', costMeasure: 'EffectiveCost', allocatedCost: 145000, shareOfTotalPct: 37.66, provenance: P },
  { providerName: 'Oracle', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'INR', costMeasure: 'EffectiveCost', allocatedCost: 20000, shareOfTotalPct: 5.19, provenance: P },

  // INR · BilledCost (total = 420,000: 366,000 allocated + 54,000 unallocated)
  { providerName: 'AWS', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'INR', costMeasure: 'BilledCost', allocatedCost: 208000, shareOfTotalPct: 49.52, provenance: P },
  { providerName: 'AWS', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'INR', costMeasure: 'BilledCost', allocatedCost: 32000, shareOfTotalPct: 7.62, provenance: P },
  { providerName: 'Oracle', businessUnit: 'Payments', applicationId: 'APP-PAYMENTS', allocationMethod: 'Direct', billingCurrency: 'INR', costMeasure: 'BilledCost', allocatedCost: 158000, shareOfTotalPct: 37.62, provenance: P },
  { providerName: 'Oracle', businessUnit: 'Unallocated', applicationId: 'UNALLOCATED', allocationMethod: 'Unallocated', billingCurrency: 'INR', costMeasure: 'BilledCost', allocatedCost: 22000, shareOfTotalPct: 5.24, provenance: P },
]

/** Sankey diagram flow data for USD EffectiveCost (keeps Unallocated explicitly separate). */
export const MOCK_USD_EFFECTIVE_SANKEY: CostAllocationFlowData = {
  billingCurrency: 'USD',
  costMeasure: 'EffectiveCost',
  nodes: [
    { id: 'prov-aws', label: 'AWS', stage: 'provider' },
    { id: 'prov-msft', label: 'Microsoft', stage: 'provider' },
    { id: 'prov-gcp', label: 'Google Cloud', stage: 'provider' },
    { id: 'prov-oci', label: 'Oracle', stage: 'provider' },
    { id: 'method-direct', label: 'Direct Allocation', stage: 'method' },
    { id: 'method-shared', label: 'Shared Allocation', stage: 'method' },
    { id: 'method-unalloc', label: 'Unallocated Spend', stage: 'method' },
    { id: 'app-core', label: 'APP-CORE-API (Core Platform)', stage: 'application' },
    { id: 'app-pay', label: 'APP-PAYMENTS (Payments)', stage: 'application' },
    { id: 'app-analytics', label: 'APP-ANALYTICS (Data & Insights)', stage: 'application' },
    { id: 'app-unalloc', label: 'UNALLOCATED', stage: 'application' },
  ],
  links: [
    { source: 'prov-aws', target: 'method-direct', value: 4400, allocationMethod: 'Direct' },
    { source: 'prov-aws', target: 'method-shared', value: 3000, allocationMethod: 'Shared' },
    { source: 'prov-aws', target: 'method-unalloc', value: 600, allocationMethod: 'Unallocated' },
    { source: 'prov-msft', target: 'method-direct', value: 2300, allocationMethod: 'Direct' },
    { source: 'prov-msft', target: 'method-shared', value: 1130, allocationMethod: 'Shared' },
    { source: 'prov-msft', target: 'method-unalloc', value: 500, allocationMethod: 'Unallocated' },
    { source: 'prov-gcp', target: 'method-direct', value: 1885, allocationMethod: 'Direct' },
    { source: 'prov-gcp', target: 'method-shared', value: 400, allocationMethod: 'Shared' },
    { source: 'prov-gcp', target: 'method-unalloc', value: 200, allocationMethod: 'Unallocated' },
    { source: 'prov-oci', target: 'method-direct', value: 930, allocationMethod: 'Direct' },
    { source: 'prov-oci', target: 'method-unalloc', value: 200, allocationMethod: 'Unallocated' },

    { source: 'method-direct', target: 'app-core', value: 4400, allocationMethod: 'Direct' },
    { source: 'method-direct', target: 'app-pay', value: 3230, allocationMethod: 'Direct' },
    { source: 'method-direct', target: 'app-analytics', value: 1885, allocationMethod: 'Direct' },
    { source: 'method-shared', target: 'app-core', value: 1530, allocationMethod: 'Shared' },
    { source: 'method-shared', target: 'app-pay', value: 2200, allocationMethod: 'Shared' },
    { source: 'method-shared', target: 'app-analytics', value: 800, allocationMethod: 'Shared' },
    { source: 'method-unalloc', target: 'app-unalloc', value: 1500, allocationMethod: 'Unallocated' },
  ],
  provenance: P,
}
