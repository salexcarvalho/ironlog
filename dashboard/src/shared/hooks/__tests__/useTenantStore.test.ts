/**
 * Estado de academia ativa e sessão do dashboard.
 *
 * O `currentGymId` decide o `X-Gym-Id` de toda requisição de gestão. Ele nasce
 * do `localStorage`, e é aí que mora a armadilha testada no fim deste arquivo.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

describe('useTenantStore', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.resetModules()
  })

  it('começa sem academia quando o storage está vazio', async () => {
    const { useTenantStore } = await import('../useTenantStore')
    expect(useTenantStore.getState().currentGymId).toBeNull()
  })

  it('restaura a academia gravada no storage', async () => {
    localStorage.setItem('currentGymId', 'gym_1')
    const { useTenantStore } = await import('../useTenantStore')

    expect(useTenantStore.getState().currentGymId).toBe('gym_1')
  })

  it('selecionar grava no storage e no estado', async () => {
    const { useTenantStore } = await import('../useTenantStore')
    useTenantStore.getState().selectGym('gym_2')

    expect(useTenantStore.getState().currentGymId).toBe('gym_2')
    expect(localStorage.getItem('currentGymId')).toBe('gym_2')
  })

  it('trocar de academia substitui em vez de acumular', async () => {
    const { useTenantStore } = await import('../useTenantStore')
    useTenantStore.getState().selectGym('gym_1')
    useTenantStore.getState().selectGym('gym_2')

    expect(useTenantStore.getState().currentGymId).toBe('gym_2')
    expect(localStorage.getItem('currentGymId')).toBe('gym_2')
  })

  it('setGyms guarda a lista sem mexer na seleção', async () => {
    const { useTenantStore } = await import('../useTenantStore')
    useTenantStore.getState().selectGym('gym_1')
    useTenantStore.getState().setGyms([{ id: 'gym_1', name: 'A', slug: 'a' }])

    expect(useTenantStore.getState().gyms).toHaveLength(1)
    expect(useTenantStore.getState().currentGymId).toBe('gym_1')
  })

  it('clear zera a academia ativa no estado e no storage', async () => {
    // O store só lê o `localStorage` na criação. Antes desta correção, o
    // logout removia a chave e deixava a academia anterior ativa em memória:
    // numa troca de conta na mesma aba, o `X-Gym-Id` continuava sendo o da
    // conta antiga até um reload. A API recusa quem não tem vínculo, então
    // não era vazamento — aparecia como "erro de permissão" logo após o login.
    const { useTenantStore } = await import('../useTenantStore')
    useTenantStore.getState().selectGym('gym_da_conta_anterior')
    useTenantStore.getState().setGyms([{ id: 'gym_da_conta_anterior', name: 'A', slug: 'a' }])

    useTenantStore.getState().clear()

    expect(useTenantStore.getState().currentGymId).toBeNull()
    expect(useTenantStore.getState().gyms).toHaveLength(0)
    expect(localStorage.getItem('currentGymId')).toBeNull()
  })

  it('depois do clear, escolher outra academia funciona normalmente', async () => {
    const { useTenantStore } = await import('../useTenantStore')
    useTenantStore.getState().selectGym('gym_1')
    useTenantStore.getState().clear()
    useTenantStore.getState().selectGym('gym_2')

    expect(useTenantStore.getState().currentGymId).toBe('gym_2')
    expect(localStorage.getItem('currentGymId')).toBe('gym_2')
  })
})
