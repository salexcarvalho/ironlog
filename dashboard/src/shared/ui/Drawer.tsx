/**
 * Drawer — accessible slide-in panel for mobile chrome (platform-v2 #6).
 *
 * Used by the responsive Layout shell that lands in PR 6.1 to host the
 * sidebar nav on viewports below `lg`. Closes on ESC and on backdrop tap;
 * traps focus inside the panel while open.
 */
import { useCallback, useEffect, useRef } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

interface DrawerProps {
  open: boolean
  onClose: () => void
  side?: 'left' | 'right'
  children: ReactNode
  ariaLabel?: string
}

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not([disabled])',
  'textarea:not([disabled])',
  'input:not([disabled])',
  'select:not([disabled])',
  '[tabindex]:not([tabindex="-1"])',
].join(',')

export function Drawer({
  open,
  onClose,
  side = 'left',
  children,
  ariaLabel,
}: DrawerProps) {
  const panelRef = useRef<HTMLDivElement | null>(null)
  const { t } = useTranslation()
  const resolvedAriaLabel = ariaLabel ?? t('drawer.label')

  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      if (!open) return
      if (event.key === 'Escape') {
        event.stopPropagation()
        onClose()
        return
      }
      if (event.key !== 'Tab' || !panelRef.current) return

      const focusable = Array.from(
        panelRef.current.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR),
      ).filter((el) => !el.hasAttribute('aria-hidden'))
      if (focusable.length === 0) {
        event.preventDefault()
        return
      }
      const first = focusable[0]
      const last = focusable[focusable.length - 1]
      const active = document.activeElement as HTMLElement | null
      if (event.shiftKey && active === first) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && active === last) {
        event.preventDefault()
        first.focus()
      }
    },
    [open, onClose],
  )

  useEffect(() => {
    if (!open) return
    document.addEventListener('keydown', handleKeyDown)
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    // Move focus to the first focusable element in the panel.
    const first = panelRef.current?.querySelector<HTMLElement>(FOCUSABLE_SELECTOR)
    first?.focus()
    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = previousOverflow
    }
  }, [open, handleKeyDown])

  if (!open) return null

  const sideClasses =
    side === 'left'
      ? 'left-0 border-r border-border'
      : 'right-0 border-l border-border'

  return (
    <div
      className="fixed inset-0 z-50"
      role="dialog"
      aria-modal="true"
      aria-label={resolvedAriaLabel}
    >
      <button
        type="button"
        aria-label={t('drawer.close')}
        onClick={onClose}
        className="absolute inset-0 h-full w-full bg-black/50"
      />
      <div
        ref={panelRef}
        className={`absolute top-0 ${sideClasses} h-full w-72 max-w-[85vw] bg-surface text-fg shadow-xl outline-none`}
        tabIndex={-1}
      >
        {children}
      </div>
    </div>
  )
}
