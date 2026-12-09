import { Menu } from 'lucide-react'
import type { NavItemConfig } from '../../types/navigation'

interface HeaderProps {
  currentPage: NavItemConfig
  onOpenMobileNav: () => void
}

/**
 * Top workspace header showing the mobile drawer trigger, selected page title,
 * and current shell status without placeholder metrics.
 */
export function Header({ currentPage, onOpenMobileNav }: HeaderProps) {
  const Icon = currentPage.icon

  return (
    <header className="border-b border-slate-800/90 bg-slate-900/60 px-4 py-4 backdrop-blur-xs sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3 sm:items-center">
          <button
            type="button"
            onClick={onOpenMobileNav}
            className="mt-0.5 inline-flex items-center justify-center rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-300 hover:bg-slate-800 hover:text-white md:hidden"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" aria-hidden="true" />
          </button>

          <div className="hidden h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-slate-700/80 bg-slate-950 text-sky-400 sm:flex">
            <Icon className="h-5 w-5" aria-hidden="true" />
          </div>

          <div>
            <h1 className="text-lg font-semibold tracking-tight text-white sm:text-xl">
              {currentPage.label}
            </h1>
            <p className="mt-0.5 text-xs text-slate-400 sm:text-sm">
              {currentPage.description}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="inline-flex items-center rounded-lg border border-slate-700/80 bg-slate-950/80 px-3 py-1.5 text-xs font-medium text-slate-300">
            Layout Shell · Phase 2B
          </span>
        </div>
      </div>
    </header>
  )
}
