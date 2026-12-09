import {
  Activity,
  BellRing,
  Compass,
  LayoutDashboard,
  Network,
  ShieldCheck,
} from 'lucide-react'
import type { NavItemConfig, PageId } from '../types/navigation'

/** Ordered navigation configuration for the six FinOpsFlow dashboard pages. */
export const NAV_ITEMS: readonly NavItemConfig[] = [
  {
    id: 'executive-overview',
    label: 'Executive Overview',
    description:
      'High-level summary of cloud spend, allocation coverage, unit efficiency, and active investigation signals.',
    schemaReference: 'FOCUS 1.0 · EffectiveCost & BilledCost · Summary Layer',
    icon: LayoutDashboard,
    plannedSlots: [
      {
        title: 'KPI Summary Strip',
        summary: 'Reserved for currency-qualified spend, allocation coverage, and signal counts.',
      },
      {
        title: 'Spend Trajectory Panel',
        summary: 'Reserved for daily and monthly cost trend visualization by provider.',
      },
      {
        title: 'Module Status Highlights',
        summary: 'Reserved for top service movers, unallocated ratio, and recent alerts.',
      },
    ],
  },
  {
    id: 'spend-explorer',
    label: 'Spend Explorer',
    description:
      'Multi-dimensional breakdown of cloud charges across providers, services, regions, accounts, and pricing models.',
    schemaReference: 'FOCUS 1.0 · ProviderName, ServiceCategory, ServiceName, RegionName',
    icon: Compass,
    plannedSlots: [
      {
        title: 'Dimensional Filter Bar',
        summary: 'Reserved for provider, service category, region, and charge category selectors.',
      },
      {
        title: 'Provider & Service Breakdown',
        summary: 'Reserved for comparative service and regional spend distribution.',
      },
      {
        title: 'Charge & Pricing Detail Table',
        summary: 'Reserved for drill-down inspection of billing line items.',
      },
    ],
  },
  {
    id: 'unit-economics',
    label: 'Unit Economics',
    description:
      'Efficiency views pairing allocated cloud cost with application telemetry such as daily active users and API calls.',
    schemaReference: 'Unit Economics Output · UsageDate, ApplicationId, ActiveUsers, ApiCalls',
    icon: Activity,
    plannedSlots: [
      {
        title: 'Cost per Active User Slot',
        summary: 'Reserved for application-level daily cost per active user trends.',
      },
      {
        title: 'Cost per API Call Slot',
        summary: 'Reserved for API call volume vs. unit cost efficiency tracking.',
      },
      {
        title: 'Telemetry Coverage Guardrails',
        summary: 'Reserved for zero-denominator and missing-telemetry status indicators.',
      },
    ],
  },
  {
    id: 'cost-allocation',
    label: 'Cost Allocation',
    description:
      'Trace how cloud expenses flow from providers and accounts into applications and business units, including unallocated spend.',
    schemaReference: 'Cost Allocation Schema · AllocationMethod, AllocationWeight, ApplicationId',
    icon: Network,
    plannedSlots: [
      {
        title: 'Allocation Flow Diagram',
        summary: 'Reserved for provider-to-application Sankey attribution visualization.',
      },
      {
        title: 'Direct vs. Shared vs. Unallocated',
        summary: 'Reserved for allocation method breakdown without hiding unmapped spend.',
      },
      {
        title: 'Reconciliation Waterfall',
        summary: 'Reserved for list, contracted, billed, and effective cost bridge.',
      },
    ],
  },
  {
    id: 'anomalies-alerts',
    label: 'Anomalies & Alerts',
    description:
      'Investigation queue highlighting unusual daily cost changes and signals awaiting team review.',
    schemaReference: 'Anomaly Investigation Signals · Pending Unit Economics & ML Contract',
    icon: BellRing,
    plannedSlots: [
      {
        title: 'Anomaly Timeline View',
        summary: 'Reserved for expected baseline range and flagged cost movement markers.',
      },
      {
        title: 'Signal Severity Breakdown',
        summary: 'Reserved for open investigation signal counts grouped by severity.',
      },
      {
        title: 'Investigation Queue Table',
        summary: 'Reserved for reviewable anomaly records with driver context.',
      },
    ],
  },
  {
    id: 'data-quality',
    label: 'Data Quality',
    description:
      'Schema validation status, currency separation checks, tag integrity, and staging issue visibility.',
    schemaReference: 'Staging Quality · stg.billing_issues & FOCUS Data Quality Reports',
    icon: ShieldCheck,
    plannedSlots: [
      {
        title: 'Validation Rule Summary',
        summary: 'Reserved for FOCUS 1.0 completeness and rule-check outcomes.',
      },
      {
        title: 'Currency & Null Buckets',
        summary: 'Reserved for isolated missing-currency and null-token counts.',
      },
      {
        title: 'Staging Issue Log',
        summary: 'Reserved for field-level rule codes, severities, and affected outputs.',
      },
    ],
  },
]

/** Fast lookup map from page identifier to its navigation configuration. */
export const NAV_ITEMS_BY_ID: Record<PageId, NavItemConfig> = NAV_ITEMS.reduce(
  (acc, item) => {
    acc[item.id] = item
    return acc
  },
  {} as Record<PageId, NavItemConfig>,
)
