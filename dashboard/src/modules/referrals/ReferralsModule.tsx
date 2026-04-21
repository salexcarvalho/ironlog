/** Referrals module (S10): referral stats. */
import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface ReferralStats {
  total_codes: number
  total_claims: number
  total_rewards: number
}

export function ReferralsModule() {
  const { data } = useQuery({
    queryKey: ['referrals'],
    queryFn: async () => {
      const res = await api.get('/management/referrals/stats')
      return (res.data.data ?? res.data) as ReferralStats
    },
  })

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Referrals</h2>
        <p className="text-zinc-500">Programa de indicação da academia</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Códigos Ativos</p>
          <p className="text-3xl font-bold mt-2">{data?.total_codes ?? 0}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Resgates</p>
          <p className="text-3xl font-bold mt-2">{data?.total_claims ?? 0}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Recompensas</p>
          <p className="text-3xl font-bold mt-2">{data?.total_rewards ?? 0}</p>
        </div>
      </div>
    </div>
  )
}
