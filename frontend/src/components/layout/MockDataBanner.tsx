import { AlertTriangle } from 'lucide-react'

/**
 * Persistent top banner clearly indicating that the workspace is in mock/preview mode
 * and no real cloud billing, telemetry, or backend API data is connected.
 */
export function MockDataBanner() {
  return (
    <div
      role="status"
      aria-live="polite"
      className="border-b border-amber-500/40 bg-amber-500/10 px-4 py-2 text-xs sm:px-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" aria-hidden="true" />
          <span>
            <strong className="font-semibold text-amber-300">MOCK DATA ENVIRONMENT:</strong>{' '}
            Dashboard layout preview only — no real cloud billing records, telemetry, or backend services are connected.
          </span>
        </div>
        <span className="inline-flex items-center rounded-full border border-amber-400/50 bg-amber-500/20 px-2.5 py-0.5 text-[11px] font-semibold tracking-wider text-amber-200 uppercase">
          MOCK DATA
        </span>
      </div>
    </div>
  )
}
