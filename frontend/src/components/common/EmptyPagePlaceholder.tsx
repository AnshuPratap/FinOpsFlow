import { FolderKanban, Info } from 'lucide-react'
import type { NavItemConfig } from '../../types/navigation'

interface EmptyPagePlaceholderProps {
  page: NavItemConfig
}

/**
 * Clean empty-state placeholder rendered for each page during Phase 2B.
 * Clearly communicates the intended scope and reserved layout slots without
 * introducing mock billing records, synthetic KPIs, or chart components.
 */
export function EmptyPagePlaceholder({ page }: EmptyPagePlaceholderProps) {
  const Icon = page.icon

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6">
      {/* Primary empty-state panel */}
      <section
        aria-labelledby="empty-state-heading"
        className="rounded-2xl border border-dashed border-slate-700/90 bg-slate-900/50 p-6 sm:p-10"
      >
        <div className="mx-auto flex max-w-2xl flex-col items-center text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-sky-500/30 bg-sky-500/10 text-sky-400">
            <Icon className="h-7 w-7" aria-hidden="true" />
          </div>

          <span className="mt-4 inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-xs font-medium text-slate-300">
            <FolderKanban className="h-3.5 w-3.5 text-sky-400" aria-hidden="true" />
            Empty State · Awaiting Data &amp; Visualizations
          </span>

          <h2
            id="empty-state-heading"
            className="mt-4 text-xl font-semibold tracking-tight text-white sm:text-2xl"
          >
            {page.label} Workspace Ready
          </h2>

          <p className="mt-2 text-sm leading-relaxed text-slate-300">
            {page.description}
          </p>

          <div className="mt-5 inline-flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/80 px-3.5 py-2 text-xs text-slate-400">
            <Info className="h-3.5 w-3.5 shrink-0 text-sky-400" aria-hidden="true" />
            <span>Aligned contract: {page.schemaReference}</span>
          </div>
        </div>
      </section>

      {/* Structural reserved layout slots */}
      <section aria-label={`${page.label} reserved layout areas`}>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
            Reserved Layout Regions
          </h3>
          <span className="text-xs text-slate-500">
            No metrics or charts rendered in Phase 2B
          </span>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {page.plannedSlots.map((slot) => (
            <div
              key={slot.title}
              className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/60 p-5"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h4 className="text-sm font-semibold text-slate-100">
                    {slot.title}
                  </h4>
                  <span className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-[11px] font-medium text-slate-400">
                    Placeholder
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-400">
                  {slot.summary}
                </p>
              </div>

              <div
                aria-hidden="true"
                className="mt-5 h-16 rounded-lg border border-dashed border-slate-800 bg-slate-950/50"
              />
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
