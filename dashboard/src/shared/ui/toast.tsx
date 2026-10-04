/**
 * Global toast notifications.
 *
 * Usage:
 *   import { toast } from '@/shared/ui/toast'
 *   toast.success('Saved!')
 *   toast.error('Something broke')
 *
 * The `<Toaster />` component must be mounted once at the app root.
 * The store is exposed as a Zustand hook (`useToastStore`) and a
 * framework-agnostic `toast` object so non-React code (e.g. the axios
 * response interceptor) can fire notifications without importing React.
 */
import { useEffect } from 'react'
import { create } from 'zustand'

export type ToastVariant = 'success' | 'error' | 'info' | 'warning'

export interface Toast {
  id: string
  variant: ToastVariant
  message: string
  /** Auto-dismiss after this many ms. 0 = sticky. */
  duration: number
}

interface ToastState {
  toasts: Toast[]
  push: (variant: ToastVariant, message: string, duration?: number) => string
  dismiss: (id: string) => void
  clear: () => void
}

let counter = 0
function nextId(): string {
  counter += 1
  return `t_${Date.now().toString(36)}_${counter}`
}

const DEFAULT_DURATIONS: Record<ToastVariant, number> = {
  success: 3500,
  info: 3500,
  warning: 5000,
  error: 6000,
}

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  push: (variant, message, duration) => {
    const id = nextId()
    const item: Toast = {
      id,
      variant,
      message,
      duration: duration ?? DEFAULT_DURATIONS[variant],
    }
    set((state) => ({ toasts: [...state.toasts, item] }))
    return id
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
  clear: () => set({ toasts: [] }),
}))

/**
 * Framework-agnostic façade. Safe to import outside React render trees.
 */
export const toast = {
  success: (message: string, duration?: number) =>
    useToastStore.getState().push('success', message, duration),
  error: (message: string, duration?: number) =>
    useToastStore.getState().push('error', message, duration),
  info: (message: string, duration?: number) =>
    useToastStore.getState().push('info', message, duration),
  warning: (message: string, duration?: number) =>
    useToastStore.getState().push('warning', message, duration),
  dismiss: (id: string) => useToastStore.getState().dismiss(id),
  clear: () => useToastStore.getState().clear(),
}

const VARIANT_STYLES: Record<ToastVariant, { container: string; icon: string; label: string }> = {
  success: {
    container: 'border-emerald-500/40 bg-emerald-950/90',
    icon: 'text-emerald-400',
    label: 'Sucesso',
  },
  error: {
    container: 'border-red-500/40 bg-red-950/90',
    icon: 'text-red-400',
    label: 'Erro',
  },
  warning: {
    container: 'border-amber-500/40 bg-amber-950/90',
    icon: 'text-amber-400',
    label: 'Atenção',
  },
  info: {
    container: 'border-zinc-700 bg-zinc-900/95',
    icon: 'text-zinc-300',
    label: 'Info',
  },
}

const ICONS: Record<ToastVariant, string> = {
  success: '✓',
  error: '✕',
  warning: '!',
  info: 'i',
}

function ToastItem({ item }: { item: Toast }) {
  const dismiss = useToastStore((s) => s.dismiss)
  const styles = VARIANT_STYLES[item.variant]

  useEffect(() => {
    if (item.duration <= 0) return
    const timer = window.setTimeout(() => dismiss(item.id), item.duration)
    return () => window.clearTimeout(timer)
  }, [item.id, item.duration, dismiss])

  return (
    <div
      role={item.variant === 'error' ? 'alert' : 'status'}
      aria-live={item.variant === 'error' ? 'assertive' : 'polite'}
      className={`pointer-events-auto flex items-start gap-3 rounded-xl border px-4 py-3 shadow-lg backdrop-blur min-w-[280px] max-w-md text-sm text-white ${styles.container}`}
    >
      <span
        aria-hidden
        className={`shrink-0 w-5 h-5 inline-flex items-center justify-center rounded-full bg-white/5 font-bold text-xs ${styles.icon}`}
      >
        {ICONS[item.variant]}
      </span>
      <div className="flex-1 min-w-0">
        <p className="sr-only">{styles.label}:</p>
        <p className="break-words">{item.message}</p>
      </div>
      <button
        type="button"
        onClick={() => dismiss(item.id)}
        aria-label="Fechar notificação"
        className="shrink-0 text-zinc-500 hover:text-white transition-colors text-base leading-none"
      >
        ×
      </button>
    </div>
  )
}

export function Toaster() {
  const toasts = useToastStore((s) => s.toasts)
  if (toasts.length === 0) return null
  return (
    <div
      aria-label="Notificações"
      className="fixed top-4 right-4 z-[60] flex flex-col gap-2 pointer-events-none"
    >
      {toasts.map((t) => (
        <ToastItem key={t.id} item={t} />
      ))}
    </div>
  )
}
