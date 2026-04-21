import { ReactNode } from 'react'
import { AlertBanner, LoadingSpinner } from '../shared/ui/components'
import { usePermissions } from '../shared/hooks/usePermissions'
import { useTenantStore } from '../shared/hooks/useTenantStore'

type PermissionRouteProps = {
  resource: string
  action: string
  children: ReactNode
}

export function PermissionRoute({ resource, action, children }: PermissionRouteProps) {
  const { currentGymId } = useTenantStore()
  const { isLoading, canAccess } = usePermissions()

  if (!currentGymId) {
    return (
      <AlertBanner variant="info">
        Selecione uma academia no menu lateral para continuar.
      </AlertBanner>
    )
  }

  if (isLoading) {
    return <LoadingSpinner message="Validando permissões..." />
  }

  if (!canAccess(resource, action)) {
    return (
      <AlertBanner variant="danger">
        Você não possui permissão para acessar este módulo.
      </AlertBanner>
    )
  }

  return <>{children}</>
}
