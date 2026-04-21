import { useMemo } from 'react'
import { useOpsInsights } from '../../shared/hooks/useOpsInsights'

function money(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

export function MarketplaceOpsModule() {
  const { data, isLoading } = useOpsInsights()

  const topStates = useMemo(() => {
    if (!data) return []
    return Object.entries(data.marketplace.state_distribution).sort((a, b) => b[1] - a[1]).slice(0, 10)
  }, [data])

  if (isLoading || !data) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando marketplace...</p></div>
  }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Marketplace Profissional</h2>
        <p className="text-zinc-500">Preço, distribuição geográfica e evolução de rating</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Perfis ativos</p><p className="text-3xl font-bold mt-2">{data.marketplace.active_profiles}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Preço médio</p><p className="text-3xl font-bold mt-2">{money(data.marketplace.price.average_brl)}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Faixa</p><p className="text-xl font-bold mt-2">{money(data.marketplace.price.min_brl)} – {money(data.marketplace.price.max_brl)}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Rating ponderado</p><p className="text-3xl font-bold mt-2">{data.marketplace.rating.weighted_avg.toFixed(2)}</p></div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-3">Distribuição por Estado</h3>
          <div className="space-y-2">
            {topStates.length === 0 && <p className="text-sm text-zinc-500">Sem dados de estado.</p>}
            {topStates.map(([state, count]) => (
              <div key={state} className="flex items-center justify-between border-b border-zinc-800 pb-2">
                <span className="text-zinc-400">{state}</span>
                <span className="font-semibold">{count}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-3">Evolução de Rating</h3>
          <div className="space-y-2">
            {data.marketplace.rating.evolution.length === 0 && <p className="text-sm text-zinc-500">Sem histórico.</p>}
            {data.marketplace.rating.evolution.map((row) => (
              <div key={row.month} className="flex items-center justify-between border-b border-zinc-800 pb-2 text-sm">
                <span className="text-zinc-400">{row.month}</span>
                <span className="text-zinc-300">{row.rating_avg.toFixed(2)} ({row.rating_count})</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
