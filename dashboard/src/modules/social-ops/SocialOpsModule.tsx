import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { useOpsInsights } from '../../shared/hooks/useOpsInsights'

export function SocialOpsModule() {
  const { data, isLoading } = useOpsInsights()
  const queryClient = useQueryClient()

  const generateWeekly = useMutation({
    mutationFn: async () => api.post('/management/social/leaderboard/snapshots/generate', null, { params: { period: 'weekly' } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['metrics-ops'] }),
  })
  const generateMonthly = useMutation({
    mutationFn: async () => api.post('/management/social/leaderboard/snapshots/generate', null, { params: { period: 'monthly' } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['metrics-ops'] }),
  })

  if (isLoading || !data) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando social ops...</p></div>
  }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Social Ops</h2>
        <p className="text-zinc-500">Geração de ranking e saúde da moderação</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Snapshots</p><p className="text-3xl font-bold mt-2">{data.social_ops.leaderboard_snapshots.total}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Reports</p><p className="text-3xl font-bold mt-2">{data.social_ops.moderation.total_reports}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Pendentes</p><p className="text-3xl font-bold mt-2 text-yellow-400">{data.social_ops.moderation.status.pending ?? 0}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Resolução média</p><p className="text-3xl font-bold mt-2">{data.social_ops.moderation.avg_resolution_hours ?? '—'}h</p></div>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
        <div className="flex flex-wrap gap-2 mb-4">
          <button onClick={() => generateWeekly.mutate()} disabled={generateWeekly.isPending} className="px-4 py-2 rounded-md text-sm btn-brand text-white disabled:opacity-50">
            {generateWeekly.isPending ? 'Gerando semanal...' : 'Gerar snapshot semanal'}
          </button>
          <button onClick={() => generateMonthly.mutate()} disabled={generateMonthly.isPending} className="px-4 py-2 rounded-md text-sm border border-zinc-700 hover:bg-zinc-800 disabled:opacity-50">
            {generateMonthly.isPending ? 'Gerando mensal...' : 'Gerar snapshot mensal'}
          </button>
        </div>
        <p className="text-sm text-zinc-400">Último semanal: {data.social_ops.leaderboard_snapshots.weekly_last_generated_at ? new Date(data.social_ops.leaderboard_snapshots.weekly_last_generated_at).toLocaleString('pt-BR') : 'nunca'}</p>
        <p className="text-sm text-zinc-400">Último mensal: {data.social_ops.leaderboard_snapshots.monthly_last_generated_at ? new Date(data.social_ops.leaderboard_snapshots.monthly_last_generated_at).toLocaleString('pt-BR') : 'nunca'}</p>
      </div>
    </div>
  )
}
