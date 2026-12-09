import type {
  MonthlyUnitEconomicsSummary,
  TelemetryRecord,
  UnitEconomicsRecord,
} from '../types'
import { SYNTHETIC_PROVISIONAL_PROVENANCE } from './provenance'

const P = SYNTHETIC_PROVISIONAL_PROVENANCE

/**
 * Synthetic daily telemetry records aligned with `documentation/telementry_schema.md`.
 * Explicitly includes missing (`null`) and `0` counts to verify safe frontend handling.
 */
export const MOCK_TELEMETRY_RECORDS: readonly TelemetryRecord[] = [
  { usageDate: '2026-12-01', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', activeUsers: 4200, apiCalls: 1450000, provenance: P },
  { usageDate: '2026-12-02', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', activeUsers: 4350, apiCalls: 1520000, provenance: P },
  { usageDate: '2026-12-03', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', activeUsers: null, apiCalls: null, provenance: P }, // Missing telemetry edge case
  { usageDate: '2026-12-04', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', activeUsers: 4600, apiCalls: 1980000, provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', activeUsers: 4480, apiCalls: 1640000, provenance: P },
  { usageDate: '2026-12-06', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', activeUsers: 4100, apiCalls: 1390000, provenance: P },
  { usageDate: '2026-12-07', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', activeUsers: 4420, apiCalls: 1580000, provenance: P },

  { usageDate: '2026-12-01', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', activeUsers: 1850, apiCalls: 620000, provenance: P },
  { usageDate: '2026-12-02', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', activeUsers: 1920, apiCalls: 645000, provenance: P },
  { usageDate: '2026-12-03', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', activeUsers: 1890, apiCalls: 630000, provenance: P },
  { usageDate: '2026-12-04', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', activeUsers: 2040, apiCalls: 710000, provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', activeUsers: 2150, apiCalls: 780000, provenance: P },
  { usageDate: '2026-12-06', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', activeUsers: 1780, apiCalls: 590000, provenance: P },
  { usageDate: '2026-12-07', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', activeUsers: 1960, apiCalls: 655000, provenance: P },

  { usageDate: '2026-12-01', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', activeUsers: 320, apiCalls: 95000, provenance: P },
  { usageDate: '2026-12-02', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', activeUsers: 340, apiCalls: 102000, provenance: P },
  { usageDate: '2026-12-03', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', activeUsers: 0, apiCalls: 148000, provenance: P }, // Zero DAU edge case (batch-only day)
  { usageDate: '2026-12-04', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', activeUsers: 355, apiCalls: 112000, provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', activeUsers: 310, apiCalls: 98000, provenance: P },
  { usageDate: '2026-12-06', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', activeUsers: 290, apiCalls: 88000, provenance: P },
  { usageDate: '2026-12-07', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', activeUsers: 335, apiCalls: 104000, provenance: P },
]

/**
 * Provisional pre-computed Unit Economics records (EffectiveCost & BilledCost separated,
 * USD & INR separated, zero/missing denominators yield `unitCost: null`).
 */
export const MOCK_UNIT_ECONOMICS_RECORDS: readonly UnitEconomicsRecord[] = [
  // APP-CORE-API · USD · EffectiveCost · ActiveUsers
  { usageDate: '2026-12-01', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 480, allocatedCost: 410, denominatorType: 'ActiveUsers', denominatorValue: 4200, unitCost: 0.0976, dailyCostChangePct: null, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-02', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 495, allocatedCost: 422, denominatorType: 'ActiveUsers', denominatorValue: 4350, unitCost: 0.097, dailyCostChangePct: 2.93, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-03', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 470, allocatedCost: 400, denominatorType: 'ActiveUsers', denominatorValue: null, unitCost: null, dailyCostChangePct: -5.21, qualityFlag: 'missing_telemetry', provenance: P },
  { usageDate: '2026-12-04', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 685, allocatedCost: 610, denominatorType: 'ActiveUsers', denominatorValue: 4600, unitCost: 0.1326, dailyCostChangePct: 52.5, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 520, allocatedCost: 455, denominatorType: 'ActiveUsers', denominatorValue: 4480, unitCost: 0.1016, dailyCostChangePct: -25.41, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-06', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 490, allocatedCost: 425, denominatorType: 'ActiveUsers', denominatorValue: 4100, unitCost: 0.1037, dailyCostChangePct: -6.59, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-07', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 505, allocatedCost: 438, denominatorType: 'ActiveUsers', denominatorValue: 4420, unitCost: 0.0991, dailyCostChangePct: 3.06, qualityFlag: 'valid', provenance: P },

  // APP-CORE-API · USD · EffectiveCost · ApiCalls
  { usageDate: '2026-12-01', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 480, allocatedCost: 410, denominatorType: 'ApiCalls', denominatorValue: 1450000, unitCost: 0.000283, dailyCostChangePct: null, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-02', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 495, allocatedCost: 422, denominatorType: 'ApiCalls', denominatorValue: 1520000, unitCost: 0.000278, dailyCostChangePct: 2.93, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-03', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 470, allocatedCost: 400, denominatorType: 'ApiCalls', denominatorValue: null, unitCost: null, dailyCostChangePct: -5.21, qualityFlag: 'missing_telemetry', provenance: P },
  { usageDate: '2026-12-04', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 685, allocatedCost: 610, denominatorType: 'ApiCalls', denominatorValue: 1980000, unitCost: 0.000308, dailyCostChangePct: 52.5, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 520, allocatedCost: 455, denominatorType: 'ApiCalls', denominatorValue: 1640000, unitCost: 0.000277, dailyCostChangePct: -25.41, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-06', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 490, allocatedCost: 425, denominatorType: 'ApiCalls', denominatorValue: 1390000, unitCost: 0.000306, dailyCostChangePct: -6.59, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-07', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 505, allocatedCost: 438, denominatorType: 'ApiCalls', denominatorValue: 1580000, unitCost: 0.000277, dailyCostChangePct: 3.06, qualityFlag: 'valid', provenance: P },

  // APP-PAYMENTS · USD · EffectiveCost · ActiveUsers & ApiCalls (sample 4 days + zero/valid checks)
  { usageDate: '2026-12-04', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 410, allocatedCost: 375, denominatorType: 'ActiveUsers', denominatorValue: 2040, unitCost: 0.1838, dailyCostChangePct: 4.17, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 510, allocatedCost: 470, denominatorType: 'ActiveUsers', denominatorValue: 2150, unitCost: 0.2186, dailyCostChangePct: 25.33, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-06', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 405, allocatedCost: 370, denominatorType: 'ActiveUsers', denominatorValue: 1780, unitCost: 0.2079, dailyCostChangePct: -21.28, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-07', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 415, allocatedCost: 380, denominatorType: 'ActiveUsers', denominatorValue: 1960, unitCost: 0.1939, dailyCostChangePct: 2.7, qualityFlag: 'valid', provenance: P },

  { usageDate: '2026-12-04', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 410, allocatedCost: 375, denominatorType: 'ApiCalls', denominatorValue: 710000, unitCost: 0.000528, dailyCostChangePct: 4.17, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 510, allocatedCost: 470, denominatorType: 'ApiCalls', denominatorValue: 780000, unitCost: 0.000603, dailyCostChangePct: 25.33, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-06', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 405, allocatedCost: 370, denominatorType: 'ApiCalls', denominatorValue: 590000, unitCost: 0.000627, dailyCostChangePct: -21.28, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-07', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 415, allocatedCost: 380, denominatorType: 'ApiCalls', denominatorValue: 655000, unitCost: 0.00058, dailyCostChangePct: 2.7, qualityFlag: 'valid', provenance: P },

  // APP-ANALYTICS · USD · EffectiveCost (Zero DAU edge case on 2026-12-03)
  { usageDate: '2026-12-02', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 210, allocatedCost: 190, denominatorType: 'ActiveUsers', denominatorValue: 340, unitCost: 0.5588, dailyCostChangePct: 2.7, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-03', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 280, allocatedCost: 260, denominatorType: 'ActiveUsers', denominatorValue: 0, unitCost: null, dailyCostChangePct: 36.84, qualityFlag: 'zero_denominator', provenance: P },
  { usageDate: '2026-12-04', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 215, allocatedCost: 195, denominatorType: 'ActiveUsers', denominatorValue: 355, unitCost: 0.5493, dailyCostChangePct: -25.0, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-03', applicationId: 'APP-ANALYTICS', businessUnit: 'Data & Insights', billingCurrency: 'USD', costMeasure: 'EffectiveCost', totalCost: 280, allocatedCost: 260, denominatorType: 'ApiCalls', denominatorValue: 148000, unitCost: 0.001757, dailyCostChangePct: 36.84, qualityFlag: 'valid', provenance: P },

  // BilledCost measure kept separate for invoice reconciliation view
  { usageDate: '2026-12-04', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'BilledCost', totalCost: 775, allocatedCost: 690, denominatorType: 'ActiveUsers', denominatorValue: 4600, unitCost: 0.15, dailyCostChangePct: 50.0, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-CORE-API', businessUnit: 'Core Platform', billingCurrency: 'USD', costMeasure: 'BilledCost', totalCost: 590, allocatedCost: 520, denominatorType: 'ActiveUsers', denominatorValue: 4480, unitCost: 0.1161, dailyCostChangePct: -24.64, qualityFlag: 'valid', provenance: P },

  // Separate INR currency bucket
  { usageDate: '2026-12-04', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'INR', costMeasure: 'EffectiveCost', totalCost: 93000, allocatedCost: 82000, denominatorType: 'ActiveUsers', denominatorValue: 2040, unitCost: 40.1961, dailyCostChangePct: null, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'INR', costMeasure: 'EffectiveCost', totalCost: 99000, allocatedCost: 87000, denominatorType: 'ActiveUsers', denominatorValue: 2150, unitCost: 40.4651, dailyCostChangePct: 6.1, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-04', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'INR', costMeasure: 'EffectiveCost', totalCost: 93000, allocatedCost: 82000, denominatorType: 'ApiCalls', denominatorValue: 710000, unitCost: 0.115493, dailyCostChangePct: null, qualityFlag: 'valid', provenance: P },
  { usageDate: '2026-12-05', applicationId: 'APP-PAYMENTS', businessUnit: 'Payments', billingCurrency: 'INR', costMeasure: 'EffectiveCost', totalCost: 99000, allocatedCost: 87000, denominatorType: 'ApiCalls', denominatorValue: 780000, unitCost: 0.111538, dailyCostChangePct: 6.1, qualityFlag: 'valid', provenance: P },
]

/**
 * Provisional monthly unit economics summaries.
 * Notice `monthlyUniqueUsers` is supplied independently (never summed from daily DAU).
 */
export const MOCK_MONTHLY_UNIT_ECONOMICS: readonly MonthlyUnitEconomicsSummary[] = [
  {
    usageMonth: '2026-12',
    applicationId: 'APP-CORE-API',
    businessUnit: 'Core Platform',
    billingCurrency: 'USD',
    costMeasure: 'EffectiveCost',
    allocatedCost: 3160,
    monthlyUniqueUsers: 8420,
    totalMonthlyApiCalls: 9560000,
    costPerMonthlyActiveUser: 0.3753,
    costPerApiCall: 0.000331,
    qualityFlag: 'valid',
    provenance: P,
  },
  {
    usageMonth: '2026-12',
    applicationId: 'APP-PAYMENTS',
    businessUnit: 'Payments',
    billingCurrency: 'USD',
    costMeasure: 'EffectiveCost',
    allocatedCost: 2890,
    monthlyUniqueUsers: 3910,
    totalMonthlyApiCalls: 4630000,
    costPerMonthlyActiveUser: 0.7391,
    costPerApiCall: 0.000624,
    qualityFlag: 'valid',
    provenance: P,
  },
  {
    usageMonth: '2026-12',
    applicationId: 'APP-ANALYTICS',
    businessUnit: 'Data & Insights',
    billingCurrency: 'USD',
    costMeasure: 'EffectiveCost',
    allocatedCost: 1410,
    monthlyUniqueUsers: 615,
    totalMonthlyApiCalls: 747000,
    costPerMonthlyActiveUser: 2.2927,
    costPerApiCall: 0.001888,
    qualityFlag: 'valid',
    provenance: P,
  },
  {
    usageMonth: '2026-12',
    applicationId: 'APP-PAYMENTS',
    businessUnit: 'Payments',
    billingCurrency: 'INR',
    costMeasure: 'EffectiveCost',
    allocatedCost: 335000,
    monthlyUniqueUsers: 3910,
    totalMonthlyApiCalls: 2735000,
    costPerMonthlyActiveUser: 85.6777,
    costPerApiCall: 0.122486,
    qualityFlag: 'valid',
    provenance: P,
  },
]
