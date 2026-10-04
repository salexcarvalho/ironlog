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
  /** Zera a academia ativa. Chamado no logout. */
  clear: () => void
}

export const useTenantStore = create<TenantState>((set) => ({
  gyms: [],
  currentGymId: localStorage.getItem('currentGymId'),

  setGyms: (gyms: Gym[]) => set({ gyms }),

  selectGym: (gymId: string) => {
    localStorage.setItem('currentGymId', gymId)
    set({ currentGymId: gymId })
  },

  // O estado só lia o `localStorage` na criação, então limpar o storage no
  // logout não bastava: numa troca de conta na mesma aba, o `X-Gym-Id`
  // continuava sendo o da academia anterior até um reload. A API recusa quem
  // não tem vínculo, então não era vazamento — aparecia como "erro de
  // permissão" logo depois do login.
  clear: () => {
    localStorage.removeItem('currentGymId')
    set({ gyms: [], currentGymId: null })
  },
}))
