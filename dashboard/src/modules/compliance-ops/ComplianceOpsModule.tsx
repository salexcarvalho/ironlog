import { useOpsInsights } from '../../shared/hooks/useOpsInsights'

export function ComplianceOpsModule() {
  const { data, isLoading } = useOpsInsights()

  if (isLoading || !data) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando compliance...</p></div>
  }

  const privacy = data.compliance_ops.privacy_requests
  const audit = data.compliance_ops.audit

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Compliance Ops</h2>
        <p className="text-zinc-500">Caixa de entrada LGPD e auditoria operacional</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">LGPD total</p><p className="text-3xl font-bold mt-2">{privacy.total}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Pendentes</p><p className="text-3xl font-bold mt-2">{privacy.pending}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Em andamento</p><p className="text-3xl font-bold mt-2">{privacy.processing}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Atrasadas</p><p className="text-3xl font-bold mt-2 text-red-400">{privacy.overdue}</p></div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6"><p className="text-sm text-zinc-500">Audit 24h</p><p className="text-3xl font-bold mt-2">{audit.last_24h}</p></div>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
        <h3 className="text-lg font-semibold mb-3">Inbox LGPD</h3>
        <div className="space-y-2">
          {privacy.inbox.length === 0 && <p className="text-sm text-zinc-500">Sem itens no inbox.</p>}
          {privacy.inbox.map((item) => (
            <div key={item.id} className="flex items-center justify-between border-b border-zinc-800 pb-2">
              <span className="text-zinc-300">{item.request_type} · {item.status}</span>
              <span className={item.is_overdue ? 'text-red-400 text-sm' : 'text-zinc-500 text-sm'}>
                SLA {new Date(item.sla_due_at).toLocaleDateString('pt-BR')}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
