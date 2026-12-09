import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  GitBranch,
  Layers,
  ShieldCheck,
} from 'lucide-react'

const STACK_ITEMS = [
  { name: 'React + TypeScript', role: 'Component UI & schema-safe types' },
  { name: 'Vite', role: 'Fast dev server & production bundler' },
  { name: 'Tailwind CSS', role: 'Responsive utility styling' },
  { name: 'Apache ECharts', role: 'Trends, Sankey & waterfall charts' },
  { name: 'Lucide React', role: 'Consistent dashboard iconography' },
]

const PLANNED_MODULES = [
  {
    icon: BarChart3,
    title: 'Cloud Spend & FOCUS 1.0 Views',
    status: 'Planned — Phase 2B+',
  },
  {
    icon: Layers,
    title: 'Cost Allocation & Sankey Flow',
    status: 'Planned — Phase 2B+',
  },
  {
    icon: Activity,
    title: 'Unit Economics (DAU & API Calls)',
    status: 'Planned — Phase 2B+',
  },
  {
    icon: ShieldCheck,
    title: 'Anomalies & Data Quality Checks',
    status: 'Planned — Phase 2B+',
  },
]

function App() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Clearly visible Mock Data notice banner */}
      <div
        role="status"
        aria-live="polite"
        className="border-b border-amber-500/40 bg-amber-500/10 px-4 py-2.5"
      >
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2 text-xs sm:text-sm">
          <div className="flex items-center gap-2 text-amber-200">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" aria-hidden="true" />
            <span>
              <strong className="font-semibold text-amber-300">MOCK DATA MODE:</strong>{' '}
              Frontend workspace initialized. No live cloud billing, telemetry, or backend APIs are connected.
            </span>
          </div>
          <span className="inline-flex items-center rounded-full border border-amber-400/50 bg-amber-500/20 px-2.5 py-0.5 text-xs font-semibold tracking-wide text-amber-200">
            MOCK DATA
          </span>
        </div>
      </div>

      {/* Main welcome container */}
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center px-6 py-12">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 shadow-2xl shadow-slate-950/60">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-6">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-sky-500/30 bg-sky-500/10 px-3 py-1 text-xs font-medium text-sky-300">
                <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
                Branch: dashboard-development
              </div>
              <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
                FinOpsFlow
              </h1>
              <p className="mt-2 max-w-2xl text-sm text-slate-300 sm:text-base">
                Cloud Cost Intelligence &amp; Unit Economics Dashboard workspace. Ready for modular
                visualization development aligned with the team&apos;s FOCUS 1.0 schema.
              </p>
            </div>

            <div className="inline-flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2 text-xs font-medium text-emerald-300">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
              Phase 2A Initialized
            </div>
          </div>

          {/* Technology Stack & Planned Scope */}
          <div className="mt-8 grid gap-6 md:grid-cols-2">
            <section aria-labelledby="stack-heading" className="rounded-xl border border-slate-800 bg-slate-950/60 p-5">
              <h2 id="stack-heading" className="text-sm font-semibold uppercase tracking-wider text-slate-300">
                Configured Frontend Stack
              </h2>
              <ul className="mt-4 space-y-3">
                {STACK_ITEMS.map((item) => (
                  <li key={item.name} className="flex items-start justify-between gap-3 text-sm">
                    <span className="font-medium text-white">{item.name}</span>
                    <span className="text-right text-xs text-slate-400">{item.role}</span>
                  </li>
                ))}
              </ul>
            </section>

            <section aria-labelledby="roadmap-heading" className="rounded-xl border border-slate-800 bg-slate-950/60 p-5">
              <h2 id="roadmap-heading" className="text-sm font-semibold uppercase tracking-wider text-slate-300">
                Upcoming Dashboard Views
              </h2>
              <ul className="mt-4 space-y-3">
                {PLANNED_MODULES.map((mod) => {
                  const Icon = mod.icon
                  return (
                    <li key={mod.title} className="flex items-center justify-between gap-3 text-sm">
                      <span className="flex items-center gap-2.5 text-slate-200">
                        <Icon className="h-4 w-4 shrink-0 text-sky-400" aria-hidden="true" />
                        {mod.title}
                      </span>
                      <span className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-400">
                        {mod.status}
                      </span>
                    </li>
                  )
                })}
              </ul>
            </section>
          </div>
        </div>
      </main>

      <footer className="border-t border-slate-900 px-6 py-4 text-center text-xs text-slate-500">
        FinOpsFlow · Infotact Solutions Internship · Dashboard Initialization Preview (Mock Data Only)
      </footer>
    </div>
  )
}

export default App
