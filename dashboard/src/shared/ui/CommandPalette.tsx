/**
 * CommandPalette — global ⌘K / Ctrl+K navigation overlay.
 *
 * Lists every navigation item the current user has permission to access
 * (via `usePermissions().canAccess`). Filters by fuzzy substring match
 * against label, section and keywords. Pure keyboard navigation:
 *   - ↑ / ↓  — move selection
 *   - Enter  — navigate
 *   - Esc    — close
 *   - ⌘K / Ctrl+K — toggle from anywhere
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { NAV_SECTIONS } from '../navigation'
import { usePermissions } from '../hooks/usePermissions'

interface CommandItem {
  label: string
  path: string
  section: string
  keywords: string[]
}

function normalize(s: string): string {
  return s
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
}

function matches(item: CommandItem, query: string): boolean {
  if (!query) return true
  const q = normalize(query)
  if (normalize(item.label).includes(q)) return true
  if (normalize(item.section).includes(q)) return true
  return item.keywords.some((k) => normalize(k).includes(q))
}

export function CommandPalette() {
  const navigate = useNavigate()
  const { canAccess } = usePermissions()
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [selected, setSelected] = useState(0)
  const inputRef = useRef<HTMLInputElement | null>(null)
  const listRef = useRef<HTMLDivElement | null>(null)

  const items = useMemo<CommandItem[]>(() => {
    const out: CommandItem[] = []
    for (const section of NAV_SECTIONS) {
      for (const item of section.items) {
        if (!canAccess(item.resource, item.action)) continue
        out.push({
          label: item.label,
          path: item.path,
          section: section.label,
          keywords: item.keywords ?? [],
        })
      }
    }
    return out
  }, [canAccess])

  const filtered = useMemo(() => items.filter((it) => matches(it, query)), [items, query])

  const close = useCallback(() => {
    setOpen(false)
    setQuery('')
    setSelected(0)
  }, [])

  // Global ⌘K / Ctrl+K toggle
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const isToggle = (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k'
      if (isToggle) {
        e.preventDefault()
        setOpen((prev) => !prev)
        return
      }
      if (e.key === 'Escape' && open) {
        e.preventDefault()
        close()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, close])

  // Reset selection whenever the filtered list changes
  useEffect(() => {
    setSelected(0)
  }, [query])

  // Autofocus input + scroll on open
  useEffect(() => {
    if (open) {
      // Defer to next tick so the input is in the DOM
      setTimeout(() => inputRef.current?.focus(), 0)
    }
  }, [open])

  // Keep selected item visible
  useEffect(() => {
    if (!open) return
    const el = listRef.current?.querySelector<HTMLElement>(`[data-cmd-index="${selected}"]`)
    el?.scrollIntoView({ block: 'nearest' })
  }, [selected, open])

  const onInputKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelected((s) => Math.min(s + 1, Math.max(filtered.length - 1, 0)))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelected((s) => Math.max(s - 1, 0))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      const target = filtered[selected]
      if (target) {
        navigate(target.path)
        close()
      }
    }
  }

  if (!open) return null

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      className="fixed inset-0 z-50 flex items-start justify-center pt-24 px-4 bg-black/60 backdrop-blur-sm"
      onClick={close}
    >
      <div
        className="w-full max-w-xl bg-zinc-900 border border-zinc-800 rounded-2xl shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 px-4 py-3 border-b border-zinc-800">
          <span aria-hidden className="text-zinc-500">⌘</span>
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={onInputKeyDown}
            placeholder="Buscar páginas... (Ctrl+K)"
            className="flex-1 bg-transparent text-sm text-white placeholder-zinc-600 outline-none"
            aria-label="Buscar páginas"
            aria-controls="command-palette-list"
            aria-activedescendant={
              filtered[selected] ? `command-palette-item-${selected}` : undefined
            }
          />
          <kbd className="text-[10px] font-mono text-zinc-500 border border-zinc-700 rounded px-1.5 py-0.5">
            ESC
          </kbd>
        </div>

        <div
          ref={listRef}
          id="command-palette-list"
          role="listbox"
          className="max-h-80 overflow-y-auto py-1"
        >
          {filtered.length === 0 ? (
            <p className="px-4 py-6 text-sm text-zinc-600 text-center">
              Nenhuma página encontrada para “{query}”.
            </p>
          ) : (
            filtered.map((item, i) => {
              const isActive = i === selected
              return (
                <button
                  key={item.path}
                  id={`command-palette-item-${i}`}
                  data-cmd-index={i}
                  role="option"
                  aria-selected={isActive}
                  type="button"
                  onMouseEnter={() => setSelected(i)}
                  onClick={() => {
                    navigate(item.path)
                    close()
                  }}
                  className={`w-full flex items-center justify-between px-4 py-2.5 text-left text-sm transition-colors ${
                    isActive ? 'bg-zinc-800 text-white' : 'text-zinc-300 hover:bg-zinc-800/60'
                  }`}
                >
                  <span className="truncate">{item.label}</span>
                  <span className="text-[10px] uppercase tracking-wider text-zinc-600 shrink-0 ml-3">
                    {item.section}
                  </span>
                </button>
              )
            })
          )}
        </div>

        <div className="flex items-center gap-3 px-4 py-2 border-t border-zinc-800 text-[10px] text-zinc-600">
          <span><kbd className="font-mono">↑↓</kbd> navegar</span>
          <span><kbd className="font-mono">↵</kbd> abrir</span>
          <span><kbd className="font-mono">esc</kbd> fechar</span>
        </div>
      </div>
    </div>
  )
}
