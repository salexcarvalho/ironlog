/** Privacy center (S4): create and track LGPD requests. */
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface PrivacyRequest {
  id: string
  user_id: string
  user_name: string
  request_type: string
  status: string
  sla_due_at: string
  created_at: string
  is_overdue: boolean
}

interface PrivacyRequestList {
  requests: PrivacyRequest[]
  total: number
  pending_count: number
  overdue_count: number
}

const REQUEST_TYPES = [
  { value: 'access', label: 'Acesso' },
  { value: 'correction', label: 'Correção' },
  { value: 'deletion', label: 'Exclusão' },
  { value: 'portability', label: 'Portabilidade' },
  { value: 'anonymization', label: 'Anonimização' },
]

const STATUS_COLORS: Record<string, string> = {
  pending: 'bg-yellow-900/40 text-yellow-400',
  processing: 'bg-blue-900/40 text-blue-400',
  completed: 'bg-green-900/40 text-green-400',
  rejected: 'bg-red-900/40 text-red-400',
}

export function PrivacyModule() {
  const [filter, setFilter] = useState<string>('all')
  const [showForm, setShowForm] = useState(false)
  const [newType, setNewType] = useState('access')
  const [newDetails, setNewDetails] = useState('')
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['privacy-requests', filter],
    queryFn: async () => {
      const params = filter !== 'all' ? { status_filter: filter } : {}
      const res = await api.get('/privacy/requests', { params })
      return (res.data.data ?? res.data) as PrivacyRequestList
    },
  })

  const createRequest = useMutation({
    mutationFn: async () => {
      const res = await api.post('/privacy/requests', {
        request_type: newType,
        details: newDetails || undefined,
      })
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['privacy-requests'] })
      setShowForm(false)
      setNewDetails('')
    },
  })

  const processRequest = useMutation({
    mutationFn: async ({ id, action }: { id: string; action: string }) => {
      await api.post(`/privacy/requests/${id}/process`, { action })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['privacy-requests'] })
    },
  })

  const exportRequest = useMutation({
    mutationFn: async (id: string) => {
      const res = await api.get(`/privacy/requests/${id}/export`)
      return res.data.data ?? res.data
    },
    onSuccess: (data, requestId) => {
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = `privacy-export-${requestId}.json`
      anchor.click()
      URL.revokeObjectURL(url)
    },
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Central LGPD</h2>
          <p className="text-zinc-500">
            {data?.pending_count ?? 0} pendente{data?.pending_count !== 1 ? 's' : ''}
            {data && data.overdue_count > 0 && (
              <span className="text-red-400 ml-2">· {data.overdue_count} atrasado{data.overdue_count > 1 ? 's' : ''}</span>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          {['all', 'pending', 'processing', 'completed', 'rejected'].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                filter === f
                  ? 'bg-zinc-700 text-white'
                  : 'bg-zinc-800 text-zinc-500 hover:text-white'
              }`}
            >
              {f === 'all' ? 'Todos' : f === 'pending' ? 'Pendentes' : f === 'processing' ? 'Em andamento' : f === 'completed' ? 'Concluídos' : 'Rejeitados'}
            </button>
          ))}
          <button
            onClick={() => setShowForm(!showForm)}
            className="px-3 py-1.5 bg-orange text-white rounded-md text-xs font-medium hover:bg-orange-dark transition-colors"
          >
            Nova Requisição
          </button>
        </div>
      </div>

      {/* Create form */}
      {showForm && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6 mb-6">
          <h3 className="font-semibold mb-4">Nova Requisição LGPD</h3>
          <div className="flex gap-4 items-end">
            <div className="flex-1">
              <label htmlFor="tipo" className="block text-xs text-zinc-500 mb-1">Tipo</label>
              <select
          id="tipo"
                value={newType}
                onChange={(e) => setNewType(e.target.value)}
                className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
              >
                {REQUEST_TYPES.map((rt) => (
                  <option key={rt.value} value={rt.value}>{rt.label}</option>
                ))}
              </select>
            </div>
            <div className="flex-[2]">
              <label htmlFor="detalhes-opcional" className="block text-xs text-zinc-500 mb-1">Detalhes (opcional)</label>
              <input
          id="detalhes-opcional"
                type="text"
                value={newDetails}
                onChange={(e) => setNewDetails(e.target.value)}
                className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
                placeholder="Descrição da requisição..."
              />
            </div>
            <button
              onClick={() => createRequest.mutate()}
              disabled={createRequest.isPending}
              className="px-4 py-2 bg-orange text-white rounded-md text-sm hover:bg-orange-dark disabled:opacity-50"
            >
              {createRequest.isPending ? 'Criando...' : 'Criar'}
            </button>
          </div>
        </div>
      )}

      {/* Request list */}
      {isLoading ? (
        <div className="flex items-center justify-center h-48">
          <p className="text-zinc-500">Carregando requisições...</p>
        </div>
      ) : (
        <div className="space-y-3">
          {data?.requests.map((req) => (
            <div
              key={req.id}
              className={`bg-zinc-900 border rounded-xl p-4 flex items-center justify-between ${
                req.is_overdue ? 'border-red-800' : 'border-zinc-800'
              }`}
            >
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-1">
                  <span className={`px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[req.status] ?? ''}`}>
                    {req.status}
                  </span>
                  {req.is_overdue && <span className="text-xs text-red-400 font-medium">ATRASADO</span>}
                </div>
                <p className="text-sm">
                  <span className="font-medium">{req.user_name}</span>
                  {' · '}
                  <span className="text-orange">
                    {REQUEST_TYPES.find((rt) => rt.value === req.request_type)?.label ?? req.request_type}
                  </span>
                </p>
                <p className="text-xs text-zinc-600 mt-1">
                  SLA: {new Date(req.sla_due_at).toLocaleDateString('pt-BR')}
                  {' · '}Criado em {new Date(req.created_at).toLocaleDateString('pt-BR')}
                </p>
              </div>

              <div className="flex gap-2 ml-4">
                {req.status === 'completed' && (req.request_type === 'access' || req.request_type === 'portability') && (
                  <button
                    onClick={() => exportRequest.mutate(req.id)}
                    className="px-3 py-1.5 bg-zinc-700 text-zinc-100 rounded-md text-xs hover:bg-zinc-600 transition-colors"
                  >
                    Exportar JSON
                  </button>
                )}
                {req.status === 'pending' && (
                  <>
                    <button
                      onClick={() => processRequest.mutate({ id: req.id, action: 'processing' })}
                      className="px-3 py-1.5 bg-blue-900/40 text-blue-400 rounded-md text-xs hover:bg-blue-900/60 transition-colors"
                    >
                      Iniciar
                    </button>
                    <button
                      onClick={() => processRequest.mutate({ id: req.id, action: 'completed' })}
                      className="px-3 py-1.5 bg-green-900/40 text-green-400 rounded-md text-xs hover:bg-green-900/60 transition-colors"
                    >
                      Concluir
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}

          {(!data?.requests || data.requests.length === 0) && (
            <div className="text-center py-12 bg-zinc-900 border border-zinc-800 rounded-xl">
              <p className="text-zinc-500">Nenhuma requisição encontrada.</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
