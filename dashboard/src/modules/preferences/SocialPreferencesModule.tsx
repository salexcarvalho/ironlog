/** Social preferences module (S3): opt-in/out controls for ranking and sharing. */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface SocialPrefs {
  user_id: string
  gym_id: string
  ranking_opt_in: boolean
  share_opt_in: boolean
  updated_at: string
}

export function SocialPreferencesModule() {
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['social-preferences'],
    queryFn: async () => {
      const res = await api.get('/social/preferences')
      return (res.data.data ?? res.data) as SocialPrefs
    },
  })

  const updatePrefs = useMutation({
    mutationFn: async (updates: { ranking_opt_in?: boolean; share_opt_in?: boolean }) => {
      const res = await api.put('/social/preferences', updates)
      return (res.data.data ?? res.data) as SocialPrefs
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['social-preferences'] })
    },
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-48">
        <p className="text-zinc-500">Carregando preferências...</p>
      </div>
    )
  }

  if (!data) return null

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Preferências Sociais</h2>
        <p className="text-zinc-500">Controle sua visibilidade no ranking e compartilhamento</p>
      </div>

      <div className="space-y-4 max-w-lg">
        {/* Ranking opt-in */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold">Ranking da Academia</h3>
              <p className="text-sm text-zinc-500 mt-1">
                Aparecer no ranking semanal/mensal da academia. Seu volume de treino será considerado.
              </p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={data.ranking_opt_in}
                onChange={(e) => updatePrefs.mutate({ ranking_opt_in: e.target.checked })}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-zinc-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-orange"></div>
            </label>
          </div>
        </div>

        {/* Share opt-in */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold">Compartilhamento de Treinos</h3>
              <p className="text-sm text-zinc-500 mt-1">
                Permitir que seus treinos apareçam no feed social da academia.
              </p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={data.share_opt_in}
                onChange={(e) => updatePrefs.mutate({ share_opt_in: e.target.checked })}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-zinc-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-orange"></div>
            </label>
          </div>
        </div>

        <p className="text-xs text-zinc-600">
          Atualizado em: {new Date(data.updated_at).toLocaleString('pt-BR')}
        </p>
      </div>
    </div>
  )
}
