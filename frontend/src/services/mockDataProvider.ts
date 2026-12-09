import {
  MOCK_ALLOCATION_RULES,
  MOCK_ALLOCATION_SUMMARIES,
  MOCK_ANOMALY_ALERTS,
  MOCK_ANOMALY_TIMELINE,
  MOCK_COST_WATERFALL,
  MOCK_DAILY_SPEND,
  MOCK_DATA_QUALITY_OVERVIEW,
  MOCK_FOCUS_BILLING_RECORDS,
  MOCK_MONTHLY_UNIT_ECONOMICS,
  MOCK_PROVIDER_SUMMARIES,
  MOCK_SERVICE_REGION_BREAKDOWN,
  MOCK_TELEMETRY_RECORDS,
  MOCK_UNIT_ECONOMICS_RECORDS,
  SYNTHETIC_PROVISIONAL_PROVENANCE,
} from '../mocks'
import type {
  AllocationSummaryItem,
  AnomalyAlertRecord,
  AnomalyFilters,
  AnomalyTimelinePoint,
  CloudProvider,
  CostAllocationFilters,
  CostAllocationFlowData,
  CostAllocationRule,
  CostWaterfallStep,
  DailySpendPoint,
  DashboardGlobalFilters,
  DashboardKpiSummary,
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
import type { DashboardDataProvider, DataSourceMetadata } from './dataProvider'

function matchesProviders(
  provider: CloudProvider,
  selected: readonly CloudProvider[],
): boolean {
  return selected.length === 0 || selected.includes(provider)
}

function inDateRange(
  dateStr: string,
  range: { start: string; end: string },
): boolean {
  return dateStr >= range.start && dateStr <= range.end
}

/**
 * Synthetic mock implementation of DashboardDataProvider.
 * Performs presentation filtering only on pre-authored synthetic fixtures,
 * preserving currency isolation, separate cost measures, and unallocated spend.
 */
export class MockDataProvider implements DashboardDataProvider {
  async getMetadata(): Promise<DataSourceMetadata> {
    return {
      providerName: 'MockDataProvider (Synthetic FinOpsFlow Fixtures)',
      mode: 'mock',
      provenance: SYNTHETIC_PROVISIONAL_PROVENANCE,
      supportedCurrencies: ['USD', 'INR'],
      availableDateRange: {
        start: '2026-11-24',
        end: '2026-12-07',
      },
    }
  }

  async getKpiSummary(filters: DashboardGlobalFilters): Promise<DashboardKpiSummary> {
    const dailyRows = MOCK_DAILY_SPEND.filter(
      (row) =>
        row.billingCurrency === filters.billingCurrency &&
        inDateRange(row.usageDate, filters.dateRange) &&
        matchesProviders(row.providerName, filters.providers),
    )

    const totalBilledCost = dailyRows.reduce((sum, row) => sum + row.billedCost, 0)
    const totalEffectiveCost = dailyRows.reduce(
      (sum, row) => sum + row.effectiveCost,
      0,
    )
    const creditsAndAdjustmentsTotal = dailyRows.reduce(
      (sum, row) => sum + row.creditsAndAdjustments,
      0,
    )

    // Sum daily totals by date for day-over-day change
    const totalsByDate = new Map<string, number>()
    for (const row of dailyRows) {
      const value =
        filters.costMeasure === 'EffectiveCost' ? row.effectiveCost : row.billedCost
      totalsByDate.set(row.usageDate, (totalsByDate.get(row.usageDate) ?? 0) + value)
    }
    const sortedDates = [...totalsByDate.keys()].sort()
    let latestDailyChangePct: number | null = null
    if (sortedDates.length >= 2) {
      const prev = totalsByDate.get(sortedDates[sortedDates.length - 2]) ?? 0
      const latest = totalsByDate.get(sortedDates[sortedDates.length - 1]) ?? 0
      if (prev !== 0) {
        latestDailyChangePct = Number((((latest - prev) / prev) * 100).toFixed(2))
      }
    }

        const supportsAllocationScope =
      filters.dateRange.start <= '2026-11-24' &&
      filters.dateRange.end >= '2026-12-07'

    const allocationRows = MOCK_ALLOCATION_SUMMARIES.filter(
      (row) =>
        supportsAllocationScope &&
        row.billingCurrency === filters.billingCurrency &&
        row.costMeasure === filters.costMeasure &&
        matchesProviders(row.providerName, filters.providers),
    )

    const allocatedCost = allocationRows.length > 0
      ? allocationRows
          .filter((row) => row.allocationMethod !== 'Unallocated')
          .reduce((sum, row) => sum + row.allocatedCost, 0)
      : null

    const unallocatedCost = allocationRows.length > 0
      ? allocationRows
          .filter((row) => row.allocationMethod === 'Unallocated')
          .reduce((sum, row) => sum + row.allocatedCost, 0)
      : null

    const allocationScopeTotal =
      allocatedCost !== null && unallocatedCost !== null
        ? allocatedCost + unallocatedCost
        : null

    const unallocatedSharePct =
      allocationScopeTotal !== null &&
      allocationScopeTotal > 0 &&
      unallocatedCost !== null
        ? Number(
            ((unallocatedCost / allocationScopeTotal) * 100).toFixed(2),
          )
        : null



    const matchingAnomalies = MOCK_ANOMALY_ALERTS.filter(
      (alert) =>
        alert.billingCurrency === filters.billingCurrency &&
        alert.costMeasure === filters.costMeasure &&
        inDateRange(alert.detectedDate, filters.dateRange) &&
        matchesProviders(alert.providerName, filters.providers) &&
        (alert.status === 'open' || alert.status === 'investigating'),
    )

    const bucket = MOCK_DATA_QUALITY_OVERVIEW.reconciliationBuckets.find(
      (b) => b.billingCurrency === filters.billingCurrency,
    )
        const supportsRetentionScope =
      filters.providers.length === 0 &&
      filters.dateRange.start <= '2026-11-24' &&
      filters.dateRange.end >= '2026-12-07'

    const recordRetentionRatePct =
      supportsRetentionScope && bucket && bucket.rawRecordCount > 0
        ? Number(
            ((bucket.curatedRecordCount / bucket.rawRecordCount) * 100).toFixed(2),
          )
        : null

    return {
      billingCurrency: filters.billingCurrency,
      selectedCostMeasure: filters.costMeasure,
      dateRange: { ...filters.dateRange },
      totalBilledCost,
      totalEffectiveCost,
      billedVsEffectiveVariance: totalBilledCost - totalEffectiveCost,
      creditsAndAdjustmentsTotal,
      allocatedCost,
      unallocatedCost,
      unallocatedSharePct,
      latestDailyChangePct,
      activeAnomalyCount: matchingAnomalies.length,
      highSeverityAnomalyCount: matchingAnomalies.filter(
        (a) => a.severity === 'high',
      ).length,
      recordRetentionRatePct,
      provenance: SYNTHETIC_PROVISIONAL_PROVENANCE,
    }
  }

  async getSpendSeries(
    filters: DashboardGlobalFilters,
  ): Promise<{ daily: DailySpendPoint[]; monthly: MonthlySpendPoint[] }> {
    const daily = MOCK_DAILY_SPEND.filter(
      (row) =>
        row.billingCurrency === filters.billingCurrency &&
        inDateRange(row.usageDate, filters.dateRange) &&
        matchesProviders(row.providerName, filters.providers),
    )

    const monthlyTotals = new Map<string, MonthlySpendPoint>()

    for (const row of daily) {
      const usageMonth = row.usageDate.slice(0, 7)
      const key = `${usageMonth}|${row.providerName}|${row.billingCurrency}`

      const existing = monthlyTotals.get(key)

      if (existing) {
        existing.billedCost += row.billedCost
        existing.effectiveCost += row.effectiveCost
        existing.creditsAndAdjustments += row.creditsAndAdjustments
      } else {
        monthlyTotals.set(key, {
          usageMonth,
          billingCurrency: row.billingCurrency,
          providerName: row.providerName,
          billedCost: row.billedCost,
          effectiveCost: row.effectiveCost,
          creditsAndAdjustments: row.creditsAndAdjustments,
          provenance: row.provenance,
        })
      }
    }

    const monthly = [...monthlyTotals.values()].sort(
      (a, b) => a.usageMonth.localeCompare(b.usageMonth),
    )

    return { daily, monthly }
  }
  async getProviderBreakdown(
    filters: DashboardGlobalFilters,
  ): Promise<ProviderSpendSummary[]> {
    const { daily } = await this.getSpendSeries(filters)

    const totals = new Map<string, ProviderSpendSummary>()

    const coversFullPeriod =
      filters.dateRange.start <= '2026-11-24' &&
      filters.dateRange.end >= '2026-12-07'

    for (const row of daily) {
      const key = `${row.providerName}|${row.billingCurrency}`
      const existing = totals.get(key)

      if (existing) {
        existing.billedCost += row.billedCost
        existing.effectiveCost += row.effectiveCost
        existing.creditsAndAdjustments += row.creditsAndAdjustments
      } else {
        const summary = coversFullPeriod
          ? MOCK_PROVIDER_SUMMARIES.find(
              (item) =>
                item.providerName === row.providerName &&
                item.billingCurrency === row.billingCurrency,
            )
          : undefined

        totals.set(key, {
          providerName: row.providerName,
          billingCurrency: row.billingCurrency,
          billedCost: row.billedCost,
          effectiveCost: row.effectiveCost,
          creditsAndAdjustments: row.creditsAndAdjustments,
          listCost: summary?.listCost ?? null,
          contractedCost: summary?.contractedCost ?? null,
          recordCount: summary?.recordCount ?? null,
          provenance: row.provenance,
        })
      }
    }

    return [...totals.values()]
  }

    async getServiceRegionBreakdown(
    filters: SpendExplorerFilters,
  ): Promise<ServiceRegionBreakdown[]> {
    const coversFullPeriod =
      filters.dateRange.start <= '2026-11-24' &&
      filters.dateRange.end >= '2026-12-07'

    if (!coversFullPeriod) {
      return []
    }

    return MOCK_SERVICE_REGION_BREAKDOWN.filter(
      (row) =>
        row.billingCurrency === filters.billingCurrency &&
        matchesProviders(row.providerName, filters.providers) &&
        (filters.serviceCategory === 'ALL' ||
          row.serviceCategory === filters.serviceCategory) &&
        (filters.regionName === 'ALL' ||
          row.regionName === filters.regionName) &&
        (filters.chargeCategory === 'ALL' ||
          row.chargeCategory === filters.chargeCategory),
    )
  }

    async getCostWaterfall(
    filters: DashboardGlobalFilters,
  ): Promise<CostWaterfallStep[]> {
    const coversFullPeriod =
      filters.dateRange.start <= '2026-11-24' &&
      filters.dateRange.end >= '2026-12-07'

    if (!coversFullPeriod || filters.providers.length > 0) {
      return []
    }

    return MOCK_COST_WATERFALL.filter(
      (step) => step.billingCurrency === filters.billingCurrency,
    )
  }

  async getBillingSampleRecords(
    filters: SpendExplorerFilters,
  ): Promise<FocusBillingRecord[]> {
    return MOCK_FOCUS_BILLING_RECORDS.filter(
      (row) =>
        row.billingCurrency === filters.billingCurrency &&
        inDateRange(row.chargePeriodStart.slice(0, 10), filters.dateRange) &&
        matchesProviders(row.providerName, filters.providers) &&
        (filters.serviceCategory === 'ALL' ||
          row.serviceCategory === filters.serviceCategory) &&
        (filters.regionName === 'ALL' || row.regionName === filters.regionName) &&
        (filters.chargeCategory === 'ALL' ||
          row.chargeCategory === filters.chargeCategory),
    )
  }

  async getTelemetryRecords(
    filters: UnitEconomicsFilters,
  ): Promise<TelemetryRecord[]> {
    return MOCK_TELEMETRY_RECORDS.filter(
      (row) =>
        inDateRange(row.usageDate, filters.dateRange) &&
        (filters.applicationId === 'ALL' ||
          row.applicationId === filters.applicationId) &&
        (filters.businessUnit === 'ALL' ||
          row.businessUnit === filters.businessUnit),
    )
  }

    async getUnitEconomics(filters: UnitEconomicsFilters): Promise<{
    daily: UnitEconomicsRecord[]
    monthly: MonthlyUnitEconomicsSummary[]
  }> {
    if (filters.providers.length > 0) {
      return { daily: [], monthly: [] }
    }

    const daily = MOCK_UNIT_ECONOMICS_RECORDS.filter(
      (row) =>
        row.billingCurrency === filters.billingCurrency &&
        row.costMeasure === filters.costMeasure &&
        row.denominatorType === filters.denominatorType &&
        inDateRange(row.usageDate, filters.dateRange) &&
        (filters.applicationId === 'ALL' ||
          row.applicationId === filters.applicationId) &&
        (filters.businessUnit === 'ALL' ||
          row.businessUnit === filters.businessUnit),
    )

    const monthly = MOCK_MONTHLY_UNIT_ECONOMICS.filter(
      (row) =>
        row.billingCurrency === filters.billingCurrency &&
        row.costMeasure === filters.costMeasure &&
        filters.dateRange.start <= `${row.usageMonth}-01` &&
        filters.dateRange.end >= `${row.usageMonth}-31` &&
        (filters.applicationId === 'ALL' ||
          row.applicationId === filters.applicationId) &&
        (filters.businessUnit === 'ALL' ||
          row.businessUnit === filters.businessUnit),
    )

    return { daily, monthly }
  }

      async getCostAllocation(filters: CostAllocationFilters): Promise<{
    summaries: AllocationSummaryItem[]
    flow: CostAllocationFlowData
    rules: CostAllocationRule[]
  }> {
    const coversFullPeriod =
      filters.dateRange.start <= '2026-11-24' &&
      filters.dateRange.end >= '2026-12-07'

    const filteredRows = MOCK_ALLOCATION_SUMMARIES.filter(
      (row) =>
        coversFullPeriod &&
        row.billingCurrency === filters.billingCurrency &&
        row.costMeasure === filters.costMeasure &&
        matchesProviders(row.providerName, filters.providers) &&
        (filters.businessUnit === 'ALL' ||
          row.businessUnit === filters.businessUnit) &&
        (filters.allocationMethod === 'ALL' ||
          row.allocationMethod === filters.allocationMethod),
    )

    const total = filteredRows.reduce(
      (sum, row) => sum + row.allocatedCost,
      0,
    )

    const summaries = filteredRows.map((row) => ({
      ...row,
      shareOfTotalPct:
        total > 0
          ? Number(((row.allocatedCost / total) * 100).toFixed(2))
          : 0,
    }))

    const rules = MOCK_ALLOCATION_RULES.filter(
      (rule) =>
        matchesProviders(rule.providerName, filters.providers) &&
        rule.effectiveFrom <= filters.dateRange.end &&
        (rule.effectiveTo === null ||
          rule.effectiveTo >= filters.dateRange.start) &&
        (filters.businessUnit === 'ALL' ||
          rule.businessUnit === filters.businessUnit) &&
        (filters.allocationMethod === 'ALL' ||
          rule.allocationMethod === filters.allocationMethod),
    )

    const nodes = new Map<
      string,
      CostAllocationFlowData['nodes'][number]
    >()

    const links = new Map<
      string,
      CostAllocationFlowData['links'][number]
    >()

    for (const row of summaries) {
      const providerId = `provider-${row.providerName}`
      const methodId = `method-${row.allocationMethod}`
      const appId = `app-${row.applicationId}-${row.businessUnit}`

      nodes.set(providerId, {
        id: providerId,
        label: row.providerName,
        stage: 'provider',
      })

      nodes.set(methodId, {
        id: methodId,
        label: row.allocationMethod,
        stage: 'method',
      })

      nodes.set(appId, {
        id: appId,
        label: `${row.applicationId} (${row.businessUnit})`,
        stage: 'application',
      })

      const segments = [
        { source: providerId, target: methodId },
        { source: methodId, target: appId },
      ]

      for (const segment of segments) {
        const key = `${segment.source}|${segment.target}`
        const existing = links.get(key)

        if (existing) {
          existing.value += row.allocatedCost
        } else {
          links.set(key, {
            ...segment,
            value: row.allocatedCost,
            allocationMethod: row.allocationMethod,
          })
        }
      }
    }

    const flow: CostAllocationFlowData = {
      billingCurrency: filters.billingCurrency,
      costMeasure: filters.costMeasure,
      nodes: [...nodes.values()],
      links: [...links.values()],
      provenance: SYNTHETIC_PROVISIONAL_PROVENANCE,
    }

    return { summaries, flow, rules }
  }

  async getAnomalies(filters: AnomalyFilters): Promise<{
    alerts: AnomalyAlertRecord[]
    timeline: AnomalyTimelinePoint[]
  }> {
    const alerts = MOCK_ANOMALY_ALERTS.filter(
      (alert) =>
        alert.billingCurrency === filters.billingCurrency &&
        alert.costMeasure === filters.costMeasure &&
        inDateRange(alert.detectedDate, filters.dateRange) &&
        matchesProviders(alert.providerName, filters.providers) &&
        (filters.severity === 'ALL' || alert.severity === filters.severity) &&
        (filters.status === 'ALL' || alert.status === filters.status),
    )

        const supportsTimelineScope =
      filters.providers.length === 0 &&
      filters.severity === 'ALL' &&
      filters.status === 'ALL'

    const timeline = supportsTimelineScope
      ? MOCK_ANOMALY_TIMELINE.filter(
          (point) =>
            point.billingCurrency === filters.billingCurrency &&
            point.costMeasure === filters.costMeasure &&
            inDateRange(point.usageDate, filters.dateRange),
        )
      : []

    return { alerts, timeline }
  }

  async getDataQuality(filters: DataQualityFilters): Promise<DataQualityOverview> {
    const reconciliationBuckets =
      filters.billingCurrency === 'ALL'
        ? [...MOCK_DATA_QUALITY_OVERVIEW.reconciliationBuckets]
        : MOCK_DATA_QUALITY_OVERVIEW.reconciliationBuckets.filter(
            (b) => b.billingCurrency === filters.billingCurrency,
          )

    const stagingIssues =
      filters.severity === 'ALL'
        ? [...MOCK_DATA_QUALITY_OVERVIEW.stagingIssues]
        : MOCK_DATA_QUALITY_OVERVIEW.stagingIssues.filter(
            (issue) => issue.severity === filters.severity,
          )

    return {
      ...MOCK_DATA_QUALITY_OVERVIEW,
      reconciliationBuckets,
      stagingIssues,
    }
  }
}
