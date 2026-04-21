/** Tenant (gym) selection state (Zustand). */
import { create } from 'zustand'

interface Gym {
  id: string
  name: string
  slug: string
}

interface TenantState {
  gyms: Gym[]
  currentGymId: string | null
  setGyms: (gyms: Gym[]) => void
  selectGym: (gymId: string) => void
}

export const useTenantStore = create<TenantState>((set) => ({
  gyms: [],
  currentGymId: localStorage.getItem('currentGymId'),

  setGyms: (gyms: Gym[]) => set({ gyms }),

  selectGym: (gymId: string) => {
    localStorage.setItem('currentGymId', gymId)
    set({ currentGymId: gymId })
  },
}))
