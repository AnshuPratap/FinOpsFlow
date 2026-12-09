import { useEffect, useState } from 'react'
import { EmptyPagePlaceholder } from './components/common/EmptyPagePlaceholder'
import { Header } from './components/layout/Header'
import { MockDataBanner } from './components/layout/MockDataBanner'
import { Sidebar } from './components/layout/Sidebar'
import { NAV_ITEMS, NAV_ITEMS_BY_ID } from './config/navigation'
import type { PageId } from './types/navigation'

/**
 * Root FinOpsFlow dashboard shell managing sidebar state and React-state page navigation.
 */
function App() {
  const [activePage, setActivePage] = useState<PageId>('executive-overview')
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false)
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false)

  useEffect(() => {
    if (!isMobileNavOpen) return

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setIsMobileNavOpen(false)
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isMobileNavOpen])

  const currentPage = NAV_ITEMS_BY_ID[activePage]

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <MockDataBanner />

      <div className="flex flex-1 min-h-0">
        <Sidebar
          items={NAV_ITEMS}
          activePage={activePage}
          onSelectPage={setActivePage}
          isCollapsed={isSidebarCollapsed}
          onToggleCollapse={() => setIsSidebarCollapsed((prev) => !prev)}
          isMobileOpen={isMobileNavOpen}
          onCloseMobile={() => setIsMobileNavOpen(false)}
        />

        <div className="flex min-w-0 flex-1 flex-col">
          <Header
            currentPage={currentPage}
            onOpenMobileNav={() => setIsMobileNavOpen(true)}
          />

          <main className="flex-1 overflow-y-auto px-4 py-6 sm:px-6 lg:px-8">
            <EmptyPagePlaceholder page={currentPage} />
          </main>

          <footer className="border-t border-slate-900 px-4 py-3 text-center text-xs text-slate-500 sm:px-6">
            FinOpsFlow · Infotact Solutions · Dashboard Development Shell (Mock Data Only)
          </footer>
        </div>
      </div>
    </div>
  )
}

export default App
