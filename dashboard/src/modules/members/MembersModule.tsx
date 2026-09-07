import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { useTenantStore } from '../../shared/hooks/useTenantStore'
import { usePermissions } from '../../shared/hooks/usePermissions'
import {
  AlertBanner,
  Badge,
  Button,
  DataTable,
  EmptyState,
  LoadingSpinner,
  SectionHeader,
} from '../../shared/ui/components'

interface Member {
  id: string
  user_id: string
  user_name: string
  email: string | null
  role: string
  is_active: boolean
  total_workouts: number
  last_workout_at: string | null
  created_at: string
}

interface MemberListData {
  members: Member[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

const ROLES = ['owner', 'manager', 'professional', 'staff']

const ROLE_LABELS: Record<string, string> = {
  owner: 'Proprietário',
  manager: 'Gerente',
  professional: 'Profissional',
  staff: 'Staff',
}

const ROLE_VARIANTS: Record<string, 'orange' | 'info' | 'success' | 'default'> = {
  owner: 'orange',
  manager: 'info',
  professional: 'success',
  staff: 'default',
}

export function MembersModule() {
  const { currentGymId } = useTenantStore()
  const { canAccess } = usePermissions()
  const queryClient = useQueryClient()

  const [editingId, setEditingId] = useState<string | null>(null)
  const [novoEmail, setNovoEmail] = useState('')
  const [novoPapel, setNovoPapel] = useState('staff')
  const [erroDaMatricula, setErroDaMatricula] = useState<string | null>(null)
  const [roleFilter, setRoleFilter] = useState('')
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)

  const canWrite = canAccess('members', 'write')

  const { data, isLoading } = useQuery({
    queryKey: ['members', currentGymId, page, pageSize, roleFilter],
    queryFn: async () => {
      if (!currentGymId) throw new Error('No gym selected')
      const res = await api.get(`/management/gyms/${currentGymId}/members`, {
        params: {
          page,
          page_size: pageSize,
          ...(roleFilter ? { role: roleFilter } : {}),
        },
      })
      return (res.data.data ?? res.data) as MemberListData
    },
    enabled: !!currentGymId,
  })

  // A API ganhou `POST .../members` e nenhuma tela o chamava: dava para trocar o
  // papel de quem já era membro, e não para trazer alguém. Sem isto, quem baixa
  // o app da academia fica sem vínculo e leva 403 em ranking e preferências.
  const matricular = useMutation({
    mutationFn: async ({ email, role }: { email: string; role: string }) => {
      if (!currentGymId) throw new Error('No gym selected')
      const res = await api.post(`/management/gyms/${currentGymId}/members`, { email, role })
      return res.data.data ?? res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['members', currentGymId] })
      setNovoEmail('')
      setErroDaMatricula(null)
    },
    onError: (erro: unknown) => {
      // As duas recusas previsíveis merecem texto próprio: quem opera precisa
      // saber se errou o e-mail ou se a pessoa já está na academia.
      const status = (erro as { response?: { status?: number } })?.response?.status
      if (status === 404) setErroDaMatricula('Nenhum usuário com esse e-mail. Peça para se cadastrar no app primeiro.')
      else if (status === 409) setErroDaMatricula('Essa pessoa já é membro desta academia.')
      else setErroDaMatricula('Não foi possível matricular agora. Tente de novo.')
    },
  })

  const updateMember = useMutation({
    mutationFn: async ({ id, role, is_active }: { id: string; role?: string; is_active?: boolean }) => {
      if (!currentGymId) throw new Error('No gym selected')
      const body: Record<string, unknown> = {}
      if (role) body.role = role
      if (is_active !== undefined) body.is_active = is_active
      const res = await api.patch(`/management/gyms/${currentGymId}/members/${id}`, body)
      return res.data.data ?? res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['members', currentGymId] })
      setEditingId(null)
    },
  })

  if (!currentGymId) {
    return (
      <AlertBanner variant="info">
        Selecione uma academia no menu lateral para gerenciar membros.
      </AlertBanner>
    )
  }

  if (isLoading) return <LoadingSpinner message="Carregando membros..." />

  const members = data?.members ?? []
  const total = data?.total ?? 0
  const totalPages = data?.total_pages ?? 1
  const safePage = data?.page ?? page

  return (
    <div>
      <SectionHeader
        title="Membros"
        subtitle={`Total de ${total} membro(s)`}
        actions={(
          <div className="flex items-center gap-2">
            <select
              value={roleFilter}
              onChange={(e) => {
                setRoleFilter(e.target.value)
                setPage(1)
              }}
              className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
            >
              <option value="">Todos os papéis</option>
              {ROLES.map((role) => (
                <option key={role} value={role}>
                  {ROLE_LABELS[role] ?? role}
                </option>
              ))}
            </select>
            {canWrite && (
              <form
                className="flex items-center gap-2"
                onSubmit={(e) => {
                  e.preventDefault()
                  const email = novoEmail.trim()
                  if (!email) return
                  matricular.mutate({ email, role: novoPapel })
                }}
              >
                <input
                  type="email"
                  value={novoEmail}
                  onChange={(e) => setNovoEmail(e.target.value)}
                  placeholder="e-mail de quem entra"
                  aria-label="E-mail do novo membro"
                  className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
                />
                <select
                  value={novoPapel}
                  onChange={(e) => setNovoPapel(e.target.value)}
                  aria-label="Papel do novo membro"
                  className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
                >
                  {ROLES.map((role) => (
                    <option key={role} value={role}>
                      {ROLE_LABELS[role] ?? role}
                    </option>
                  ))}
                </select>
                <Button type="submit" variant="primary" size="sm" loading={matricular.isPending}>
                  Matricular
                </Button>
              </form>
            )}
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value))
                setPage(1)
              }}
              className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
            >
              {[10, 20, 50].map((size) => (
                <option key={size} value={size}>
                  {size}/página
                </option>
              ))}
            </select>
          </div>
        )}
      />

      {erroDaMatricula && <AlertBanner variant="danger">{erroDaMatricula}</AlertBanner>}

      {members.length === 0 ? (
        <EmptyState
          icon="👤"
          title="Nenhum membro encontrado"
          description="Ajuste os filtros e tente novamente."
        />
      ) : (
        <DataTable
          keyExtractor={(m) => m.id}
          data={members}
          columns={[
            {
              key: 'user_name',
              header: 'Nome',
              render: (m) => <span className="font-semibold text-white">{m.user_name}</span>,
            },
            {
              key: 'email',
              header: 'Email',
              render: (m) => <span className="text-zinc-400">{m.email ?? '—'}</span>,
            },
            {
              key: 'role',
              header: 'Role',
              render: (m) => (
                editingId === m.id && canWrite ? (
                  <select
                    value={m.role}
                    onChange={(e) => updateMember.mutate({ id: m.id, role: e.target.value })}
                    className="bg-zinc-800 border border-zinc-700 rounded-lg px-2 py-1 text-xs text-white focus:outline-none focus:ring-1 focus:ring-orange"
                  >
                    {ROLES.map((r) => (
                      <option key={r} value={r}>{ROLE_LABELS[r] ?? r}</option>
                    ))}
                  </select>
                ) : (
                  <Badge variant={ROLE_VARIANTS[m.role] ?? 'default'}>
                    {ROLE_LABELS[m.role] ?? m.role}
                  </Badge>
                )
              ),
            },
            {
              key: 'is_active',
              header: 'Status',
              render: (m) => (
                <Badge variant={m.is_active ? 'success' : 'danger'}>
                  {m.is_active ? 'Ativo' : 'Inativo'}
                </Badge>
              ),
            },
            {
              key: 'workouts',
              header: 'Treinos',
              render: (m) => (
                <span className="text-zinc-300 text-xs">
                  {m.total_workouts} • {m.last_workout_at ? new Date(m.last_workout_at).toLocaleDateString('pt-BR') : 'sem treino'}
                </span>
              ),
            },
            {
              key: 'actions',
              header: 'Ações',
              render: (m) => (
                canWrite ? (
                  <div className="flex items-center gap-2">
                    <Button
                      variant={m.is_active ? 'danger' : 'success'}
                      size="sm"
                      loading={updateMember.isPending && updateMember.variables?.id === m.id}
                      onClick={() => updateMember.mutate({ id: m.id, is_active: !m.is_active })}
                    >
                      {m.is_active ? 'Desativar' : 'Ativar'}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setEditingId(editingId === m.id ? null : m.id)}
                    >
                      {editingId === m.id ? 'Cancelar' : 'Editar Role'}
                    </Button>
                  </div>
                ) : (
                  <span className="text-zinc-600 text-xs">Sem permissão</span>
                )
              ),
            },
          ]}
        />
      )}

      <div className="mt-4 flex items-center justify-between border border-zinc-800 rounded-xl px-4 py-3 bg-zinc-900/40">
        <p className="text-xs text-zinc-500">
          Página {safePage} de {totalPages} · {total} resultado(s)
        </p>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={safePage <= 1}
            onClick={() => setPage((prev) => Math.max(1, prev - 1))}
          >
            Anterior
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={safePage >= totalPages}
            onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
          >
            Próxima
          </Button>
        </div>
      </div>
    </div>
  )
}
