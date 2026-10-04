/**
 * Sessão do dashboard: o que o login guarda e o que o logout apaga.
 *
 * O store passou a ler os tipos gerados do OpenAPI (`docs/platform-v2/05-openapi-typegen.md`),
 * e o primeiro efeito foi apagar um ramo morto: o login gravava
 * `localStorage.userGyms` a partir de `data.user.gyms`, campo que `AuthResponse`
 * nunca teve — ninguém lia essa chave, e o seletor de academia sempre veio de
 * `GET /management/gyms`. Estes testes fixam o comportamento real.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

const post = vi.fn()
const get = vi.fn()

vi.mock('../../../infra/api', () => ({
  api: {
    post: (...args: unknown[]) => post(...args),
    get: (...args: unknown[]) => get(...args),
  },
}))

const USUARIO = {
  id: 'usr_1',
  name: 'Sérgio',
  email: 'sergio@example.com',
  avatar_url: null,
  weekly_goal: 4,
  unit_system: 'kg',
  is_premium: false,
  yearly_goal: 0,
  body_weight_kg: null,
  created_at: '2026-01-01T00:00:00',
}

describe('useAuthStore', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.resetModules()
    post.mockReset()
    get.mockReset()
  })

  it('login guarda o usuário vindo dentro do envelope', async () => {
    post.mockResolvedValue({ data: { success: true, data: { user: USUARIO, tokens: {} } } })
    const { useAuthStore } = await import('../useAuthStore')

    await useAuthStore.getState().login('sergio@example.com', 'senha')

    expect(useAuthStore.getState().user?.id).toBe('usr_1')
    expect(useAuthStore.getState().isAuthenticated).toBe(true)
  })

  it('login também aceita a resposta sem envelope', async () => {
    post.mockResolvedValue({ data: { user: USUARIO, tokens: {} } })
    const { useAuthStore } = await import('../useAuthStore')

    await useAuthStore.getState().login('sergio@example.com', 'senha')

    expect(useAuthStore.getState().user?.email).toBe('sergio@example.com')
  })

  it('login não grava academias no storage — a resposta não as traz', async () => {
    post.mockResolvedValue({ data: { data: { user: USUARIO, tokens: {} } } })
    const { useAuthStore } = await import('../useAuthStore')

    await useAuthStore.getState().login('sergio@example.com', 'senha')

    expect(localStorage.getItem('userGyms')).toBeNull()
  })

  it('logout limpa sessão, academia ativa e sobra de build antigo', async () => {
    localStorage.setItem('userGyms', '[{"id":"gym_velha"}]')
    localStorage.setItem('currentGymId', 'gym_velha')
    post.mockResolvedValue({ data: {} })
    const { useAuthStore } = await import('../useAuthStore')
    useAuthStore.setState({ user: USUARIO, isAuthenticated: true })

    await useAuthStore.getState().logout()

    expect(useAuthStore.getState().isAuthenticated).toBe(false)
    expect(localStorage.getItem('userGyms')).toBeNull()
    expect(localStorage.getItem('currentGymId')).toBeNull()
  })

  it('logout limpa a sessão mesmo se a API falhar', async () => {
    post.mockRejectedValue(new Error('rede fora'))
    const { useAuthStore } = await import('../useAuthStore')
    useAuthStore.setState({ user: USUARIO, isAuthenticated: true })

    await expect(useAuthStore.getState().logout()).resolves.toBeUndefined()
    expect(useAuthStore.getState().user).toBeNull()
  })

  it('loadUser com sessão inválida deixa o app deslogado e sai do estado de restauração', async () => {
    get.mockRejectedValue(new Error('401'))
    const { useAuthStore } = await import('../useAuthStore')

    await useAuthStore.getState().loadUser()

    expect(useAuthStore.getState().isAuthenticated).toBe(false)
    expect(useAuthStore.getState().isRestoringSession).toBe(false)
  })
})
