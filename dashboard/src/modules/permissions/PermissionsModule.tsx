import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { AlertBanner, Button, LoadingSpinner, SectionHeader } from '../../shared/ui/components'
import { usePermissions } from '../../shared/hooks/usePermissions'

type MatrixResponse = {
  roles: string[]
  resources: string[]
  actions: string[]
  matrix: Record<string, Record<string, string[]>>
  current_role: string
  current_permissions: string[]
}

const ROLE_LABELS: Record<string, string> = {
  owner: 'Owner',
  manager: 'Manager',
  professional: 'Professional',
  staff: 'Staff',
}

export function PermissionsModule() {
  const queryClient = useQueryClient()
  const { isSuperuser, canAccess } = usePermissions()
  const [selectedRole, setSelectedRole] = useState('owner')
  const [draft, setDraft] = useState<Record<string, Record<string, string[]>>>({})

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['permissions-matrix'],
    queryFn: async () => {
      const res = await api.get('/management/permissions/matrix')
      return (res.data.data ?? res.data) as MatrixResponse
    },
  })

  useEffect(() => {
    if (!data) return
    setDraft(data.matrix)
    setSelectedRole(data.current_role || data.roles[0] || 'owner')
  }, [data])

  const updateMatrix = useMutation({
    mutationFn: async () => {
      await api.put('/management/permissions/matrix', { matrix: draft })
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['permissions-matrix'] })
      await queryClient.invalidateQueries({ queryKey: ['permissions-me'] })
    },
  })

  // A matriz é catálogo de plataforma: alterá-la muda o comportamento de todas
  // as academias, e criar academia é aberto — por isso a API passou a exigir
  // superusuário no PUT. Enquanto isto olhava só `myRole === 'owner'`, todo dono
  // via o botão "Salvar Matriz" e recebia 403 ao clicar.
  const canWrite = isSuperuser && canAccess('permissions', 'write')
  const resources = data?.resources ?? []
  const actions = data?.actions ?? ['read', 'write', 'delete']
  const roleOptions = data?.roles ?? ['owner', 'manager', 'professional', 'staff']
  // `?? {}` devolveria um objeto novo a cada render, invalidando o useMemo abaixo.
  const selected = useMemo(() => draft[selectedRole] ?? {}, [draft, selectedRole])

  const summary = useMemo(() => {
    if (!selectedRole || !selected) return '0 permissões'
    const count = Object.values(selected).reduce((acc, row) => acc + row.length, 0)
    return `${count} permissões para ${ROLE_LABELS[selectedRole] ?? selectedRole}`
  }, [selected, selectedRole])

  const togglePermission = (resource: string, action: string) => {
    setDraft((prev) => {
      const roleMatrix = { ...(prev[selectedRole] ?? {}) }
      const currentActions = new Set(roleMatrix[resource] ?? [])
      if (currentActions.has(action)) {
        currentActions.delete(action)
      } else {
        currentActions.add(action)
      }
      roleMatrix[resource] = Array.from(currentActions).sort()
      return {
        ...prev,
        [selectedRole]: roleMatrix,
      }
    })
  }

  if (isLoading) {
    return <LoadingSpinner message="Carregando matriz de permissões..." />
  }

  if (isError) {
    const message = error instanceof Error ? error.message : 'Erro ao carregar permissões'
    return <AlertBanner variant="danger">{message}</AlertBanner>
  }

  return (
    <div>
      <SectionHeader
        title="Permissões"
        subtitle={summary}
        actions={
          <div className="flex gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => queryClient.invalidateQueries({ queryKey: ['permissions-matrix'] })}
            >
              Recarregar
            </Button>
            <Button
              variant="primary"
              size="sm"
              loading={updateMatrix.isPending}
              disabled={!canWrite}
              onClick={() => updateMatrix.mutate()}
            >
              Salvar Matriz
            </Button>
          </div>
        }
      />

      {!canWrite && (
        <AlertBanner variant="warning">
          A matriz de permissões vale para todas as academias da plataforma, então só um superusuário
          pode alterá-la. Você tem acesso de visualização.
        </AlertBanner>
      )}

      <div className="card-elevated border border-zinc-800 rounded-2xl p-4 mt-4">
        <div className="flex flex-wrap gap-2 mb-4">
          {roleOptions.map((role) => (
            <button
              key={role}
              onClick={() => setSelectedRole(role)}
              className={`px-3 py-1.5 rounded-md text-xs border ${
                selectedRole === role
                  ? 'bg-orange text-white border-orange'
                  : 'bg-zinc-900 border-zinc-700 text-zinc-300 hover:bg-zinc-800'
              }`}
            >
              {ROLE_LABELS[role] ?? role}
            </button>
          ))}
        </div>

        <div className="overflow-auto rounded-xl border border-zinc-800">
          <table className="w-full text-sm">
            <thead className="bg-zinc-900">
              <tr>
                <th className="text-left px-4 py-3 text-xs uppercase tracking-wide text-zinc-500">
                  Recurso
                </th>
                {actions.map((action) => (
                  <th
                    key={action}
                    className="text-center px-4 py-3 text-xs uppercase tracking-wide text-zinc-500"
                  >
                    {action}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {resources.map((resource) => {
                const allowed = selected[resource] ?? []
                return (
                  <tr key={resource} className="border-t border-zinc-800">
                    <td className="px-4 py-3 font-medium text-zinc-200">{resource}</td>
                    {actions.map((action) => {
                      const checked = allowed.includes(action)
                      return (
                        <td key={`${resource}-${action}`} className="px-4 py-3 text-center">
                          <input
                            type="checkbox"
                            checked={checked}
                            disabled={!canWrite}
                            onChange={() => togglePermission(resource, action)}
                            className="h-4 w-4 accent-orange cursor-pointer disabled:cursor-not-allowed"
                          />
                        </td>
                      )
                    })}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
