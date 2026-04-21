/** Global Metrics module (S11): gym-wide metrics. */
import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface GlobalMetrics {
  active_members: number
  workouts_this_week: number
  estimated_revenue: number
  churn_rate: number
  nps_score: number
}

interface OpsInsights {
  generated_at: string
  consultations: {
    total: number
    status_funnel: Record<string, number>
    sla: {
      threshold_hours: number
      avg_response_hours: number | null
      within_sla_rate: number | null
      pending_responses: number
      breached: number
      responded_count: number
    }
  }
  marketplace: {
    active_profiles: number
    price: {
      average_brl: number | null
      min_brl: number | null
      max_brl: number | null
    }
    state_distribution: Record<string, number>
    rating: {
      weighted_avg: number
      total_count: number
      evolution: Array<{
        month: string
        profiles: number
        rating_avg: number
        rating_count: number
      }>
    }
  }
  referrals: {
    pipeline: {
      generated: number
      claimed: number
      completed: number
    }
    reward_days: {
      total: number
      average_per_completed: number
    }
  }
  social_ops: {
    leaderboard_snapshots: {
      total: number
      weekly_last_generated_at: string | null
      monthly_last_generated_at: string | null
    }
    moderation: {
      total_reports: number
      status: Record<string, number>
      avg_resolution_hours: number | null
    }
  }
  compliance_ops: {
    privacy_requests: {
      total: number
      pending: number
      processing: number
      overdue: number
      completed: number
      inbox: Array<{
        id: string
        request_type: string
        status: string
        sla_due_at: string
        created_at: string
        is_overdue: boolean
      }>
    }
    audit: {
      total_recent: number
      last_24h: number
    }
  }
  data_quality: {
    coverage_cards: {
      total_gyms: number
      gyms_without_settings: number
      gyms_without_xp_rules: number
      gyms_without_achievements: number
    }
    current_tenant: {
      gym_id: string
      has_settings: boolean
      has_xp_rules: boolean
      has_achievements: boolean
    }
  }
}

function money(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function pct(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return `${value.toFixed(1)}%`
}

export function MetricsModule() {
  const { data, isLoading: loadingGlobal } = useQuery({
    queryKey: ['metrics'],
    queryFn: async () => {
      const res = await api.get('/management/metrics/global')
      return (res.data.data ?? res.data) as GlobalMetrics
    },
  })

  const { data: ops, isLoading: loadingOps } = useQuery({
    queryKey: ['metrics-ops'],
    queryFn: async () => {
      const res = await api.get('/management/metrics/ops')
      return (res.data.data ?? res.data) as OpsInsights
    },
  })

  if (loadingGlobal || loadingOps || !data || !ops) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando métricas...</p></div>
  }

  const consultationStatuses = Object.entries(ops.consultations.status_funnel)
  const topStates = Object.entries(ops.marketplace.state_distribution)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 6)

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Métricas Globais</h2>
        <p className="text-zinc-500">Visão de gestão, operações e qualidade de dados</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Membros Ativos</p>
          <p className="text-3xl font-bold mt-2">{data.active_members}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Treinos esta Semana</p>
          <p className="text-3xl font-bold mt-2">{data.workouts_this_week}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Receita Estimada</p>
          <p className="text-3xl font-bold mt-2">R$ {data.estimated_revenue.toFixed(2)}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Churn Rate</p>
          <p className="text-3xl font-bold mt-2">{(data.churn_rate * 100).toFixed(1)}%</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">NPS Score</p>
          <p className="text-3xl font-bold mt-2">{data.nps_score}</p>
        </div>
      </div>

      <div className="mt-8 grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-1">Consultorias</h3>
          <p className="text-xs text-zinc-500 mb-4">Funil por status + SLA de resposta</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Total</p><p className="text-xl font-bold">{ops.consultations.total}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">SLA dentro</p><p className="text-xl font-bold">{pct(ops.consultations.sla.within_sla_rate)}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Pendentes</p><p className="text-xl font-bold">{ops.consultations.sla.pending_responses}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">SLA estourado</p><p className="text-xl font-bold text-red-400">{ops.consultations.sla.breached}</p></div>
          </div>
          <div className="text-sm text-zinc-400 mb-2">
            Tempo médio de resposta: <span className="text-zinc-100 font-medium">{ops.consultations.sla.avg_response_hours ?? '—'}h</span>
          </div>
          <div className="space-y-2">
            {consultationStatuses.length === 0 && <p className="text-xs text-zinc-500">Sem consultas para o tenant atual.</p>}
            {consultationStatuses.map(([status, count]) => (
              <div key={status} className="flex items-center justify-between text-sm border-b border-zinc-800 pb-1">
                <span className="text-zinc-400">{status}</span>
                <span className="font-semibold">{count}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-1">Marketplace Profissional</h3>
          <p className="text-xs text-zinc-500 mb-4">Preço médio/faixa + distribuição por estado + rating</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Perfis ativos</p><p className="text-xl font-bold">{ops.marketplace.active_profiles}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Preço médio</p><p className="text-xl font-bold">{money(ops.marketplace.price.average_brl)}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Faixa</p><p className="text-xl font-bold">{money(ops.marketplace.price.min_brl)}–{money(ops.marketplace.price.max_brl)}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Rating (pond.)</p><p className="text-xl font-bold">{ops.marketplace.rating.weighted_avg.toFixed(2)}</p></div>
          </div>
          <div className="mb-3 text-sm text-zinc-400">
            Total de avaliações: <span className="text-zinc-100 font-medium">{ops.marketplace.rating.total_count}</span>
          </div>
          <div className="space-y-2">
            {topStates.length === 0 && <p className="text-xs text-zinc-500">Sem estados mapeados.</p>}
            {topStates.map(([state, count]) => (
              <div key={state} className="flex items-center justify-between text-sm border-b border-zinc-800 pb-1">
                <span className="text-zinc-400">{state}</span>
                <span className="font-semibold">{count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-1">Referral Analytics</h3>
          <p className="text-xs text-zinc-500 mb-4">Pipeline generated → claimed → completed + impacto de reward_days</p>
          <div className="grid grid-cols-3 gap-3 mb-4">
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Generated</p><p className="text-xl font-bold">{ops.referrals.pipeline.generated}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Claimed</p><p className="text-xl font-bold">{ops.referrals.pipeline.claimed}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Completed</p><p className="text-xl font-bold">{ops.referrals.pipeline.completed}</p></div>
          </div>
          <div className="text-sm text-zinc-400">Reward days totais: <span className="text-zinc-100 font-medium">{ops.referrals.reward_days.total}</span></div>
          <div className="text-sm text-zinc-400">Média por conclusão: <span className="text-zinc-100 font-medium">{ops.referrals.reward_days.average_per_completed}</span></div>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-1">Social Ops</h3>
          <p className="text-xs text-zinc-500 mb-4">Saúde de snapshots do ranking e moderação</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Snapshots</p><p className="text-xl font-bold">{ops.social_ops.leaderboard_snapshots.total}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Reports</p><p className="text-xl font-bold">{ops.social_ops.moderation.total_reports}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Pendentes</p><p className="text-xl font-bold text-yellow-400">{ops.social_ops.moderation.status.pending ?? 0}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Resolução média</p><p className="text-xl font-bold">{ops.social_ops.moderation.avg_resolution_hours ?? '—'}h</p></div>
          </div>
          <p className="text-xs text-zinc-500">Semanal: {ops.social_ops.leaderboard_snapshots.weekly_last_generated_at ? new Date(ops.social_ops.leaderboard_snapshots.weekly_last_generated_at).toLocaleString('pt-BR') : 'nunca'}</p>
          <p className="text-xs text-zinc-500">Mensal: {ops.social_ops.leaderboard_snapshots.monthly_last_generated_at ? new Date(ops.social_ops.leaderboard_snapshots.monthly_last_generated_at).toLocaleString('pt-BR') : 'nunca'}</p>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-1">Compliance Ops</h3>
          <p className="text-xs text-zinc-500 mb-4">Caixa de entrada LGPD + auditoria operacional</p>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mb-4">
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">LGPD total</p><p className="text-xl font-bold">{ops.compliance_ops.privacy_requests.total}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Pendentes</p><p className="text-xl font-bold">{ops.compliance_ops.privacy_requests.pending}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Atrasadas</p><p className="text-xl font-bold text-red-400">{ops.compliance_ops.privacy_requests.overdue}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Audit (24h)</p><p className="text-xl font-bold">{ops.compliance_ops.audit.last_24h}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Audit (janela)</p><p className="text-xl font-bold">{ops.compliance_ops.audit.total_recent}</p></div>
          </div>
          <div className="space-y-2">
            {ops.compliance_ops.privacy_requests.inbox.length === 0 && (
              <p className="text-xs text-zinc-500">Inbox LGPD vazia.</p>
            )}
            {ops.compliance_ops.privacy_requests.inbox.map((request) => (
              <div key={request.id} className="flex items-center justify-between text-sm border-b border-zinc-800 pb-1">
                <span className="text-zinc-400">{request.request_type} · {request.status}</span>
                <span className={request.is_overdue ? 'text-red-400' : 'text-zinc-500'}>
                  SLA {new Date(request.sla_due_at).toLocaleDateString('pt-BR')}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-1">Qualidade de Dados</h3>
          <p className="text-xs text-zinc-500 mb-4">Coverage cards por tenant</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Gyms</p><p className="text-xl font-bold">{ops.data_quality.coverage_cards.total_gyms}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Sem settings</p><p className="text-xl font-bold">{ops.data_quality.coverage_cards.gyms_without_settings}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Sem XP rules</p><p className="text-xl font-bold">{ops.data_quality.coverage_cards.gyms_without_xp_rules}</p></div>
            <div className="bg-zinc-800/70 rounded-lg p-3"><p className="text-xs text-zinc-500">Sem achievements</p><p className="text-xl font-bold">{ops.data_quality.coverage_cards.gyms_without_achievements}</p></div>
          </div>
          <div className="text-sm text-zinc-400">Tenant atual: <span className="text-zinc-100 font-medium">{ops.data_quality.current_tenant.gym_id}</span></div>
          <div className="mt-2 flex flex-wrap gap-2 text-xs">
            <span className={`px-2 py-1 rounded ${ops.data_quality.current_tenant.has_settings ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
              Settings {ops.data_quality.current_tenant.has_settings ? 'OK' : 'faltando'}
            </span>
            <span className={`px-2 py-1 rounded ${ops.data_quality.current_tenant.has_xp_rules ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
              XP Rules {ops.data_quality.current_tenant.has_xp_rules ? 'OK' : 'faltando'}
            </span>
            <span className={`px-2 py-1 rounded ${ops.data_quality.current_tenant.has_achievements ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
              Achievements {ops.data_quality.current_tenant.has_achievements ? 'OK' : 'faltando'}
            </span>
          </div>
        </div>
      </div>

      <p className="text-xs text-zinc-600 mt-6">
        Atualizado em {new Date(ops.generated_at).toLocaleString('pt-BR')}
      </p>
    </div>
  )
}
