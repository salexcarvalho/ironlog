/** Tenant (gym) selector dropdown for the sidebar. */
import { useEffect } from 'react'
import { useTenantStore } from '../../shared/hooks/useTenantStore'
import { api } from '../../infra/api'

export function TenantSwitcher() {
  const { gyms, currentGymId, selectGym } = useTenantStore()

  // Load gyms on mount
  useEffect(() => {
    const loadGyms = async () => {
      try {
        const res = await api.get('/management/gyms')
        const data = res.data.data ?? res.data
        const gyms = (data.gyms ?? []) as Array<{ id: string; name: string; slug: string }>
        // Lê o estado no momento da resposta, não o do render que montou o efeito.
        const { setGyms, selectGym, currentGymId } = useTenantStore.getState()
        setGyms(gyms)

        const hasValidCurrentGym = Boolean(currentGymId && gyms.some((gym) => gym.id === currentGymId))
        if (!hasValidCurrentGym && gyms.length > 0) {
          selectGym(gyms[0].id)
        }
      } catch {
        // Not authenticated or no gyms
      }
    }
    loadGyms()
  }, [])

  if (gyms.length === 0) return null

  const currentGym = gyms.find((g) => g.id === currentGymId)

  return (
    <div>
      {/* `htmlFor`/`id` faltavam: o rótulo era visual e não estava associado ao
          controle, então leitor de tela não o anunciava e clicar nele não
          focava o select. */}
      <label htmlFor="tenant-switcher" className="text-xs text-zinc-500 mb-1 block">
        Academia
      </label>
      <select
        id="tenant-switcher"
        value={currentGymId ?? ''}
        onChange={(e) => selectGym(e.target.value)}
        className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-orange"
      >
        {gyms.map((gym) => (
          <option key={gym.id} value={gym.id}>
            {gym.name}
          </option>
        ))}
      </select>
      {currentGym && (
        <p className="text-xs text-zinc-600 mt-1">@{currentGym.slug}</p>
      )}
    </div>
  )
}
