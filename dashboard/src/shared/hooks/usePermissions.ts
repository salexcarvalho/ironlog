import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { useTenantStore } from './useTenantStore'

type PermissionResponse = {
  role: string
  permissions: string[]
}

export type PermissionRequirement = {
  resource: string
  action: string
}

export function usePermissions() {
  const { currentGymId } = useTenantStore()

  const query = useQuery({
    queryKey: ['permissions-me', currentGymId],
    enabled: !!currentGymId,
    staleTime: 60_000,
    queryFn: async () => {
      const res = await api.get('/management/permissions/me')
      return (res.data.data ?? res.data) as PermissionResponse
    },
  })

  const role = query.data?.role ?? null
  const permissions = query.data?.permissions ?? []
  const wildcard = permissions.includes('*:*')

  const canAccess = (resource: string, action: string) => {
    if (!currentGymId) return true
    if (query.isLoading || query.isError || !query.data) return true
    if (wildcard || role === 'owner') return true
    return permissions.includes(`${resource}:${action}`)
  }

  return {
    ...query,
    role,
    permissions,
    canAccess,
  }
}
