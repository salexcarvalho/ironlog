/** Audit log viewer (S4): immutable trail of critical operations. */
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface AuditLog {
  id: string
  actor_user_id: string | null
  resource_type: string
  action: string
  resource_id: string | null
  created_at: string
  ip_address: string | null
}

interface AuditLogList {
  logs: AuditLog[]
  total: number
}

const RESOURCE_ICONS: Record<string, string> = {
  privacy_request: '🔒',
  member: '👤',
  report: '🚩',
  slot: '📅',
  auth: '🔑',
  social_preference: '📋',
}

const ACTION_LABELS: Record<string, string> = {
  create: 'Criado',
  update: 'Atualizado',
  delete: 'Removido',
  resolve: 'Resolvido',
  dismiss: 'Dispensado',
  process_processing: 'Iniciado',
  process_completed: 'Concluído',
  process_rejected: 'Rejeitado',
}

export function AuditLogModule() {
  const [resourceFilter, setResourceFilter] = useState<string>('all')

  const { data, isLoading } = useQuery({
    queryKey: ['audit-logs', resourceFilter],
    queryFn: async () => {
      const params = resourceFilter !== 'all' ? { resource_type: resourceFilter } : {}
      const res = await api.get('/privacy/audit-logs', { params })
      return (res.data.data ?? res.data) as AuditLogList
    },
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Auditoria</h2>
          <p className="text-zinc-500">Trilha imutável de operações críticas</p>
        </div>
        <div className="flex gap-2">
          {['all', 'privacy_request', 'member', 'report', 'slot'].map((r) => (
            <button
              key={r}
              onClick={() => setResourceFilter(r)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                resourceFilter === r
                  ? 'bg-zinc-700 text-white'
                  : 'bg-zinc-800 text-zinc-500 hover:text-white'
              }`}
            >
              {RESOURCE_ICONS[r] ?? '📝'} {r === 'all' ? 'Todos' : r.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-48">
          <p className="text-zinc-500">Carregando logs...</p>
        </div>
      ) : (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-zinc-800 text-zinc-400">
              <tr>
                <th className="text-left px-4 py-3 w-8"></th>
                <th className="text-left px-4 py-3">Recurso</th>
                <th className="text-left px-4 py-3">Ação</th>
                <th className="text-left px-4 py-3">Usuário</th>
                <th className="text-left px-4 py-3">Data/Hora</th>
              </tr>
            </thead>
            <tbody>
              {data?.logs.map((log) => (
                <tr key={log.id} className="border-t border-zinc-800">
                  <td className="px-4 py-3 text-center">
                    {RESOURCE_ICONS[log.resource_type] ?? '📝'}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs">
                    {log.resource_type}
                    {log.resource_id && (
                      <span className="text-zinc-600 ml-1">#{log.resource_id.slice(-8)}</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span className="bg-zinc-800 text-zinc-300 px-2 py-0.5 rounded text-xs">
                      {ACTION_LABELS[log.action] ?? log.action}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-zinc-400 text-xs">
                    {log.actor_user_id ? `user …${log.actor_user_id.slice(-6)}` : 'sistema'}
                  </td>
                  <td className="px-4 py-3 text-zinc-500 text-xs">
                    {new Date(log.created_at).toLocaleString('pt-BR')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {(!data?.logs || data.logs.length === 0) && (
            <div className="text-center py-12 text-zinc-500">
              Nenhum log de auditoria encontrado.
            </div>
          )}
        </div>
      )}
    </div>
  )
}
