/**
 * IronLog Dashboard — Shared UI Component Library
 * Reusable, design-system-aligned components for all 25 modules.
 */
import { type ReactNode, type ButtonHTMLAttributes } from 'react'

// ── StatCard ──────────────────────────────────────────────────────────────────

interface StatCardProps {
  label: string
  value: string | number
  subtitle?: string
  /** Optional icon rendered top-right — pass an SVG/emoji string or element */
  icon?: ReactNode
  /** Accent colors: 'default' | 'success' | 'warning' | 'danger' */
  variant?: 'default' | 'success' | 'warning' | 'danger'
  /** Optional animated trend indicator */
  trend?: { value: number; label?: string }
}

const variantMap = {
  default: 'border-zinc-800 bg-gradient-to-br from-zinc-900/80 to-zinc-900/40',
  success: 'border-green-900/60 bg-gradient-to-br from-green-950/40 to-zinc-900/60',
  warning: 'border-yellow-900/60 bg-gradient-to-br from-yellow-950/30 to-zinc-900/60',
  danger: 'border-red-900/60 bg-gradient-to-br from-red-950/30 to-zinc-900/60',
}

const trendColorMap = {
  positive: 'text-green-400',
  negative: 'text-red-400',
  neutral: 'text-zinc-500',
}

export function StatCard({ label, value, subtitle, icon, variant = 'default', trend }: StatCardProps) {
  const trendColor = trend
    ? trend.value > 0
      ? trendColorMap.positive
      : trend.value < 0
        ? trendColorMap.negative
        : trendColorMap.neutral
    : null

  return (
    <div className={`relative border rounded-2xl p-5 card-elevated ${variantMap[variant]} transition-all duration-200 hover:scale-[1.01] hover:shadow-lg`}>
      <div className="flex items-start justify-between mb-3">
        <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">{label}</p>
        {icon && <span className="text-xl opacity-60">{icon}</span>}
      </div>
      <p className="text-3xl font-extrabold tabular-nums leading-none text-white">{value}</p>
      <div className="flex items-center gap-2 mt-2">
        {subtitle && <p className="text-xs text-zinc-600">{subtitle}</p>}
        {trend && (
          <span className={`text-xs font-semibold ${trendColor}`}>
            {trend.value > 0 ? '▲' : trend.value < 0 ? '▼' : '–'} {trend.label ?? `${Math.abs(trend.value)}%`}
          </span>
        )}
      </div>
      {/* Subtle brand glow on bottom left */}
      <div className="absolute bottom-0 left-0 w-1 h-6 rounded-bl-2xl" style={{ background: 'var(--brand-primary)' }} />
    </div>
  )
}

// ── Badge ─────────────────────────────────────────────────────────────────────

type BadgeVariant = 'default' | 'success' | 'warning' | 'danger' | 'info' | 'orange'

const badgeStyles: Record<BadgeVariant, string> = {
  default: 'bg-zinc-800 text-zinc-300 border-zinc-700',
  success: 'bg-green-950/60 text-green-400 border-green-900/50',
  warning: 'bg-yellow-950/60 text-yellow-400 border-yellow-900/40',
  danger: 'bg-red-950/60 text-red-400 border-red-900/40',
  info: 'bg-blue-950/60 text-blue-400 border-blue-900/40',
  orange: 'bg-orange-950/40 text-orange border-orange-900/30',
}

export function Badge({ children, variant = 'default' }: { children: ReactNode; variant?: BadgeVariant }) {
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${badgeStyles[variant]}`}>
      {children}
    </span>
  )
}

// ── Button ────────────────────────────────────────────────────────────────────

type BtnVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'success'

const btnStyles: Record<BtnVariant, string> = {
  primary: 'bg-orange text-white hover:bg-orange-dark shadow-md shadow-orange-900/30',
  secondary: 'bg-zinc-800 text-zinc-200 border border-zinc-700 hover:bg-zinc-700',
  ghost: 'text-zinc-400 hover:text-white hover:bg-zinc-800',
  danger: 'bg-red-950/50 text-red-400 border border-red-900/40 hover:bg-red-900/40',
  success: 'bg-green-950/50 text-green-400 border border-green-900/40 hover:bg-green-900/40',
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: BtnVariant
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
}

const btnSizeStyles = { sm: 'px-3 py-1.5 text-xs', md: 'px-4 py-2 text-sm', lg: 'px-6 py-3 text-base' }

export function Button({ variant = 'secondary', size = 'md', loading = false, children, disabled, className = '', ...props }: ButtonProps) {
  return (
    <button
      {...props}
      disabled={disabled || loading}
      className={`inline-flex items-center gap-2 rounded-lg font-medium transition-all duration-150 disabled:opacity-40 disabled:cursor-not-allowed ${btnStyles[variant]} ${btnSizeStyles[size]} ${className}`}
    >
      {loading && (
        <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
      )}
      {children}
    </button>
  )
}

// ── DataTable ─────────────────────────────────────────────────────────────────

interface Column<T> {
  key: string
  header: string
  render?: (row: T) => ReactNode
  align?: 'left' | 'right' | 'center'
}

interface DataTableProps<T extends object> {
  columns: Column<T>[]
  data: T[]
  keyExtractor: (row: T) => string
  emptyMessage?: string
  loading?: boolean
}

export function DataTable<T extends object>({
  columns, data, keyExtractor, emptyMessage = 'Nenhum dado encontrado.', loading,
}: DataTableProps<T>) {
  if (loading) {
    return (
      <div className="card-elevated border border-zinc-800 rounded-2xl overflow-hidden animate-pulse">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="h-12 border-b border-zinc-800/60 bg-zinc-900/50" />
        ))}
      </div>
    )
  }

  return (
    <div className="card-elevated border border-zinc-800 rounded-2xl overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-zinc-800 bg-zinc-900/60">
              {columns.map((col) => (
                <th
                  key={col.key}
                  className={`px-5 py-3 text-[11px] uppercase tracking-wider font-semibold text-zinc-500 text-${col.align ?? 'left'}`}
                >
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="text-center py-12 text-zinc-600">
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              data.map((row) => (
                <tr
                  key={keyExtractor(row)}
                  className="border-b border-zinc-800/50 hover:bg-zinc-800/30 transition-colors group"
                >
                  {columns.map((col) => (
                    <td key={col.key} className={`px-5 py-3.5 text-${col.align ?? 'left'}`}>
                      {col.render ? col.render(row) : String((row as Record<string, unknown>)[col.key] ?? '—')}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// ── SectionHeader ─────────────────────────────────────────────────────────────

interface SectionHeaderProps {
  title: string
  subtitle?: string
  actions?: ReactNode
}

export function SectionHeader({ title, subtitle, actions }: SectionHeaderProps) {
  return (
    <div className="flex items-start justify-between mb-6">
      <div>
        <h2 className="text-2xl font-extrabold text-white">{title}</h2>
        {subtitle && <p className="text-sm text-zinc-500 mt-0.5">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  )
}

// ── FilterPills ───────────────────────────────────────────────────────────────

interface FilterPillsProps {
  options: { label: string; value: string }[]
  value: string
  onChange: (v: string) => void
}

export function FilterPills({ options, value, onChange }: FilterPillsProps) {
  return (
    <div className="flex gap-1.5 flex-wrap">
      {options.map((opt) => (
        <button
          key={opt.value}
          onClick={() => onChange(opt.value)}
          className={`px-3.5 py-1.5 rounded-full text-xs font-semibold border transition-all duration-150 ${
            value === opt.value
              ? 'bg-orange text-white border-transparent shadow-sm shadow-orange-900/30'
              : 'bg-zinc-900 text-zinc-400 border-zinc-800 hover:border-zinc-600 hover:text-zinc-200'
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  )
}

// ── EmptyState ────────────────────────────────────────────────────────────────

export function EmptyState({ icon = '📭', title, description }: { icon?: string; title: string; description?: string }) {
  return (
    <div className="card-elevated border border-zinc-800 rounded-2xl flex flex-col items-center justify-center py-16 px-8 text-center">
      <span className="text-5xl mb-4 opacity-30">{icon}</span>
      <p className="text-zinc-400 font-semibold">{title}</p>
      {description && <p className="text-zinc-600 text-sm mt-1">{description}</p>}
    </div>
  )
}

// ── LoadingSpinner ────────────────────────────────────────────────────────────

export function LoadingSpinner({ message = 'Carregando...' }: { message?: string }) {
  return (
    <div className="flex flex-col items-center justify-center h-64 gap-3">
      <div className="w-8 h-8 rounded-full border-2 border-zinc-700 border-t-orange animate-spin" />
      <p className="text-sm text-zinc-600">{message}</p>
    </div>
  )
}

// ── AlertBanner ───────────────────────────────────────────────────────────────

type AlertVariant = 'info' | 'warning' | 'danger' | 'success'
const alertStyles: Record<AlertVariant, string> = {
  info: 'bg-blue-950/40 border-blue-900/40 text-blue-300',
  warning: 'bg-yellow-950/40 border-yellow-900/40 text-yellow-300',
  danger: 'bg-red-950/40 border-red-900/40 text-red-300',
  success: 'bg-green-950/40 border-green-900/40 text-green-300',
}

export function AlertBanner({ variant = 'info', children }: { variant?: AlertVariant; children: ReactNode }) {
  return (
    <div className={`border rounded-xl px-4 py-3 text-sm ${alertStyles[variant]}`}>
      {children}
    </div>
  )
}
