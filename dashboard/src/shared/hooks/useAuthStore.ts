/** Authentication state and actions (Zustand). */
import { create } from 'zustand'
import { api } from '../../infra/api'
import type { ApiSchemas, Envelope } from '../../infra/apiTypes'
import { useTenantStore } from './useTenantStore'

// Vem do OpenAPI da API, não escrito à mão: `docs/platform-v2/05-openapi-typegen.md`
// pede pelo menos um módulo consumindo os tipos gerados, e este é o primeiro.
// O ganho aparece na hora: o `AuthUser` local declarava só quatro campos e o
// `data` das respostas era `any`, então o store lia `data.user.gyms` — um campo
// que `AuthResponse` nunca teve. O TypeScript agora recusa essa leitura.
type AuthUser = ApiSchemas['UserResponse']
type AuthResponse = ApiSchemas['AuthResponse']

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
    const res = await api.post<Envelope<AuthResponse> | AuthResponse>('/auth/login', {
      email,
      password,
    })
    const corpo = res.data
    const data = 'data' in corpo ? corpo.data : corpo
    set({
      user: data.user,
      isAuthenticated: true,
    })
  },

  logout: async () => {
    try {
      await api.post('/auth/logout')
    } catch {
      // Sair não pode depender da rede. O botão em `Layout.tsx` chama isto
      // direto (`onClick={logout}`), então a rejeição virava unhandled rejection
      // no navegador enquanto a sessão local já tinha sido limpa pelo `finally`.
    } finally {
      set({ user: null, isAuthenticated: false })
      // Zera o tenant pelo store, não só pelo storage: ele só lê o
      // `localStorage` na criação, então remover a chave deixava a academia
      // anterior ativa em memória até um reload.
      useTenantStore.getState().clear()
      // Sobra de build antigo: o login gravava aqui as academias do usuário, que
      // a resposta nunca trouxe. Quem alimenta o seletor é `GET /management/gyms`
      // (ver `TenantSwitcher`). A limpeza fica para apagar chave de sessão velha.
      localStorage.removeItem('userGyms')
    }
  },

  loadUser: async () => {
    try {
      const res = await api.get<Envelope<AuthUser> | AuthUser>('/users/me')
      const corpo = res.data
      const data = 'data' in corpo ? corpo.data : corpo
      set({ user: data, isAuthenticated: true })
    } catch {
      set({ user: null, isAuthenticated: false })
    } finally {
      set({ isRestoringSession: false })
    }
  },

  clear: () => set({ user: null, isAuthenticated: false, isRestoringSession: false }),
}))
