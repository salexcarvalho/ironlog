import { useEffect, useState } from 'react'
import { Outlet, Link, useLocation } from 'react-router-dom'
import { TenantSwitcher } from './TenantSwitcher'
import { CommandPalette } from './CommandPalette'
import { useAuthStore } from '../../shared/hooks/useAuthStore'
import { useBrandingTheme } from '../../shared/hooks/useBrandingTheme'
import { usePermissions } from '../../shared/hooks/usePermissions'
import { NAV_SECTIONS } from '../../shared/navigation'

const SECTION_STATE_KEY = 'ironlog_sidebar_collapsed_v1'

function readCollapsedState(): Record<string, boolean> {
  try {
    const raw = localStorage.getItem(SECTION_STATE_KEY)
    if (!raw) return {}
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? (parsed as Record<string, boolean>) : {}
  } catch {
    return {}
  }
}

function writeCollapsedState(state: Record<string, boolean>): void {
  try {
    localStorage.setItem(SECTION_STATE_KEY, JSON.stringify(state))
  } catch {
    // ignore (private mode / quota)
  }
}

export function Layout() {
  const location = useLocation()
  const { user, logout } = useAuthStore()
  const { theme } = useBrandingTheme()
  const { canAccess } = usePermissions()

  const visibleSections = NAV_SECTIONS
    .map((section) => ({
      ...section,
      items: section.items.filter((item) => canAccess(item.resource, item.action)),
    }))
    .filter((section) => section.items.length > 0)

  const [collapsed, setCollapsed] = useState<Record<string, boolean>>(() => readCollapsedState())

  useEffect(() => {
    writeCollapsedState(collapsed)
  }, [collapsed])

  // Auto-expand the section that contains the active route so the user
  // never lands on a page whose nav entry is hidden.
  useEffect(() => {
    const activeSection = NAV_SECTIONS.find((s) =>
      s.items.some((i) => i.path === location.pathname),
    )
    if (!activeSection) return
    setCollapsed((prev) => (prev[activeSection.label] ? { ...prev, [activeSection.label]: false } : prev))
  }, [location.pathname])

  const toggleSection = (label: string) => {
    setCollapsed((prev) => ({ ...prev, [label]: !prev[label] }))
  }

  return (
    <div className="flex min-h-screen bg-zinc-950">
      <CommandPalette />
      {/* Sidebar */}
      <aside className="w-64 border-r border-zinc-800 bg-zinc-900/95 backdrop-blur p-4 flex flex-col overflow-y-auto">
        <div className="mb-6">
          <div className="card-elevated rounded-xl p-3">
            <div className="flex items-center gap-3">
              {theme.logoUrl ? (
                <img
                  src={theme.logoUrl}
                  alt={`${theme.appName} logo`}
                  className="w-9 h-9 rounded-md object-cover bg-zinc-800"
                  onError={(e) => {
                    ;(e.target as HTMLImageElement).style.display = 'none'
                  }}
                />
              ) : (
                <div className="w-9 h-9 rounded-md brand-strip flex items-center justify-center text-xs font-bold">
                  {theme.appName.slice(0, 2).toUpperCase()}
                </div>
              )}
              <div>
                <h1 className="text-lg font-extrabold leading-tight text-orange">{theme.appName}</h1>
                <p className="text-[11px] text-zinc-500">Dashboard de Gestão</p>
              </div>
            </div>
          </div>
        </div>

        <TenantSwitcher />

        <nav className="flex-1 mt-4 space-y-3">
          {visibleSections.map((section) => {
            const isCollapsed = !!collapsed[section.label]
            const sectionId = `nav-section-${section.label.toLowerCase()}`
            return (
              <div key={section.label}>
                <button
                  type="button"
                  onClick={() => toggleSection(section.label)}
                  aria-expanded={!isCollapsed}
                  aria-controls={sectionId}
                  className="w-full flex items-center justify-between text-[10px] uppercase tracking-wider text-zinc-600 hover:text-zinc-400 mb-1 px-3 py-1 rounded transition-colors"
                >
                  <span className="flex items-center gap-2">
                    <span>{section.label}</span>
                    <span className="text-zinc-700 normal-case tracking-normal text-[10px]">
                      ({section.items.length})
                    </span>
                  </span>
                  <span aria-hidden className={`text-zinc-600 transition-transform ${isCollapsed ? '' : 'rotate-90'}`}>
                    ▸
                  </span>
                </button>
                {!isCollapsed && (
                  <div id={sectionId}>
                    {section.items.map((item) => (
                      <Link
                        key={item.path}
                        to={item.path}
                        className={`block px-3 py-1.5 rounded-md text-sm mb-0.5 transition-colors ${
                          location.pathname === item.path
                            ? 'bg-zinc-800 text-white border border-zinc-700'
                            : 'text-zinc-400 hover:text-white hover:bg-zinc-800'
                        }`}
                      >
                        {item.label}
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            )
          })}
        </nav>

        <div className="border-t border-zinc-800 pt-4 mt-4">
          <p className="text-xs text-zinc-500 mb-2 truncate">{user?.name}</p>
          <button
            onClick={logout}
            className="w-full text-left text-sm text-zinc-400 hover:text-white transition-colors"
          >
            Sair
          </button>
          <p className="text-[10px] text-zinc-600 mt-3">
            Pressione{' '}
            <kbd className="font-mono border border-zinc-700 rounded px-1 py-0.5 text-zinc-500">⌘K</kbd>{' '}
            para buscar
          </p>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 p-6 md:p-8 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
