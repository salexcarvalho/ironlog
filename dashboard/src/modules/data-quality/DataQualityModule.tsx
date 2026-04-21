import { useOpsInsights } from '../../shared/hooks/useOpsInsights'

export function DataQualityModule() {
  const { data, isLoading } = useOpsInsights()

  if (isLoading || !data) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando qualidade de dados...</p></div>
  }

  const coverage = data.data_quality.coverage_cards
  const tenant = data.data_quality.current_tenant

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Qualidade de Dados</h2>
        <p className="text-zinc-500">Coverage cards e status do tenant atual</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Gyms</p><p className="text-3xl font-bold mt-2">{coverage.total_gyms}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Sem settings</p><p className="text-3xl font-bold mt-2">{coverage.gyms_without_settings}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Sem XP rules</p><p className="text-3xl font-bold mt-2">{coverage.gyms_without_xp_rules}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Sem achievements</p><p className="text-3xl font-bold mt-2">{coverage.gyms_without_achievements}</p></div>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
        <p className="text-sm text-zinc-400 mb-3">Tenant: <span className="text-zinc-100 font-medium">{tenant.gym_id}</span></p>
        <div className="flex flex-wrap gap-2 text-sm">
          <span className={`px-3 py-1 rounded ${tenant.has_settings ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
            Settings {tenant.has_settings ? 'OK' : 'faltando'}
          </span>
          <span className={`px-3 py-1 rounded ${tenant.has_xp_rules ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
            XP Rules {tenant.has_xp_rules ? 'OK' : 'faltando'}
          </span>
          <span className={`px-3 py-1 rounded ${tenant.has_achievements ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
            Achievements {tenant.has_achievements ? 'OK' : 'faltando'}
          </span>
        </div>
      </div>
    </div>
  )
}
