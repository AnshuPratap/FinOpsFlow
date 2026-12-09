import type { LucideIcon } from 'lucide-react'

/** Identifiers for the six top-level FinOpsFlow dashboard views. */
export type PageId =
  | 'executive-overview'
  | 'spend-explorer'
  | 'unit-economics'
  | 'cost-allocation'
  | 'anomalies-alerts'
  | 'data-quality'

/** Configuration describing a navigation page and its empty-state placeholder slots. */
export interface NavItemConfig {
  id: PageId
  label: string
  description: string
  schemaReference: string
  icon: LucideIcon
  plannedSlots: readonly {
    title: string
    summary: string
  }[]
}
