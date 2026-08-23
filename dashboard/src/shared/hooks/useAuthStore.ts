/** Authentication state and actions (Zustand). */
import { create } from 'zustand'
import { api } from '../../infra/api'

interface AuthUser {
  id: string
  name: string
  email: string
  is_premium: boolean
}

interface AuthState {
  user: AuthUser | null
  isAuthenticated: boolean
  /** True até `loadUser` resolver. Antes disso não dá para decidir rota. */
  isRestoringSession: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  loadUser: () => Promise<void>
  clear: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  // Começa restaurando: a sessão vive em cookie HTTP-only e só é conhecida
  // depois da resposta de `/users/me`. Tratar esse intervalo como "deslogado"
  // fazia o router mandar para /login e, ao hidratar, para /overview —
  // perdendo a rota pedida. Ver o guard em `App.tsx`.
  isRestoringSession: true,

  login: async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password })
    const data = res.data.data ?? res.data
    set({
      user: data.user,
      isAuthenticated: true,
    })
    // Store user gyms for tenant switcher
    if (data.user?.gyms) {
      localStorage.setItem('userGyms', JSON.stringify(data.user.gyms))
    }
  },

  logout: async () => {
    try {
      await api.post('/auth/logout')
    } finally {
      set({ user: null, isAuthenticated: false })
      localStorage.removeItem('currentGymId')
      localStorage.removeItem('userGyms')
    }
  },

  loadUser: async () => {
    try {
      const res = await api.get('/users/me')
      const data = res.data.data ?? res.data
      set({ user: data, isAuthenticated: true })
    } catch {
      set({ user: null, isAuthenticated: false })
    } finally {
      set({ isRestoringSession: false })
    }
  },

  clear: () => set({ user: null, isAuthenticated: false, isRestoringSession: false }),
}))
