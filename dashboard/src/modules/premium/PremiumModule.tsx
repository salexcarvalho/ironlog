/** Premium module (S10): premium stats. */
import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface PremiumStats {
  total_premium: number
  expired: number
  active: number
}

export function PremiumModule() {
  const { data } = useQuery({
    queryKey: ['premium'],
    queryFn: async () => {
      const res = await api.get('/management/premium/stats')
      return (res.data.data ?? res.data) as PremiumStats
    },
  })

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Premium</h2>
        <p className="text-zinc-500">Assinaturas ativas da academia</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Total Premium</p>
          <p className="text-3xl font-bold mt-2">{data?.total_premium ?? 0}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Ativos</p>
          <p className="text-3xl font-bold mt-2 text-green-400">{data?.active ?? 0}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Expirados</p>
          <p className="text-3xl font-bold mt-2 text-red-400">{data?.expired ?? 0}</p>
        </div>
      </div>
    </div>
  )
}
