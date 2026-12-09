import {
  ChevronLeft,
  ChevronRight,
  GitBranch,
  Layers,
  X,
} from 'lucide-react'
import type { NavItemConfig, PageId } from '../../types/navigation'

interface SidebarProps {
  items: readonly NavItemConfig[]
  activePage: PageId
  onSelectPage: (pageId: PageId) => void
  isCollapsed: boolean
  onToggleCollapse: () => void
  isMobileOpen: boolean
  onCloseMobile: () => void
}

/**
 * Responsive left navigation sidebar.
 * Supports collapsible icon-rail mode on tablet/desktop and a slide-over drawer on mobile.
 */
export function Sidebar({
  items,
  activePage,
  onSelectPage,
  isCollapsed,
  onToggleCollapse,
  isMobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const handleSelect = (pageId: PageId) => {
    onSelectPage(pageId)
    onCloseMobile()
  }

  return (
    <>
      {/* Mobile backdrop overlay */}
      {isMobileOpen ? (
        <div
          className="fixed inset-0 z-30 bg-slate-950/75 backdrop-blur-xs md:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      ) : null}

      <aside
        aria-label="Primary dashboard navigation"
        className={[
          'fixed inset-y-0 left-0 z-40 flex flex-col border-r border-slate-800/90 bg-slate-900/95 transition-all duration-200 md:static md:translate-x-0',
          isMobileOpen ? 'translate-x-0' : '-translate-x-full',
          isCollapsed ? 'w-64 md:w-20' : 'w-64',
        ].join(' ')}
      >
        {/* Brand header & collapse/close controls */}
        <div className="flex h-16 items-center justify-between border-b border-slate-800/90 px-4">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-sky-500/30 bg-sky-500/15 text-sky-400">
              <Layers className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className={isCollapsed ? 'md:hidden' : 'block'}>
              <span className="block text-sm font-bold tracking-tight text-white">
                FinOpsFlow
              </span>
              <span className="block text-[11px] text-slate-400">
                Cloud Cost UI
              </span>
            </div>
          </div>

          {/* Mobile close button */}
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100 md:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>

          {/* Desktop/tablet collapse toggle */}
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-expanded={!isCollapsed}
            aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="hidden rounded-lg border border-slate-800 bg-slate-950/60 p-1.5 text-slate-400 transition-colors hover:border-slate-700 hover:text-slate-100 md:inline-flex"
          >
            {isCollapsed ? (
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            ) : (
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
        </div>

        {/* Navigation links */}
        <nav className="flex-1 space-y-1.5 overflow-y-auto px-3 py-4">
          <p
            className={[
              'px-2.5 pb-1 text-[11px] font-semibold tracking-wider text-slate-500 uppercase',
              isCollapsed ? 'md:sr-only' : 'block',
            ].join(' ')}
          >
            Views
          </p>

          {items.map((item) => {
            const Icon = item.icon
            const isActive = item.id === activePage

            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleSelect(item.id)}
                aria-current={isActive ? 'page' : undefined}
                title={isCollapsed ? item.label : undefined}
                className={[
                  'group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition-colors',
                  isCollapsed ? 'md:justify-center md:px-2' : '',
                  isActive
                    ? 'border border-sky-500/30 bg-sky-500/15 text-sky-300 shadow-xs'
                    : 'border border-transparent text-slate-300 hover:bg-slate-800/70 hover:text-white',
                ].join(' ')}
              >
                <Icon
                  className={[
                    'h-4 w-4 shrink-0',
                    isActive
                      ? 'text-sky-400'
                      : 'text-slate-400 group-hover:text-slate-200',
                  ].join(' ')}
                  aria-hidden="true"
                />
                <span className={isCollapsed ? 'truncate md:hidden' : 'truncate'}>
                  {item.label}
                </span>
              </button>
            )
          })}
        </nav>

        {/* Sidebar footer */}
        <div className="border-t border-slate-800/90 p-3">
          <div
            title="Active branch: dashboard-development"
            className={[
              'flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/70 px-2.5 py-2 text-xs text-slate-400',
              isCollapsed ? 'md:justify-center md:px-2' : '',
            ].join(' ')}
          >
            <GitBranch className="h-3.5 w-3.5 shrink-0 text-sky-400" aria-hidden="true" />
            <span className={isCollapsed ? 'truncate md:hidden' : 'truncate'}>
              dashboard-development
            </span>
          </div>
        </div>
      </aside>
    </>
  )
}
