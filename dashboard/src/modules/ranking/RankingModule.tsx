/** Leaderboard module (S3): weekly/monthly ranking by gym. */
import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface LeaderboardEntry {
  position: number
  user_id: string
  user_name: string
  score: number
  volume_kg: number
  session_count: number
}

interface LeaderboardData {
  gym_id: string
  period: string
  entries: LeaderboardEntry[]
  generated_at: string
}

interface SnapshotGenerationResult {
  success: boolean
  period: string
  generated_at: string
  entries_written: number
  total_snapshots: number
}

const MEDAL = ['🥇', '🥈', '🥉']

export function RankingModule() {
  const [period, setPeriod] = useState<'weekly' | 'monthly'>('weekly')
  const queryClient = useQueryClient()

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['leaderboard', period],
    queryFn: async () => {
      const res = await api.get('/social/leaderboard', {
        params: { period },
      })
      return (res.data.data ?? res.data) as LeaderboardData
    },
  })

  const generateSnapshot = useMutation<SnapshotGenerationResult>({
    mutationFn: async () => {
      const res = await api.post('/management/social/leaderboard/snapshots/generate', null, {
        params: { period },
      })
      return res.data.data ?? res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['metrics-ops'] })
    },
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Ranking</h2>
          <p className="text-zinc-500">Top 10 por volume de treino (opt-in)</p>
        </div>
        <div className="flex gap-2 items-center">
          <button
            onClick={() => generateSnapshot.mutate()}
            disabled={generateSnapshot.isPending}
            className="px-4 py-2 rounded-md text-sm font-medium btn-brand text-white disabled:opacity-50"
          >
            {generateSnapshot.isPending ? 'Gerando...' : 'Gerar snapshot'}
          </button>
          {(['weekly', 'monthly'] as const).map((p) => (
            <button
              key={p}
              onClick={() => { setPeriod(p); refetch() }}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                period === p
                  ? 'bg-orange text-white'
                  : 'bg-zinc-800 text-zinc-400 hover:text-white'
              }`}
            >
              {p === 'weekly' ? 'Semanal' : 'Mensal'}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-48">
          <p className="text-zinc-500">Carregando ranking...</p>
        </div>
      ) : (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-zinc-800 text-zinc-400">
              <tr>
                <th className="text-left px-4 py-3 w-16">#</th>
                <th className="text-left px-4 py-3">Atleta</th>
                <th className="text-right px-4 py-3">Score</th>
                <th className="text-right px-4 py-3">Volume (kg)</th>
                <th className="text-right px-4 py-3">Treinos</th>
              </tr>
            </thead>
            <tbody>
              {data?.entries.map((entry) => (
                <tr key={entry.user_id} className="border-t border-zinc-800">
                  <td className="px-4 py-3 text-center text-lg">
                    {MEDAL[entry.position - 1] ?? entry.position}
                  </td>
                  <td className="px-4 py-3 font-medium">{entry.user_name}</td>
                  <td className="px-4 py-3 text-right text-orange font-semibold">
                    {entry.score.toLocaleString('pt-BR', { maximumFractionDigits: 0 })}
                  </td>
                  <td className="px-4 py-3 text-right text-zinc-400">
                    {entry.volume_kg.toLocaleString('pt-BR', { maximumFractionDigits: 0 })}
                  </td>
                  <td className="px-4 py-3 text-right text-zinc-400">{entry.session_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {(!data?.entries || data.entries.length === 0) && (
            <div className="text-center py-12 text-zinc-500">
              Ninguém opt-in neste período ainda.
            </div>
          )}
        </div>
      )}

      {data && (
        <div className="text-xs text-zinc-600 mt-4 space-y-1">
          <p>Cap: 50.000 kg · Gerado em {new Date(data.generated_at).toLocaleString('pt-BR')}</p>
          {generateSnapshot.data?.entries_written !== undefined && (
            <p className="text-zinc-500">
              Snapshot salvo: {generateSnapshot.data.entries_written} entradas ({period})
            </p>
          )}
        </div>
      )}
    </div>
  )
}
