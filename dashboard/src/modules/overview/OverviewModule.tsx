/** Dashboard overview — engagement metrics + weekly volume + alerts */
import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, AreaChart, Area,
} from 'recharts'
import { api } from '../../infra/api'
import { StatCard, SectionHeader, LoadingSpinner, AlertBanner } from '../../shared/ui/components'
import { useBrandingTheme } from '../../shared/hooks/useBrandingTheme'

interface VolumeDataPoint {
  date: string
  total_volume_kg: number
  session_count: number
}

interface Alert {
  type: 'premium_expiring' | 'pending_review' | 'gdpr_request' | 'no_show_spike'
  message: string
  count: number
}

interface Gym {
  id: string
  name: string
  slug: string
  status: string
}

interface EngagementStats {
  avg_streak: number
  best_streak: number
  workouts_today: number
  workouts_this_week: number
  active_members_pct: number
  premium_conversion_rate: number
}

interface LeaderboardEntry {
  name: string
  workouts: number
  streak?: number
}

interface GrowthPoint {
  date: string
  session_count: number
  total_volume_kg: number
}

interface OverviewData {
  gym: Gym
  total_members: number
  active_members: number
  total_workouts_this_week: number
  total_workouts_this_month: number
  no_show_rate: number
  weekly_volume: VolumeDataPoint[]
  top_exercises: { label: string; value: number }[]
  leaderboard?: LeaderboardEntry[]
  growth?: GrowthPoint[]
  engagement?: EngagementStats
  alerts?: Alert[]
  timestamp: string
}

const TOOLTIP_STYLE = {
  backgroundColor: '#111318',
  border: '1px solid rgba(255,255,255,0.08)',
  borderRadius: '12px',
  fontSize: '12px',
  color: '#f4f4f5',
}

function formatWeekDate(dateStr: string): string {
  const d = new Date(dateStr + 'T00:00:00')
  return d.toLocaleDateString('pt-BR', { weekday: 'short', day: 'numeric' })
}

function GymStatusBadge({ status }: { status: string }) {
  const isActive = status === 'active'
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-0.5 rounded-full border
      ${isActive
        ? 'bg-green-950/50 text-green-400 border-green-900/50'
        : 'bg-zinc-800 text-zinc-400 border-zinc-700'}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${isActive ? 'bg-green-400 animate-pulse' : 'bg-zinc-500'}`} />
      {isActive ? 'Ativa' : status}
    </span>
  )
}

function AlertWidget({ alerts }: { alerts: Alert[] }) {
  if (!alerts || alerts.length === 0) {
    return (
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
        <h3 className="text-sm font-semibold text-zinc-400 mb-3">⚠️ Alertas</h3>
        <p className="text-xs text-zinc-600">Nenhum alerta pendente.</p>
      </div>
    )
  }

  const alertIcons: Record<string, string> = {
    premium_expiring: '💎',
    pending_review: '📋',
    gdpr_request: '🔒',
    no_show_spike: '📉',
  }
  const alertColors: Record<string, string> = {
    premium_expiring: 'border-yellow-800 bg-yellow-950/30',
    pending_review: 'border-blue-800 bg-blue-950/30',
    gdpr_request: 'border-red-800 bg-red-950/30',
    no_show_spike: 'border-orange-800 bg-orange-950/30',
  }

  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
      <h3 className="text-sm font-semibold text-zinc-400 mb-3">⚠️ Alertas ({alerts.length})</h3>
      <div className="space-y-2">
        {alerts.map((alert, i) => (
          <div
            key={i}
            className={`flex items-center gap-3 p-2 rounded-lg border ${alertColors[alert.type] || 'border-zinc-700 bg-zinc-800'}`}
          >
            <span className="text-lg">{alertIcons[alert.type] || '📌'}</span>
            <div className="flex-1 min-w-0">
              <p className="text-xs text-zinc-300 truncate">{alert.message}</p>
            </div>
            {alert.count > 0 && (
              <span className="text-xs font-bold text-zinc-400 bg-zinc-800 px-2 py-0.5 rounded-full">
                {alert.count}
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

function WeeklyHeatmap({ data, brandColor }: { data: VolumeDataPoint[]; brandColor: string }) {
  const max = Math.max(...data.map((d) => d.session_count), 1)
  // Convert hex (#RRGGBB) to rgba(r,g,b,a) for variable alpha intensity.
  const hex = brandColor.replace('#', '')
  const r = parseInt(hex.slice(0, 2), 16) || 255
  const g = parseInt(hex.slice(2, 4), 16) || 107
  const b = parseInt(hex.slice(4, 6), 16) || 53
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
      <p className="text-xs uppercase tracking-wider font-semibold text-zinc-500 mb-3">Heatmap Semanal</p>
      <div className="grid grid-cols-7 gap-2">
        {data.map((d) => {
          const intensity = d.session_count / max
          const alpha = Math.max(0.12, Math.min(0.85, intensity))
          return (
            <div key={d.date} className="flex flex-col items-center gap-2">
              <div
                className="w-9 h-9 rounded-lg border border-zinc-800"
                style={{ backgroundColor: `rgba(${r},${g},${b},${alpha})` }}
                title={`${formatWeekDate(d.date)} • ${d.session_count} treinos`}
              />
              <span className="text-[10px] text-zinc-500">{formatWeekDate(d.date).split(' ')[0]}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function TopLeaderboard({ entries }: { entries: LeaderboardEntry[] }) {
  if (!entries || entries.length === 0) {
    return (
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
        <p className="text-xs uppercase tracking-wider font-semibold text-zinc-500 mb-2">Top 3 da Semana</p>
        <p className="text-xs text-zinc-600">Sem dados suficientes para leaderboard.</p>
      </div>
    )
  }
  const top = entries.slice(0, 3)
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
      <p className="text-xs uppercase tracking-wider font-semibold text-zinc-500 mb-3">Top 3 da Semana</p>
      <div className="space-y-2">
        {top.map((entry, i) => (
          <div key={`${entry.name}-${i}`} className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="text-lg">{i === 0 ? '🥇' : i === 1 ? '🥈' : '🥉'}</span>
              <span className="text-sm text-zinc-200">{entry.name}</span>
            </div>
            <span className="text-xs text-zinc-500">{entry.workouts} treinos</span>
          </div>
        ))}
      </div>
    </div>
  )
}

function EngagementCard({
  label,
  value,
  subtitle,
  icon,
  trend,
}: {
  label: string
  value: string | number
  subtitle?: string
  icon: string
  trend?: { value: number; label: string; positive?: boolean }
}) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-zinc-500">{label}</p>
          <p className="text-3xl font-bold mt-2">{value}</p>
          {subtitle && <p className="text-xs text-zinc-600 mt-1">{subtitle}</p>}
        </div>
        <span className="text-2xl">{icon}</span>
      </div>
      {trend && (
        <p className={`text-xs mt-2 ${trend.positive !== false ? 'text-green-400' : 'text-red-400'}`}>
          {trend.label}
        </p>
      )}
    </div>
  )
}

export function OverviewModule() {
  const { theme } = useBrandingTheme()
  const brandColor = theme.primary

  const { data, isLoading, error } = useQuery({
    queryKey: ['overview'],
    queryFn: async () => {
      const res = await api.get('/management/overview')
      return (res.data.data ?? res.data) as OverviewData
    },
  })

  if (isLoading) return <LoadingSpinner message="Carregando overview da academia..." />

  if (error) {
    return (
      <AlertBanner variant="danger">
        Erro ao carregar overview. Verifique se você selecionou uma academia no menu lateral.
      </AlertBanner>
    )
  }

  if (!data) return null

  const hasVolumeData = data.weekly_volume.some((d) => d.total_volume_kg > 0)
  const hasTopExercises = data.top_exercises.length > 0
  const activePct = data.total_members > 0
    ? Math.round((data.active_members / data.total_members) * 100)
    : 0
  const engagement = data.engagement
  const alerts = data.alerts
  const leaderboard = data.leaderboard ?? []
  const growth = data.growth ?? data.weekly_volume.map((d) => ({
    date: d.date,
    session_count: d.session_count,
    total_volume_kg: d.total_volume_kg,
  }))

  return (
    <div>
      {/* Header */}
      <SectionHeader
        title={data.gym.name}
        subtitle={`@${data.gym.slug}`}
        actions={<GymStatusBadge status={data.gym.status} />}
      />

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard
          label="Total de Membros"
          value={data.total_members}
          subtitle={`${data.active_members} ativos`}
          icon="👥"
          trend={{ value: activePct, label: `${activePct}% ativos` }}
        />
        <StatCard
          label="Treinos esta Semana"
          value={data.total_workouts_this_week}
          icon="🏋️"
          variant="default"
        />
        <StatCard
          label="Treinos este Mês"
          value={data.total_workouts_this_month}
          icon="📅"
          variant="default"
        />
        <StatCard
          label="No-Show Rate"
          value={`${(data.no_show_rate * 100).toFixed(1)}%`}
          subtitle="Membros sem treino na semana"
          icon="⚠️"
          variant={data.no_show_rate > 0.3 ? 'danger' : data.no_show_rate > 0.15 ? 'warning' : 'success'}
        />
      </div>

      {/* Engagement Row (if available) */}
      {engagement && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <EngagementCard
            label="Streak Médio"
            value={`${engagement.avg_streak} dias`}
            icon="🔥"
            trend={{ value: engagement.best_streak, label: `Recorde: ${engagement.best_streak} dias` }}
          />
          <EngagementCard
            label="Treinos Hoje"
            value={engagement.workouts_today}
            icon="📊"
            subtitle={`${engagement.workouts_this_week} esta semana`}
          />
          <EngagementCard
            label="Taxa de Atividade"
            value={`${engagement.active_members_pct}%`}
            icon="💪"
            trend={{
              value: engagement.active_members_pct,
              label: 'membros ativos',
              positive: engagement.active_members_pct > 60,
            }}
          />
          <EngagementCard
            label="Conversão Premium"
            value={`${engagement.premium_conversion_rate}%`}
            icon="💎"
            trend={{
              value: engagement.premium_conversion_rate,
              label: 'conversão',
              positive: engagement.premium_conversion_rate > 5,
            }}
          />
        </div>
      )}

      {/* Charts Row */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 mb-6">
        {/* Volume Semanal — spans 2 cols */}
        <div className="xl:col-span-2 card-elevated border border-zinc-800 rounded-2xl p-6">
          <p className="text-xs uppercase tracking-wider font-semibold text-zinc-500 mb-1">Volume Semanal</p>
          <p className="text-xl font-bold text-white mb-5">kg × dia</p>
          {hasVolumeData ? (
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={data.weekly_volume} margin={{ top: 4, right: 4, left: -12, bottom: 0 }}>
                <defs>
                  <linearGradient id="volGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={brandColor} stopOpacity={0.35} />
                    <stop offset="95%" stopColor={brandColor} stopOpacity={0.03} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="date" tickFormatter={formatWeekDate} stroke="#555" fontSize={11} />
                <YAxis stroke="#555" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} labelFormatter={formatWeekDate} />
                <Area
                  type="monotone"
                  dataKey="total_volume_kg"
                  stroke={brandColor}
                  strokeWidth={2.5}
                  fill="url(#volGrad)"
                  name="Volume (kg)"
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-zinc-700">
              Dados de volume aparecerão aqui após os primeiros treinos.
            </div>
          )}
        </div>

        {/* Top Exercises — 1 col */}
        <div className="card-elevated border border-zinc-800 rounded-2xl p-6">
          <p className="text-xs uppercase tracking-wider font-semibold text-zinc-500 mb-1">Exercícios Populares</p>
          <p className="text-xl font-bold text-white mb-5">Top {Math.min(data.top_exercises.length, 5)}</p>
          {hasTopExercises ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart
                layout="vertical"
                data={data.top_exercises.slice(0, 5)}
                margin={{ top: 0, right: 8, left: 0, bottom: 0 }}
              >
                <CartesianGrid horizontal={false} strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis type="number" stroke="#555" fontSize={10} />
                <YAxis type="category" dataKey="label" stroke="#555" fontSize={10} width={90} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar dataKey="value" fill={brandColor} radius={[0, 4, 4, 0]} name="Treinos" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-zinc-700 text-sm">
              Sem dados de exercícios.
            </div>
          )}
        </div>
      </div>

      {/* Engagement Widgets */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 mb-6">
        <WeeklyHeatmap data={data.weekly_volume} brandColor={brandColor} />
        <TopLeaderboard entries={leaderboard} />
        <AlertWidget alerts={alerts ?? []} />
      </div>

      {/* Growth Trend */}
      <div className="card-elevated border border-zinc-800 rounded-2xl p-6 mb-6">
        <p className="text-xs uppercase tracking-wider font-semibold text-zinc-500 mb-1">Growth Trend (7 dias)</p>
        <p className="text-xl font-bold text-white mb-5">Sessões × dia</p>
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={growth} margin={{ top: 4, right: 4, left: -12, bottom: 0 }}>
            <defs>
              <linearGradient id="growthGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={brandColor} stopOpacity={0.3} />
                <stop offset="95%" stopColor={brandColor} stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
            <XAxis dataKey="date" tickFormatter={formatWeekDate} stroke="#555" fontSize={11} />
            <YAxis stroke="#555" fontSize={11} />
            <Tooltip contentStyle={TOOLTIP_STYLE} labelFormatter={formatWeekDate} />
            <Area
              type="monotone"
              dataKey="session_count"
              stroke={brandColor}
              strokeWidth={2.2}
              fill="url(#growthGrad)"
              name="Sessões"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Footer */}
      <p className="text-xs text-zinc-700 text-right mt-4">
        Última atualização: {new Date(data.timestamp).toLocaleString('pt-BR')}
      </p>
    </div>
  )
}
