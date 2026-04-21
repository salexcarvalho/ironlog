/** Moderation module (S3) — V1.5 redesign com feed de reports e ações inline */
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import {
  SectionHeader, Badge, Button, FilterPills,
  LoadingSpinner, EmptyState,
} from '../../shared/ui/components'

interface ReportItem {
  id: string
  reported_user_name: string
  reporter_user_name: string
  content_type: string
  reason: string
  status: string
  created_at: string
  image_url?: string
  caption?: string
}

interface ReportListData {
  reports: ReportItem[]
  total: number
  pending_count: number
}

const REASON_LABELS: Record<string, string> = {
  spam: 'Spam',
  inappropriate: 'Inapropriado',
  fake: 'Dados falsos',
  harassment: 'Assédio',
  other: 'Outro',
}

const STATUS_VARIANTS: Record<string, 'warning' | 'info' | 'success' | 'default'> = {
  pending: 'warning',
  reviewing: 'info',
  resolved: 'success',
  dismissed: 'default',
}

const STATUS_LABELS: Record<string, string> = {
  pending: 'Pendente',
  reviewing: 'Em análise',
  resolved: 'Resolvido',
  dismissed: 'Dispensado',
}

const FILTER_OPTIONS = [
  { label: 'Todos', value: 'all' },
  { label: 'Pendentes', value: 'pending' },
  { label: 'Em análise', value: 'reviewing' },
  { label: 'Resolvidos', value: 'resolved' },
  { label: 'Dispensados', value: 'dismissed' },
]

const CONTENT_ICONS: Record<string, string> = {
  shared_workout: '🏋️',
  comment: '💬',
  profile: '👤',
  image: '🖼️',
}

export function ModerationModule() {
  const [filter, setFilter] = useState<string>('all')
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['moderation-reports', filter],
    queryFn: async () => {
      const params = filter !== 'all' ? { status: filter } : {}
      const res = await api.get('/social/moderation/reports', { params })
      return (res.data.data ?? res.data) as ReportListData
    },
  })

  const resolveReport = useMutation({
    mutationFn: async ({ reportId, action, notes }: { reportId: string; action: string; notes?: string }) => {
      const res = await api.post(`/social/moderation/reports/${reportId}/resolve`, { action, notes })
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['moderation-reports'] })
    },
  })

  const pendingCount = data?.pending_count ?? 0

  return (
    <div>
      <SectionHeader
        title="Moderação"
        subtitle={
          pendingCount > 0
            ? `${pendingCount} report${pendingCount !== 1 ? 's' : ''} aguardando revisão`
            : 'Nenhum report pendente'
        }
        actions={
          <FilterPills
            options={FILTER_OPTIONS}
            value={filter}
            onChange={setFilter}
          />
        }
      />

      {/* Pending alert banner */}
      {pendingCount > 0 && (
        <div className="mb-5 flex items-center gap-3 bg-yellow-950/30 border border-yellow-900/40 rounded-xl px-4 py-2.5 text-yellow-300 text-sm">
          <span className="text-lg">⚠️</span>
          <span>
            <strong>{pendingCount}</strong> report{pendingCount !== 1 ? 's pendentes requerem' : ' pendente requer'} atenção.
          </span>
        </div>
      )}

      {isLoading ? (
        <LoadingSpinner message="Carregando reports de moderação..." />
      ) : !data?.reports || data.reports.length === 0 ? (
        <EmptyState
          icon="🛡️"
          title="Nenhum report encontrado"
          description="A fila de moderação está limpa para o filtro selecionado."
        />
      ) : (
        <div className="space-y-3">
          {data.reports.map((report) => (
            <ReportCard
              key={report.id}
              report={report}
              isActing={
                resolveReport.isPending &&
                (resolveReport.variables as { reportId: string })?.reportId === report.id
              }
              onResolve={(action) => resolveReport.mutate({ reportId: report.id, action })}
            />
          ))}
        </div>
      )}
    </div>
  )
}

// ── Report Card ───────────────────────────────────────────────────────────────

function ReportCard({
  report,
  isActing,
  onResolve,
}: {
  report: ReportItem
  isActing: boolean
  onResolve: (action: string) => void
}) {
  const isPending = report.status === 'pending'
  const contentIcon = CONTENT_ICONS[report.content_type] ?? '📄'

  return (
    <div className="card-elevated border border-zinc-800 rounded-2xl overflow-hidden transition-all duration-150 hover:border-zinc-700">
      <div className="flex gap-4 p-4">

        {/* Workout thumbnail (when image available) */}
        {report.image_url && (
          <div className="flex-shrink-0 w-20 h-20 rounded-xl overflow-hidden bg-zinc-800">
            <img
              src={report.image_url}
              alt="Conteúdo reportado"
              className="w-full h-full object-cover"
              onError={(e) => { (e.target as HTMLImageElement).style.display = 'none' }}
            />
          </div>
        )}

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2 flex-wrap">
            <Badge variant={STATUS_VARIANTS[report.status] ?? 'default'}>
              {STATUS_LABELS[report.status] ?? report.status}
            </Badge>
            <span className="text-xs text-zinc-600">
              {contentIcon} {report.content_type}
            </span>
            <span className="text-xs text-zinc-700 ml-auto">
              {new Date(report.created_at).toLocaleDateString('pt-BR', {
                day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit',
              })}
            </span>
          </div>

          <div className="mb-1">
            <span className="text-sm text-zinc-400">Reportado: </span>
            <span className="text-sm font-semibold text-white">{report.reported_user_name}</span>
            <span className="text-zinc-700 mx-2">·</span>
            <span className="text-sm text-zinc-400">Motivo: </span>
            <span className="text-sm font-medium text-orange">
              {REASON_LABELS[report.reason] ?? report.reason}
            </span>
          </div>

          <p className="text-xs text-zinc-600">
            Reportado por <span className="text-zinc-500">{report.reporter_user_name}</span>
          </p>

          {report.caption && (
            <p className="text-xs text-zinc-500 mt-1.5 italic truncate">
              "{report.caption}"
            </p>
          )}
        </div>

        {/* Actions */}
        {isPending && (
          <div className="flex flex-col gap-2 flex-shrink-0 justify-center">
            <Button
              variant="success"
              size="sm"
              loading={isActing}
              onClick={() => onResolve('resolved')}
            >
              ✓ Resolver
            </Button>
            <Button
              variant="ghost"
              size="sm"
              loading={isActing}
              onClick={() => onResolve('dismissed')}
            >
              Dispensar
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}
