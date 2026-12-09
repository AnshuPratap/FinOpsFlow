import type {
  AllocationSummaryItem,
  AnomalyAlertRecord,
  AnomalyFilters,
  AnomalyTimelinePoint,
  CostAllocationFilters,
  CostAllocationFlowData,
  CostAllocationRule,
  CostWaterfallStep,
  DailySpendPoint,
  DashboardGlobalFilters,
  DashboardKpiSummary,
  DataProvenance,
  DataQualityFilters,
  DataQualityOverview,
  FocusBillingRecord,
  MonthlySpendPoint,
  MonthlyUnitEconomicsSummary,
  ProviderSpendSummary,
  ServiceRegionBreakdown,
  SpendExplorerFilters,
  TelemetryRecord,
  UnitEconomicsFilters,
  UnitEconomicsRecord,
} from '../types'

/** Metadata describing the active data provider implementation. */
export interface DataSourceMetadata {
  providerName: string
  mode: 'mock' | 'api'
  provenance: DataProvenance
  supportedCurrencies: readonly ('USD' | 'INR')[]
  availableDateRange: {
    start: string
    end: string
  }
}

/**
 * Abstract frontend data access contract.
 * UI pages and charts depend only on this interface so future analytical outputs
 * (e.g., FastAPI over DuckDB mart views) can replace MockDataProvider without rewriting UI code.
 */
export interface DashboardDataProvider {
  getMetadata(): Promise<DataSourceMetadata>
  getKpiSummary(filters: DashboardGlobalFilters): Promise<DashboardKpiSummary>
  getSpendSeries(
    filters: DashboardGlobalFilters,
  ): Promise<{ daily: DailySpendPoint[]; monthly: MonthlySpendPoint[] }>
  getProviderBreakdown(filters: DashboardGlobalFilters): Promise<ProviderSpendSummary[]>
  getServiceRegionBreakdown(
    filters: SpendExplorerFilters,
  ): Promise<ServiceRegionBreakdown[]>
  getCostWaterfall(filters: DashboardGlobalFilters): Promise<CostWaterfallStep[]>
  getBillingSampleRecords(filters: SpendExplorerFilters): Promise<FocusBillingRecord[]>
  getTelemetryRecords(filters: UnitEconomicsFilters): Promise<TelemetryRecord[]>
  getUnitEconomics(filters: UnitEconomicsFilters): Promise<{
    daily: UnitEconomicsRecord[]
    monthly: MonthlyUnitEconomicsSummary[]
  }>
  getCostAllocation(filters: CostAllocationFilters): Promise<{
    summaries: AllocationSummaryItem[]
    flow: CostAllocationFlowData
    rules: CostAllocationRule[]
  }>
  getAnomalies(filters: AnomalyFilters): Promise<{
    alerts: AnomalyAlertRecord[]
    timeline: AnomalyTimelinePoint[]
  }>
  getDataQuality(filters: DataQualityFilters): Promise<DataQualityOverview>
}
