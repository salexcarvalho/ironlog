import { useOpsInsights } from '../../shared/hooks/useOpsInsights'

function pct(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return `${value.toFixed(1)}%`
}

export function ConsultationsOpsModule() {
  const { data, isLoading } = useOpsInsights()

  if (isLoading || !data) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando consultorias...</p></div>
  }

  const statuses = Object.entries(data.consultations.status_funnel)

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Consultorias</h2>
        <p className="text-zinc-500">Funil por status e SLA de resposta</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Total</p><p className="text-3xl font-bold mt-2">{data.consultations.total}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">SLA dentro</p><p className="text-3xl font-bold mt-2">{pct(data.consultations.sla.within_sla_rate)}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Pendentes</p><p className="text-3xl font-bold mt-2">{data.consultations.sla.pending_responses}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">SLA estourado</p><p className="text-3xl font-bold mt-2 text-red-400">{data.consultations.sla.breached}</p></div>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
        <p className="text-sm text-zinc-500 mb-4">Tempo médio de resposta: <span className="text-zinc-100 font-medium">{data.consultations.sla.avg_response_hours ?? '—'}h</span></p>
        <div className="space-y-2">
          {statuses.length === 0 && <p className="text-sm text-zinc-500">Sem dados de status.</p>}
          {statuses.map(([status, count]) => (
            <div key={status} className="flex items-center justify-between border-b border-zinc-800 pb-2">
              <span className="text-zinc-400">{status}</span>
              <span className="font-semibold">{count}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
